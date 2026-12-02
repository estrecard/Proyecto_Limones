"""Demo en vivo del Demo Day (E4): datos que llegan → puerta de calidad → Oro → tablero, frente al jurado.

Cada paso espera ENTER para que la presentadora narre. Si no hay internet o el SNIIM no responde, la demo sigue con
la última captura guardada (plan B automático) y lo dice en pantalla.

Uso:
    python -m src.observatorio.demo              # con pausas (ENTER entre pasos)
    python -m src.observatorio.demo --sin-pausas
"""
import argparse
import json
import logging
import os
import sys
import time
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from src.ingest import banxico, sniim
from src.observatorio import hallazgos, tablero
from src.quality import linaje
from src.quality.gates import aplicar_puertas, reglas_de
from src.transform import gold, silver
from src.utils import RAIZ, ruta

VERDE, ROJO, AMARILLO, NEGRITA, FIN = "\033[92m", "\033[91m", "\033[93m", "\033[1m", "\033[0m"
PAUSAS = True


def paso(numero, titulo):
    print(f"\n{NEGRITA}{'═' * 70}\n  PASO {numero} · {titulo}\n{'═' * 70}{FIN}")


def esperar(texto="ENTER para continuar..."):
    if PAUSAS:
        input(f"{AMARILLO}  ⏎ {texto}{FIN}")


def silenciar_consola():
    """Durante la demo solo se ve la narración; el detalle técnico sigue en logs/pipeline.log."""
    for nombre in list(logging.root.manager.loggerDict):
        for h in logging.getLogger(nombre).handlers:
            if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler):
                h.setLevel(logging.ERROR)


def archivos_bronce(fuente):
    return len(list((ruta("bronze") / fuente).glob("*.meta.json")))


def estado_actual():
    s = pd.read_csv(ruta("silver") / "sniim.csv", usecols=["fecha", "fecha_captura"], encoding="utf-8-sig")
    return {"registros": len(s), "ultimo_dato": str(s["fecha"].max())[:10], "ultima_captura": str(s["fecha_captura"].max())[:16]}


def registro_trampa():
    """3 registros falsos mezclados con 2 reales: la puerta debe dejar pasar solo los reales."""
    crudo = silver.LECTORES["sniim"]()
    reales = crudo.dropna(subset=["destino"]).tail(2).copy()
    trampas = pd.concat([reales.iloc[[0]]] * 3, ignore_index=True)
    trampas.loc[0, "precio_frec"] = -20.0                                   # precio negativo
    trampas.loc[1, ["precio_min", "precio_max"]] = [45.0, 30.0]             # mínimo mayor que máximo
    trampas.loc[2, "destino"] = None                                        # sin mercado
    explicacion = ["precio negativo (-$20/kg)", "precio mínimo $45 > máximo $30", "registro sin mercado"]
    lote = pd.concat([reales, trampas], ignore_index=True)
    lote["id_registro"] = [f"demo-{i}" for i in range(len(lote))]
    lote["archivo_origen"] = lote["archivo_origen"].fillna("demo")
    aceptados, cuarentena, _ = aplicar_puertas(lote, reglas_de("sniim"))
    return aceptados, cuarentena, explicacion


