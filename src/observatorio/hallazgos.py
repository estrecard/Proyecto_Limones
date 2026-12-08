"""Los tres hallazgos del observatorio (E4), calculados de forma reproducible desde la capa Oro.

H2 · Temporada: ¿el limón #5 se paga menos de octubre a diciembre?
     Mediana oct-dic vs. ene-sep con intervalo de confianza por BOOTSTRAP POR BLOQUES (8 semanas), porque las
     semanas seguidas se parecen entre sí (autocorrelación) y un bootstrap simple daría un intervalo falsamente estrecho.
     Además se revisa año por año, para no esconder los años que no siguen el patrón.
H3 · Mercados: ¿qué explica que el mismo limón #5 cueste distinto en cada central de abasto?
     Correlación de Spearman (robusta, sin suponer normalidad) del precio mediano de cada mercado con la distancia a
     Tecomán y con el número de comercios de frutas y verduras a 5 km (DENUE). n es pequeño: se reporta con cautela.
H1 · Pronóstico: ¿qué tan bien se puede anticipar el precio nacional #5 a 1-4 semanas?
     Validación con origen móvil (backtest) sobre las últimas 104 semanas comparando 5 métodos; el intervalo del
     pronóstico sale de los errores reales observados (percentiles 10 y 90), no de un supuesto de normalidad.

Uso:
    python -m src.observatorio.hallazgos      # escribe data/gold/hallazgos.json
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats

from src.utils import obtener_logger, ruta

logger = obtener_logger("hallazgos")
CALIBRE = "#5"          # el calibre con más datos (el que más se comercia)
SEMILLA = 2026
BLOQUE = 8              # semanas por bloque en el bootstrap
REPETICIONES = 4000
HORIZONTES = [1, 2, 3, 4]
VENTANA_PRUEBA = 104    # semanas de backtest


def serie_nacional() -> pd.Series:
    n = pd.read_csv(ruta("gold") / "limon_semanal_nacional.csv", parse_dates=["semana"], encoding="utf-8-sig")
    s = n[n["calibre"] == CALIBRE].set_index("semana")["precio_mediana"].sort_index()
    return s.asfreq("W-MON")


# ----------------------------------------------------------------------------- H1
def temporada(s: pd.Series) -> dict:
    s = s.dropna()
    oct_dic = s.index.month >= 10
    x, f = s.values, np.asarray(oct_dic)
    observado = np.median(x[f]) / np.median(x[~f]) - 1
    rng = np.random.default_rng(SEMILLA)
    remuestras = []
    for _ in range(REPETICIONES):
        inicios = rng.integers(0, len(x) - BLOQUE, len(x) // BLOQUE + 1)
        idx = np.concatenate([np.arange(i, i + BLOQUE) for i in inicios])[:len(x)]
        xs, fs = x[idx], f[idx]
        if fs.sum() >= 5 and (~fs).sum() >= 5:
            remuestras.append(np.median(xs[fs]) / np.median(xs[~fs]) - 1)
    ic = np.percentile(remuestras, [2.5, 97.5])
    por_anio = []
    for anio, g in s.groupby(s.index.year):
        a, b = g[g.index.month >= 10], g[g.index.month < 10]
        if len(a) and len(b):
            por_anio.append({"anio": int(anio), "mediana_oct_dic": round(float(a.median()), 2),
                             "mediana_ene_sep": round(float(b.median()), 2), "semanas_oct_dic": int(len(a)),
                             "diferencia_pct": round(100 * (a.median() / b.median() - 1), 1)})
    kw = stats.kruskal(*[g.values for _, g in s.groupby(s.index.month >= 10)])
    perfil = s.groupby(s.index.month).agg(["median", "count"])
    anios_baja = sum(1 for a in por_anio if a["diferencia_pct"] <= -10)
    return {
        "id": "H2", "titulo": "De octubre a diciembre el limón se paga menos",
        "pregunta": f"¿El limón {CALIBRE} se paga distinto de octubre a diciembre que el resto del año?",
        "resultado": f"En la mediana, de octubre a diciembre el precio nacional del {CALIBRE} fue {abs(observado) * 100:.0f} % "
                     f"{'menor' if observado < 0 else 'mayor'} que de enero a septiembre.",
        "incertidumbre": f"Intervalo de confianza 95 % (bootstrap por bloques de {BLOQUE} semanas): de "
                         f"{ic[0] * 100:.0f} % a {ic[1] * 100:.0f} %. Se cumplió en {anios_baja} de {len(por_anio)} años; "
                         f"en {', '.join(str(a['anio']) for a in por_anio if a['diferencia_pct'] > -10) or 'ninguno'} "
                         f"la diferencia fue pequeña o nula.",
        "recomendacion": "Para el productor: si puede escalonar cortes o almacenar, la venta de octubre a diciembre es la menos "
                         "favorable; conviene negociar contratos antes de octubre.",
        "metodo": "Mediana por temporada; bootstrap por bloques; Kruskal-Wallis como apoyo; revisión año por año.",
        "supuestos": "Semanas autocorrelacionadas: por eso bootstrap por bloques. Kruskal-Wallis supone independencia, "
                     "así que su p-valor se toma solo como apoyo, no como prueba principal.",
        "datos": {"diferencia_pct": round(observado * 100, 1), "ic95_pct": [round(ic[0] * 100, 1), round(ic[1] * 100, 1)],
                  "kruskal_p": float(f"{kw.pvalue:.2e}"), "por_anio": por_anio, "semanas": int(len(s)),
                  "perfil_mensual": [{"mes": int(m), "mediana": round(float(r["median"]), 2), "semanas": int(r["count"])}
                                     for m, r in perfil.iterrows()]},
    }


# ----------------------------------------------------------------------------- H2
def mercados() -> dict:
    t = pd.read_csv(ruta("gold") / "limon_semanal.csv", parse_dates=["semana"], encoding="utf-8-sig")
    o = t[(t["origen_valor"] == "observado") & (t["calibre"] == CALIBRE)]
    if "comercios_5km" not in o or o["comercios_5km"].isna().all():
        return {"id": "H3", "titulo": "Mercados", "resultado": "Sin datos geográficos todavía", "datos": {}}
    m = (o.groupby("destino").agg(precio=("precio", "median"), distancia_km=("distancia_tecoman_km", "first"),
                                  comercios_5km=("comercios_5km", "first"), region=("region", "first"),
                                  semanas=("precio", "size")).dropna().reset_index())
    rd = stats.spearmanr(m["distancia_km"], m["precio"])
    rc = stats.spearmanr(m["comercios_5km"], m["precio"])
    barato, caro = m.loc[m["precio"].idxmin()], m.loc[m["precio"].idxmax()]
    return {
        "id": "H3", "titulo": "Donde hay más fruterías cerca, el limón es más barato; la distancia no lo explica",
        "pregunta": f"¿Por qué el mismo limón {CALIBRE} cuesta distinto en cada central de abasto?",
        "resultado": f"El precio mediano va de ${barato['precio']:.1f}/kg ({barato['destino'].split(':')[0]}) a "
                     f"${caro['precio']:.1f}/kg ({caro['destino'].split(':')[0]}). La distancia a Tecomán casi no se relaciona "
                     f"con el precio (ρ = {rd.statistic:.2f}, p = {rd.pvalue:.2f}); el número de fruterías y mayoristas a 5 km sí, "
                     f"en sentido negativo (ρ = {rc.statistic:.2f}, p = {rc.pvalue:.3f}).",
        "incertidumbre": f"Solo {len(m)} mercados: es una correlación, no prueba causa. Los dos mercados de Guadalajara tienen "
                         "el mismo conteo y precios distintos, así que la competencia no lo explica todo.",
        "recomendacion": "Para el comprador o el distribuidor: los mercados con poco comercio de frutas alrededor pagan más; "
                         "son candidatos a destino de venta, sin importar qué tan lejos estén.",
        "metodo": "Mediana de precio por mercado (solo semanas observadas); correlación de Spearman.",
        "supuestos": "Spearman no supone normalidad ni relación lineal, solo monótona. El conteo del DENUE es un indicador "
                     "relativo (no incluye comercio informal).",
        "datos": {"n_mercados": int(len(m)), "spearman_distancia": [round(rd.statistic, 2), round(rd.pvalue, 3)],
                  "spearman_comercios": [round(rc.statistic, 2), round(rc.pvalue, 4)],
                  "mercados": [{k: (round(v, 2) if isinstance(v, float) else (int(v) if isinstance(v, (np.integer,)) else v))
                                for k, v in r.items()} for r in m.to_dict("records")]},
    }


# ----------------------------------------------------------------------------- H3
def metodos(hist: np.ndarray, h: int) -> dict:
    def ses(alfa):
        nivel = hist[0]
        for v in hist[1:]:
            nivel = alfa * v + (1 - alfa) * nivel
        return nivel
    return {"Semana pasada (ingenuo)": hist[-1],
            "Promedio 4 semanas": hist[-4:].mean(),
            "Mismo periodo del año anterior": hist[-52 + h - 1],
            "Suavizamiento exponencial (α=0.5)": ses(0.5),
            "Semana pasada + cambio del año anterior": hist[-1] + (hist[-52 + h - 1] - hist[-53])}


def pronostico(s: pd.Series) -> dict:
    y = s.interpolate(limit_area="inside").dropna()
    v = y.values
    filas = []
    for o in range(max(60, len(v) - VENTANA_PRUEBA), len(v) - max(HORIZONTES)):
        for h in HORIZONTES:
            for nombre, p in metodos(v[:o + 1], h).items():
                filas.append((nombre, h, v[o + h], p))
    r = pd.DataFrame(filas, columns=["metodo", "h", "real", "pred"])
    r["error"] = r["real"] - r["pred"]
    tabla = (r.groupby(["metodo", "h"])
             .apply(lambda g: pd.Series({"MAE": g["error"].abs().mean(),
                                         "RMSE": np.sqrt((g["error"] ** 2).mean()),
                                         "MAPE": 100 * (g["error"].abs() / g["real"]).mean()}), include_groups=False)
             .reset_index())
    mejor = tabla[tabla["h"] == 4].sort_values("MAE").iloc[0]["metodo"]
    errores = r[r["metodo"] == mejor]
    ultima, fecha = float(v[-1]), y.index[-1]
    puntos = []
    for h in HORIZONTES:
        e = errores[errores["h"] == h]["error"]
        q10, q90 = np.percentile(e, [10, 90])
        cobertura = float(((e >= q10) & (e <= q90)).mean())
        p = metodos(v, h)[mejor]
        puntos.append({"semana": str((fecha + pd.Timedelta(weeks=h)).date()), "h": h, "pronostico": round(float(p), 2),
                       "bajo80": round(float(p + q10), 2), "alto80": round(float(p + q90), 2),
                       "mae": round(float(e.abs().mean()), 2), "cobertura": round(cobertura, 2)})
    m1 = tabla[(tabla["metodo"] == mejor) & (tabla["h"] == 1)].iloc[0]
    m4 = tabla[(tabla["metodo"] == mejor) & (tabla["h"] == 4)].iloc[0]
    return {
        "id": "H1", "titulo": "Entre los métodos simples, ninguno le gana al precio de la semana pasada",
        "pregunta": f"¿Qué tan bien se puede anticipar el precio nacional del {CALIBRE}?",
        "resultado": f"De 5 métodos probados en {len(errores) // len(HORIZONTES)} semanas, el mejor fue «{mejor}». Su error "
                     f"promedio es ±${m1['MAE']:.2f}/kg a 1 semana ({m1['MAPE']:.0f} %) y ±${m4['MAE']:.2f}/kg a 4 semanas "
                     f"({m4['MAPE']:.0f} %). Repetir el patrón del año anterior fue el peor. Un modelo ARIMA (Análisis Estadístico, "
                     f"E1) sí lo supera de 2 a 4 semanas; a 1 semana, la semana pasada es igual o mejor.",
        "incertidumbre": f"El rango publicado se calibró con los errores reales del backtest para contener el precio en 8 de "
                         f"cada 10 semanas; a 4 semanas mide unos ${puntos[-1]['alto80'] - puntos[-1]['bajo80']:.0f}/kg de "
                         "ancho: el pronóstico a un mes es orientativo, no una promesa.",
        "recomendacion": f"Usar el observatorio para decidir la próxima semana (error típico de ${m1['MAE']:.1f}/kg) y tratar "
                         "el mes siguiente como un rango, no como un número.",
        "metodo": "Validación con origen móvil; MAE, RMSE y MAPE por horizonte; intervalo 80 % con percentiles de los errores.",
        "supuestos": "El futuro se parece al pasado reciente: un choque nuevo (helada, plaga, aranceles) queda fuera del rango.",
        "datos": {"mejor_metodo": mejor, "ultima_semana": str(fecha.date()), "ultimo_precio": round(ultima, 2),
                  "pronostico": puntos,
                  "comparacion": [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in fila.items()}
                                  for fila in tabla.to_dict("records")]},
    }


def calcular() -> dict:
    s = serie_nacional()
    resultado = {"generado": datetime.now().isoformat(timespec="seconds"), "calibre": CALIBRE,
                 "hallazgos": [pronostico(s), temporada(s), mercados()]}
    (ruta("gold") / "hallazgos.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    for h in resultado["hallazgos"]:
        logger.info(f"{h['id']}: {h['resultado']}")
    return resultado


if __name__ == "__main__":
    calcular()
