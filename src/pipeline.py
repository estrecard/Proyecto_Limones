"""Orquestador de LimónLab Colima: Ingesta (Bronce) → Puerta de calidad Pandera (Plata / Cuarentena) → Limpieza e integración (Oro).

Modos:
    python -m src.pipeline                      # incremental: solo lo reciente (para la ejecución diaria)
    python -m src.pipeline --historico          # todo desde fecha_inicio_historico (tarda ~15 min por el SNIIM)
    python -m src.pipeline --solo-plata         # no descarga nada; solo reconstruye Plata desde Bronce
    python -m src.pipeline --fuentes banxico open_meteo   # solo algunas fuentes

Si una fuente falla, el pipeline continúa con las demás y al final termina con código de error 1,
para que GitHub Actions marque la ejecución en rojo.
"""
import argparse
import json
import sys
import time
from datetime import date, datetime, timedelta

from src.ingest import banxico, inegi_geo, open_meteo, sniim
from src.observatorio import hallazgos, tablero
from src.quality import linaje
from src.transform import geo, gold, silver
from src.utils import cargar_config, obtener_logger, ruta

logger = obtener_logger("pipeline")

FUENTES = {"sniim": sniim, "open_meteo": open_meteo, "banxico": banxico}

# Días hacia atrás que se vuelven a descargar en modo incremental
# (cubre correcciones tardías de las fuentes y días que hayan fallado antes)
VENTANA_INCREMENTAL = {"sniim": 35, "open_meteo": 40, "banxico": 35}