def main():
    global PAUSAS
    parser = argparse.ArgumentParser(description="Demo en vivo del observatorio")
    parser.add_argument("--sin-pausas", action="store_true")
    parser.add_argument("--sin-navegador", action="store_true")
    args = parser.parse_args()
    PAUSAS = not args.sin_pausas
    if os.name == "nt":
        os.system("")  # activa los colores ANSI en la terminal de Windows
    silenciar_consola()
    inicio = time.time()
    bit = {"fecha_ejecucion": datetime.now().isoformat(timespec="seconds"), "modo": "demo en vivo", "ingesta": {},
           "errores": []}

    print(f"\n{NEGRITA}  LimónLab Colima · Demo en vivo del observatorio{FIN}")
    antes = estado_actual()
    print(f"  Ahora mismo Plata tiene {antes['registros']:,} precios del SNIIM; el más reciente es del {antes['ultimo_dato']}"
          f" (capturado {antes['ultima_captura'].replace('T', ' ')}).")
    esperar("ENTER para pedir datos nuevos al SNIIM y a Banxico...")

    # PASO 1 · Llegan los datos
    paso(1, "LLEGAN LOS DATOS (Bronce)")
    hoy = date.today()
    desde = max(hoy.replace(day=1), hoy - timedelta(days=7))  # solo el mes en curso: 5 consultas al SNIIM
    for fuente, modulo in [("sniim", sniim), ("banxico", banxico)]:
        antes_arch = archivos_bronce(fuente)
        t = time.time()
        try:
            print(f"  → Consultando {fuente.upper()} del {desde:%d/%m} al {hoy:%d/%m} (robots.txt revisado, pausa de cortesía)...",
                  flush=True)
            n = modulo.extraer(desde, hoy)
            nuevos = archivos_bronce(fuente) - antes_arch
            print(f"  {VERDE}✔ {fuente.upper()}: {n} registros descargados en {time.time() - t:.0f} s, "
                  f"{nuevos} archivo(s) nuevo(s) guardados sin modificar en data/bronze/{fuente}/{FIN}")
            bit["ingesta"][fuente] = {"estado": "ok", "registros": n}
        except Exception as e:
            print(f"  {AMARILLO}⚠ {fuente.upper()} no respondió ({type(e).__name__}). PLAN B: seguimos con la última "
                  f"captura guardada en Bronce; el pipeline no se detiene.{FIN}")
            bit["ingesta"][fuente] = {"estado": "sin conexión"}
    esperar("ENTER para pasarlos por la puerta de calidad...")

    # PASO 2 · Puerta de calidad
    paso(2, "PUERTA DE CALIDAD (Bronce → Plata, 12 reglas)")
    rep = silver.main()
    bit["plata"] = {}
    for f, m in rep["fuentes"].items():
        bit["plata"][f] = {k: m.get(k) for k in ("registros_plata", "registros_cuarentena", "tasa_aceptacion_pct")}
        print(f"  {f:<11} evaluados {m.get('registros_evaluados', 0):>6,} │ {VERDE}aceptados {m.get('registros_plata', 0):>6,}{FIN} │ "
              f"{ROJO}cuarentena {m.get('registros_cuarentena', 0):>3}{FIN} │ aceptación {m.get('tasa_aceptacion_pct', 0)} %")
    despues = estado_actual()
    print(f"\n  Dato más reciente del SNIIM: {antes['ultimo_dato']} → {NEGRITA}{despues['ultimo_dato']}{FIN}")
    esperar("ENTER para meter 3 registros FALSOS y ver si la puerta los detiene...")

    print(f"\n  {NEGRITA}Prueba de la puerta: 2 registros reales + 3 trampas{FIN}")
    try:
        aceptados, cuarentena, explicacion = registro_trampa()
        print(f"  {VERDE}✔ Pasaron {len(aceptados)} (los reales){FIN}")
        for (_, r), por_que in zip(cuarentena.iterrows(), explicacion):
            print(f"  {ROJO}✘ Rechazado: {por_que:<32} → regla {r['regla_fallida']}: {r['motivo'][:60]}{FIN}")
        print("  Las trampas no se guardan: solo existieron en memoria para esta prueba.")
    except Exception as e:
        print(f"  {AMARILLO}⚠ No se pudo armar la prueba de trampas ({e}); la puerta ya se aplicó arriba.{FIN}")
    esperar("ENTER para actualizar Oro, el pronóstico y el tablero...")

    # PASO 3 · Oro, hallazgos y linaje
    paso(3, "CAPA ORO, HALLAZGOS Y LINAJE")
    try:
        rep_oro = gold.main()
        bit["oro"] = {"filas_semanales": rep_oro["integracion"]["filas"]}
        h = hallazgos.calcular()
        p = h["hallazgos"][0]["datos"]
        bit["pronostico_proxima_semana"] = [p["pronostico"][0]["bajo80"], p["pronostico"][0]["alto80"]]
        print(f"  {VERDE}✔ Oro: {rep_oro['integracion']['filas']:,} semanas mercado × calibre, con clima, tipo de cambio y geografía{FIN}")
        print(f"  {VERDE}✔ Precio nacional #5, semana del {p['ultima_semana']}: ${p['ultimo_precio']:.2f}/kg · "
              f"próxima semana entre ${p['pronostico'][0]['bajo80']:.2f} y ${p['pronostico'][0]['alto80']:.2f} (80 %){FIN}")
        pct = linaje.validar()["pct_trazable_global"]
        bit["linaje_pct_trazable"] = pct
        print(f"  {VERDE}✔ Linaje: {pct} % de los valores de Oro se rastrean hasta su archivo original{FIN}")
    except Exception as e:
        bit["errores"].append(f"oro: {e}")
        print(f"  {ROJO}✘ {e}{FIN}")

    # PASO 4 · Tablero
    paso(4, "TABLERO ACTUALIZADO")
    bit["duracion_seg"] = round(time.time() - inicio, 1)
    bit["estado"] = "error" if bit["errores"] else "ok"
    with open(RAIZ / "logs" / "ejecuciones.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(bit, ensure_ascii=False) + "\n")
    pagina = tablero.generar()
    print(f"  {VERDE}✔ docs/index.html regenerado; esta ejecución ya aparece en la bitácora del tablero{FIN}")
    if not args.sin_navegador:
        webbrowser.open(Path(pagina).resolve().as_uri())  # as_uri codifica acentos y espacios (INGENIERÍA)
    print(f"\n{NEGRITA}  Listo: de la consulta al tablero en {time.time() - inicio:.0f} s (incluye las pausas de narración).{FIN}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
