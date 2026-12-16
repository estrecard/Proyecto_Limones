"""E1 · Análisis Estadístico: selección del modelo de pronóstico con datos que el modelo no vio.

Serie: precio nacional semanal del limón #5 (mediana entre mercados, capa Oro).
Prueba: las últimas SEMANAS_PRUEBA semanas. Para cada semana de prueba se ajusta cada modelo SOLO con lo
anterior (origen móvil) y se pronostica a 1, 2, 3 y 4 semanas. Se comparan MAE, RMSE y MAPE.
Modelos: suavizamiento simple, Holt, Holt-Winters aditivo (periodo 52) y ARIMA (orden por AIC, d por ADF),
más la línea base "semana pasada" como referencia. Gana el de menor error, no el más sofisticado.

Salida: data/gold/pronostico_e1.json (lo usa el tablero).
Uso:   python -m src.estadistica.pronostico
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd

from src.estadistica import series as S
from src.utils import obtener_logger, ruta

logger = obtener_logger("pronostico_e1")
CALIBRE = "#5"
SEMANAS_PRUEBA = 26
HORIZONTES = [1, 2, 3, 4]
PERIODO = 52


def serie() -> pd.Series:
    n = pd.read_csv(ruta("gold") / "limon_semanal_nacional.csv", parse_dates=["semana"], encoding="utf-8-sig")
    s = n[n["calibre"] == CALIBRE].set_index("semana")["precio_mediana"].sort_index().asfreq("W-MON")
    return s.interpolate(limit_area="inside").dropna()


class Ingenuo:
    nombre = "Línea base: semana pasada"

    def ajustar(self, y):
        self.ultimo = float(np.asarray(y)[-1])
        return self

    def pronosticar(self, h):
        return np.repeat(self.ultimo, h)


def constructores(orden_arima):
    return {
        "Suavizamiento exponencial simple": lambda: S.Suavizamiento("simple"),
        "Holt (tendencia)": lambda: S.Suavizamiento("holt"),
        "Holt-Winters aditivo": lambda: S.Suavizamiento("holt-winters", PERIODO),
        f"ARIMA{orden_arima}": lambda: S.ARIMA(*orden_arima),
        "Línea base: semana pasada": lambda: Ingenuo(),
    }


def backtest(y: np.ndarray, orden_arima) -> pd.DataFrame:
    filas = []
    n = len(y)
    for origen in range(n - SEMANAS_PRUEBA - 1, n - 1):
        entrenamiento = y[:origen + 1]
        for nombre, crear in constructores(orden_arima).items():
            pred = crear().ajustar(entrenamiento).pronosticar(max(HORIZONTES))
            for h in HORIZONTES:
                if origen + h < n:
                    filas.append({"modelo": nombre, "h": h, "origen": origen, "real": y[origen + h],
                                  "pronostico": float(pred[h - 1])})
    r = pd.DataFrame(filas)
    r["error"] = r["real"] - r["pronostico"]
    return r


def tabla_errores(r: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for modelo, g in r.groupby("modelo"):
        fila = {"modelo": modelo, **S.metricas(g["real"], g["pronostico"])}
        for h in HORIZONTES:
            fila[f"MAE_h{h}"] = S.metricas(g[g.h == h]["real"], g[g.h == h]["pronostico"])["MAE"]
        filas.append(fila)
    return pd.DataFrame(filas).sort_values("MAE").reset_index(drop=True)


def evaluar() -> dict:
    s = serie()
    y = s.values
    prueba_desde = s.index[-SEMANAS_PRUEBA]
    entrenamiento = y[:-SEMANAS_PRUEBA]

    prueba_adf = S.adf(entrenamiento)
    d = 0 if prueba_adf["estacionaria"] else 1
    arima, tabla_aic = S.seleccionar_arima(entrenamiento, p_max=3, d=d, q_max=3)
    orden = arima.orden

    r = backtest(y, orden)
    errores = tabla_errores(r)
    ganador = errores.iloc[0]["modelo"]

    # Modelo ganador ajustado con TODA la serie: residuos y pronóstico publicado
    modelo = constructores(orden)[ganador]().ajustar(y)
    resid = getattr(modelo, "residuos", np.diff(y))
    gl = (orden[0] + orden[2]) if ganador.startswith("ARIMA") else 0
    lb = S.ljung_box(resid, rezagos=10, gl_modelo=gl)
    mitad = len(resid) // 2
    from scipy import stats
    levene = stats.levene(resid[:mitad], resid[mitad:])
    shapiro = stats.shapiro(resid)
    pron = modelo.pronosticar(max(HORIZONTES))
    puntos = []
    for h in HORIZONTES:
        e = r[(r.modelo == ganador) & (r.h == h)]["error"]
        q = np.percentile(e, [2.5, 10, 90, 97.5])
        puntos.append({"semana": str((s.index[-1] + pd.Timedelta(weeks=h)).date()), "h": h,
                       "pronostico": round(float(pron[h - 1]), 2),
                       "bajo80": round(float(pron[h - 1] + q[1]), 2), "alto80": round(float(pron[h - 1] + q[2]), 2),
                       "bajo95": round(float(pron[h - 1] + q[0]), 2), "alto95": round(float(pron[h - 1] + q[3]), 2)})
    p1 = puntos[0]
    frase = (f"La próxima semana, el limón #5 se pagaría alrededor de ${p1['pronostico']:.2f}/kg en las centrales de "
             f"abasto; con 80 % de probabilidad, entre ${p1['bajo80']:.2f} y ${p1['alto80']:.2f}. Es un precio de "
             "referencia al mayoreo, no el que se paga en la huerta.")
    resultado = {
        "generado": datetime.now().isoformat(timespec="seconds"), "calibre": CALIBRE,
        "semanas": len(y), "inicio": str(s.index[0].date()), "fin": str(s.index[-1].date()),
        "prueba_desde": str(prueba_desde.date()), "semanas_prueba": SEMANAS_PRUEBA,
        "adf_entrenamiento": prueba_adf, "d": d, "arima_orden": list(orden),
        "arima_aic_top5": tabla_aic.head(5).to_dict("records"),
        "errores": errores.to_dict("records"), "ganador": ganador,
        "ljung_box": lb, "levene_varianza": {"estadistico": round(float(levene.statistic), 3),
                                              "p_valor": round(float(levene.pvalue), 4),
                                              "varianza_estable": bool(levene.pvalue > 0.05)},
        "pronostico": puntos, "frase_cliente": frase,
        "shapiro_residuos": {"estadistico": round(float(shapiro.statistic), 4), "p_valor": round(float(shapiro.pvalue), 4),
                             "normales": bool(shapiro.pvalue > 0.05)},
        "adf_diferencia": S.adf(np.diff(entrenamiento)),
        # --- para la interfaz interactiva (docs/laboratorio.html)
        "historia": [{"semana": str(f.date()), "precio": round(float(v), 2)} for f, v in s.items()],
        "acf": [round(float(v), 4) for v in S.acf(entrenamiento, 30)],
        "pacf": [round(float(v), 4) for v in S.pacf(entrenamiento, 30)],
        "banda_acf": round(float(S.banda_confianza(len(entrenamiento))), 4),
        "backtest": [{"modelo": f.modelo, "h": int(f.h), "semana": str(s.index[int(f.origen) + int(f.h)].date()),
                      "real": round(float(f.real), 2), "pronostico": round(float(f.pronostico), 2)}
                     for f in r.itertuples()],
    }
    (ruta("gold") / "pronostico_e1.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False,
                                                               default=float), encoding="utf-8")
    logger.info(f"Pronóstico E1: gana {ganador} (MAE {errores.iloc[0]['MAE']}) · {frase}")
    return resultado


if __name__ == "__main__":
    evaluar()