def periodo(fuente: str, historico: bool):
    hoy = date.today()
    fin = hoy - timedelta(days=open_meteo.RETRASO_DIAS) if fuente == "open_meteo" else hoy
    if historico:
        inicio = date.fromisoformat(cargar_config()["proyecto"]["fecha_inicio_historico"])
    else:
        inicio = fin - timedelta(days=VENTANA_INCREMENTAL[fuente])
    return inicio, fin


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pipeline LimónLab Colima")
    parser.add_argument("--historico", action="store_true", help="descarga todo el periodo histórico")
    parser.add_argument("--solo-plata", action="store_true", help="omite la ingesta; solo reconstruye Plata")
    parser.add_argument("--fuentes", nargs="+", choices=list(FUENTES), default=list(FUENTES))
    args = parser.parse_args(argv)

    inicio_ejecucion = time.time()
    bitacora = {"fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
                "modo": "solo-plata" if args.solo_plata else ("historico" if args.historico else "incremental"),
                "ingesta": {}, "errores": []}
    logger.info(f"===== Inicio del pipeline (modo {bitacora['modo']}) =====")

    # 1. Ingesta → Bronce
    if not args.solo_plata:
        for nombre in args.fuentes:
            ini, fin = periodo(nombre, args.historico)
            logger.info(f"--- Ingesta {nombre}: {ini} a {fin}")
            try:
                FUENTES[nombre].extraer(ini, fin)
                bitacora["ingesta"][nombre] = {"estado": "ok", "inicio": str(ini), "fin": str(fin)}
            except Exception as e:  # una fuente caída no detiene a las demás
                logger.error(f"Falló la ingesta de {nombre}: {e}")
                bitacora["ingesta"][nombre] = {"estado": "error", "detalle": str(e)}
                bitacora["errores"].append(f"ingesta {nombre}: {e}")
        # Fuente especializada geoespacial (INEGI): usa caché, así que normalmente no hace ninguna consulta
        logger.info("--- Ingesta inegi_geo (con caché)")
        try:
            inegi_geo.extraer()
            bitacora["ingesta"]["inegi_geo"] = {"estado": "ok"}
        except Exception as e:
            logger.error(f"Falló la ingesta de inegi_geo: {e}")
            bitacora["ingesta"]["inegi_geo"] = {"estado": "error", "detalle": str(e)}
            bitacora["errores"].append(f"ingesta inegi_geo: {e}")

    # 2. Bronce → Plata (con puertas de calidad)
    logger.info("--- Capa Plata y puertas de calidad")
    try:
        reporte = silver.main()
        bitacora["plata"] = {f: {k: m.get(k) for k in ("registros_plata", "registros_cuarentena", "tasa_aceptacion_pct")}
                             for f, m in reporte["fuentes"].items()}
        bitacora["bronce_ilegible"] = reporte.get("bronce_ilegible", 0)  # archivos dañados omitidos (no detienen nada)
    except Exception as e:
        logger.error(f"Falló la capa Plata: {e}")
        bitacora["errores"].append(f"plata: {e}")

    # 3. Capa geoespacial (GeoPandas): distancias y unión espacial de comercios, antes de Oro
    logger.info("--- Capa geoespacial (INEGI + GeoPandas)")
    try:
        bitacora["geo"] = geo.construir()
    except ImportError as e:  # p. ej. Windows bloquea una librería compilada: Oro se arma sin variables geo
        logger.warning(f"Capa geo omitida (falta una librería: {e}). Se ejecuta completa en GitHub Actions")
        bitacora["geo"] = {"estado": "omitida", "detalle": str(e)}
    except Exception as e:
        logger.error(f"Falló la capa geo: {e}")
        bitacora["errores"].append(f"geo: {e}")

    # 4. Plata → Oro (limpieza estadística, integración, discretización y normalización)
    if not any(e.startswith("plata") for e in bitacora["errores"]):
        logger.info("--- Capa Oro: limpieza e integración")
        try:
            rep_oro = gold.main()
            bitacora["oro"] = {"atipicos_corregidos": rep_oro["atipicos"]["marcados_ambos_corregidos"],
                               "semanas_imputadas": rep_oro["imputacion"]["imputadas_interpolacion"],
                               "filas_semanales": rep_oro["integracion"]["filas"]}
        except Exception as e:
            logger.error(f"Falló la capa Oro: {e}")
            bitacora["errores"].append(f"oro: {e}")

    # 5. Mapa del observatorio y validación del linaje Oro → Bronce
    try:
        geo.mapa()
    except ImportError as e:
        logger.warning(f"Mapa omitido (falta una librería: {e})")
    except Exception as e:
        logger.error(f"Falló el mapa: {e}")
        bitacora["errores"].append(f"mapa: {e}")
    try:
        bitacora["linaje_pct_trazable"] = linaje.validar()["pct_trazable_global"]
    except Exception as e:
        logger.error(f"Falló la validación de linaje: {e}")
        bitacora["errores"].append(f"linaje: {e}")

    # 6. Hallazgos (pronóstico y estadísticas) con los datos de hoy
    if "oro" in bitacora:
        try:
            h = hallazgos.calcular()
            p1 = h["hallazgos"][0]["datos"]["pronostico"][0]
            bitacora["pronostico_proxima_semana"] = [p1["bajo80"], p1["alto80"]]
        except Exception as e:
            logger.error(f"Fallaron los hallazgos: {e}")
            bitacora["errores"].append(f"hallazgos: {e}")

        # 6b. Análisis Estadístico: pronóstico E1 (ARIMA vs suavizamiento) y multivariado E3 (PCA, MANOVA, clústeres)
        try:
            from src.estadistica import multivariado, pronostico
            e1 = pronostico.evaluar()
            bitacora["pronostico_e1"] = {"ganador": e1["ganador"], "mae": e1["errores"][0]["MAE"]}
            e3 = multivariado.analizar()
            bitacora["multivariado_e3"] = {"manova_p": e3["manova"]["pillai"]["p_valor"]}
        except Exception as e:  # la estadística es complementaria: se registra el error, pero los datos ya quedaron
            logger.error(f"Falló el análisis estadístico: {e}")
            bitacora["errores"].append(f"estadistica: {e}")

        try:  # catálogo de pruebas de hipótesis + interfaz interactiva docs/laboratorio.html
            from src.estadistica import pruebas
            from src.observatorio import laboratorio
            bitacora["pruebas_estadisticas"] = len(pruebas.generar())
            laboratorio.generar()
        except Exception as e:
            logger.error(f"Falló el laboratorio estadístico: {e}")
            bitacora["errores"].append(f"laboratorio: {e}")

        try:  # diccionario de datos de Oro, siempre al día con las columnas reales
            from src.publicacion import diccionario
            diccionario.generar()
        except Exception as e:
            logger.error(f"Falló el diccionario de datos: {e}")
            bitacora["errores"].append(f"diccionario: {e}")

    # 7. Bitácora de la ejecución
    bitacora["duracion_seg"] = round(time.time() - inicio_ejecucion, 1)
    bitacora["estado"] = "error" if bitacora["errores"] else "ok"
    salida = ruta("logs") / "ejecuciones.jsonl"
    with open(salida, "a", encoding="utf-8") as f:
        f.write(json.dumps(bitacora, ensure_ascii=False) + "\n")

    # 8. Tablero público (después de la bitácora, para que muestre esta misma ejecución)
    try:
        tablero.generar()
    except Exception as e:  # el tablero no debe tumbar una ejecución que ya guardó sus datos
        logger.error(f"Falló el tablero: {e}")

    logger.info(f"===== Fin: {bitacora['estado'].upper()} en {bitacora['duracion_seg']} s =====")
    return 1 if bitacora["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())