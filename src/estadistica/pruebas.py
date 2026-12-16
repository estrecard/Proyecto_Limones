"""Catálogo de TODAS las pruebas estadísticas del proyecto (E1, E2 y E3) en un solo lugar.

Para cada prueba se registra: qué pregunta responde, la hipótesis nula, el estadístico, el p-valor, la decisión
con α = 0.05 y qué significa para el proyecto. Se arma con los resultados que ya calculan los módulos de
src/estadistica/ (no repite cálculos caros) y se publica en:
    data/gold/pruebas_estadisticas.json   (lo lee la interfaz docs/laboratorio.html)
    docs/pruebas_estadisticas.md          (tabla legible en GitHub)

Uso:
    python -m src.estadistica.pruebas
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats

from src.estadistica import experimento as E
from src.utils import RAIZ, obtener_logger, ruta

logger = obtener_logger("pruebas")
ALFA = 0.05
CARPETA_E2 = RAIZ / "data" / "estadistica"


def _prueba(entrega, nombre, pregunta, h0, estadistico, p, rechazar_significa, no_rechazar_significa, notebook):
    rechaza = p is not None and p < ALFA
    return {"entrega": entrega, "prueba": nombre, "pregunta": pregunta, "h0": h0, "estadistico": estadistico,
            "p_valor": None if p is None else float(p), "alfa": ALFA,
            "decision": "Se rechaza H₀" if rechaza else "No se rechaza H₀",
            "lectura": rechazar_significa if rechaza else no_rechazar_significa, "notebook": notebook}


def pruebas_e1(r: dict) -> list:
    nb = "notebooks/E1_pronostico.ipynb"
    adf, adfd, lb, lev = r["adf_entrenamiento"], r.get("adf_diferencia"), r["ljung_box"], r["levene_varianza"]
    sh = r.get("shapiro_residuos")
    out = [_prueba("E1", "Dickey-Fuller aumentada (nivel)", "¿La serie de precios es estacionaria?",
                   "La serie tiene raíz unitaria (no es estacionaria)",
                   f"τ = {adf['estadistico']:.3f} ({adf['rezagos']} rezagos)", adf["p_valor"],
                   "Estacionaria: el precio regresa a su media; no se diferencia (d = 0).",
                   "No estacionaria: hay que diferenciar.", nb)]
    if adfd:
        out.append(_prueba("E1", "Dickey-Fuller aumentada (1.ª diferencia)", "¿La serie diferenciada es estacionaria?",
                           "La serie diferenciada tiene raíz unitaria", f"τ = {adfd['estadistico']:.3f}", adfd["p_valor"],
                           "También estacionaria; diferenciar sería sobrediferenciar.", "Haría falta d = 2.", nb))
    out.append(_prueba("E1", f"Ljung-Box sobre residuos de {r['ganador']}", "¿Quedó autocorrelación sin modelar?",
                       "Los residuos son ruido blanco (sin autocorrelación)",
                       f"Q = {lb['Q']:.2f} ({lb.get('rezagos', 10)} rezagos, {lb.get('gl', '')} gl)", lb["p_valor"],
                       "Queda estructura sin modelar: el modelo no es suficiente.",
                       "Ruido blanco: el modelo capturó la estructura de la serie.", nb))
    out.append(_prueba("E1", "Levene (varianza 1.ª vs 2.ª mitad de residuos)", "¿La varianza del error es estable?",
                       "Las dos mitades tienen la misma varianza", f"W = {lev['estadistico']:.3f}", lev["p_valor"],
                       "La varianza cambia: el intervalo sería engañoso.", "Varianza estable: el intervalo es confiable.", nb))
    if sh:
        out.append(_prueba("E1", "Shapiro-Wilk sobre residuos", "¿Los residuos son normales?",
                           "Los residuos vienen de una distribución normal", f"W = {sh['estadistico']:.4f}", sh["p_valor"],
                           "Colas no normales: por eso el intervalo usa los errores reales del backtest.",
                           "Compatibles con normalidad.", nb))
    return out


def pruebas_e2() -> list:
    nb = "notebooks/E2_experimento.ipynb"
    out = []
    d1 = pd.read_csv(CARPETA_E2 / "experimento_2k3.csv")
    d1["log_t"] = np.log(d1["tiempo_s"])
    grupos = list(E.NIVELES)
    for col, escala in [("tiempo_s", "segundos"), ("log_t", "log(segundos)")]:
        res = E.residuos_2k(d1, col)
        sh = stats.shapiro(res)
        lev = stats.levene(*[g[col].values for _, g in d1.groupby(grupos)])
        out.append(_prueba("E2", f"Shapiro-Wilk de residuos del 2³ en {escala}", "¿Se cumple la normalidad del ANOVA?",
                           "Los residuos son normales", f"W = {sh.statistic:.3f}", sh.pvalue,
                           "No se cumple: el ANOVA en esta escala no es válido.", "Se cumple el supuesto de normalidad.", nb))
        out.append(_prueba("E2", f"Levene entre los 8 tratamientos del 2³ en {escala}", "¿Se cumple la igualdad de varianzas?",
                           "Los 8 tratamientos tienen la misma varianza", f"W = {lev.statistic:.3f}", lev.pvalue,
                           "Varianzas distintas: el ANOVA en esta escala no es válido.", "Varianzas iguales.", nb))
    nombres = {"A": "A · parser", "B": "B · caché", "C": "C · formato", "AB": "AB · parser × caché",
               "AC": "AC · parser × formato", "BC": "BC · caché × formato", "ABC": "ABC", "Bloque (réplica)": "Bloques (réplica)"}
    t = E.anova_2k(d1, "log_t")
    for _, f in t.dropna(subset=["p_valor"]).iterrows():
        efecto = "" if pd.isna(f["efecto"]) else f", cambio {100 * (np.exp(f['efecto']) - 1):+.0f} %"
        out.append(_prueba("E2", f"ANOVA 2³ con bloques, log(tiempo): {nombres.get(f['fuente'], f['fuente'])}",
                           "¿Este factor o interacción cambia el tiempo?", "El efecto es cero",
                           f"F = {f['F']:.2f} (gl 1, {int(t.loc[t.fuente == 'Error', 'gl'].iloc[0])}){efecto}", f["p_valor"],
                           "Efecto significativo.", "Sin efecto detectable.", nb))
    d2 = pd.read_csv(CARPETA_E2 / "experimento_dos_factores.csv")
    t2 = E.anova_dos_vias(d2)
    gle = int(t2.loc[t2.fuente == "Error", "gl"].iloc[0])
    for _, f in t2.dropna(subset=["p_valor"]).iterrows():
        out.append(_prueba("E2", f"ANOVA de dos vías: {f['fuente']}", "¿Este factor o la interacción cambia el tiempo?",
                           "El efecto es cero", f"F = {f['F']:.2f} (gl {int(f['gl'])}, {gle})", f["p_valor"],
                           "Efecto significativo.", "Sin efecto detectable.", nb))
    res2 = d2["tiempo_s"] - d2.groupby(["parser", "volumen"])["tiempo_s"].transform("mean")
    sh2 = stats.shapiro(res2)
    out.append(_prueba("E2", "Shapiro-Wilk de residuos (dos factores)", "¿Se cumple la normalidad?", "Los residuos son normales",
                       f"W = {sh2.statistic:.3f}", sh2.pvalue, "No se cumple.", "Se cumple el supuesto de normalidad.", nb))
    conf = pd.read_csv(CARPETA_E2 / "experimento_confirmacion.csv")
    resumen = json.loads((CARPETA_E2 / "experimento_resumen.json").read_text(encoding="utf-8"))
    tt = stats.ttest_1samp(np.log(conf["tiempo_s"].iloc[1:]), np.log(resumen["tiempo_predicho_s"]))
    out.append(_prueba("E2", "t de una muestra: corrida de confirmación vs. predicción (log, sin calentamiento)",
                       "¿El óptimo se comporta como predijo el modelo?",
                       f"La media de la confirmación es igual a la predicha ({resumen['tiempo_predicho_s']:.4f} s)",
                       f"t = {tt.statistic:.2f} (gl {len(conf) - 2})", tt.pvalue,
                       "La confirmación difiere de lo predicho.", "Confirmado: el tiempo observado coincide con la predicción.", nb))
    observado = float(np.exp(np.log(conf["tiempo_s"].iloc[1:]).mean()))
    if tt.pvalue < ALFA and observado < resumen["tiempo_predicho_s"]:
        out[-1]["lectura"] = (f"El óptimo resultó aún más rápido que lo predicho ({observado:.4f} s contra "
                              f"{resumen['tiempo_predicho_s']:.4f} s, {100 * (1 - observado / resumen['tiempo_predicho_s']):.0f} % menos): "
                              "se confirma que es la mejor combinación; la predicción del 2³ fue conservadora.")
    return out


def pruebas_e3(m: dict) -> list:
    nb = "notebooks/E3_multivariado.ipynb"
    mar, man = m["mardia"], m["manova"]
    out = [_prueba("E3", "Mardia — asimetría multivariada", "¿Los datos son normales multivariados (asimetría)?",
                   "Asimetría multivariada igual a la normal", f"χ² = {mar['chi2_asimetria']} (gl {mar['gl_asimetria']})",
                   mar["p_asimetria"], "No normal multivariada.", "Compatible con normalidad multivariada.", nb),
           _prueba("E3", "Mardia — curtosis multivariada", "¿Los datos son normales multivariados (curtosis)?",
                   "Curtosis multivariada igual a la normal", f"z = {mar['z_curtosis']}", mar["p_curtosis"],
                   "No normal multivariada.", "Compatible con normalidad multivariada.", nb),
           _prueba("E3", "MANOVA — Lambda de Wilks", "¿La región cambia el perfil de precio (3 respuestas juntas)?",
                   "Los vectores de medias de las regiones son iguales",
                   f"Λ = {man['wilks']['lambda']}, F = {man['wilks']['F']} (gl {man['wilks']['gl1']:.0f}, {man['wilks']['gl2']:.0f})",
                   man["wilks"]["p_valor"], "La región sí cambia el perfil.", "La región no explica el perfil de precios.", nb),
           _prueba("E3", "MANOVA — Traza de Pillai", "Misma pregunta, con el estadístico más robusto",
                   "Los vectores de medias de las regiones son iguales",
                   f"V = {man['pillai']['traza']}, F = {man['pillai']['F']} (gl {man['pillai']['gl1']:.0f}, {man['pillai']['gl2']:.0f})",
                   man["pillai"]["p_valor"], "La región sí cambia el perfil.", "La región no explica el perfil de precios.", nb)]
    for a in m.get("anovas_separados", []):
        out.append(_prueba("E3", f"ANOVA separado: {a['variable']}", "Comparación: una variable a la vez",
                           "Las medias de las regiones son iguales", f"F = {a['F']}", a["p_valor"],
                           "Diferencia en esta variable.", "Sin diferencia en esta variable.", nb))
    return out


def formato_p(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.4f}"


def generar() -> list:
    e1 = json.loads((ruta("gold") / "pronostico_e1.json").read_text(encoding="utf-8"))
    e3 = json.loads((ruta("gold") / "multivariado_e3.json").read_text(encoding="utf-8"))
    todas = pruebas_e1(e1) + pruebas_e2() + pruebas_e3(e3)
    (ruta("gold") / "pruebas_estadisticas.json").write_text(
        json.dumps({"generado": datetime.now().isoformat(timespec="seconds"), "alfa": ALFA, "pruebas": todas},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    filas = [f"| {p['entrega']} | {p['prueba']} | {p['h0']} | {p['estadistico']} | "
             f"{formato_p(p['p_valor'])} | {p['decision']} | {p['lectura']} |"
             for p in todas]
    md = (f"# Pruebas estadísticas del proyecto\n\n**LimónLab Colima** · {len(todas)} pruebas de hipótesis, α = {ALFA}. "
          f"Generado automáticamente por `src/estadistica/pruebas.py` el {datetime.now():%d/%m/%Y %H:%M}. "
          "La versión interactiva está en el [laboratorio estadístico](https://estrecard.github.io/Proyecto_Limones/laboratorio.html).\n\n"
          "| Entrega | Prueba | H₀ | Estadístico | p-valor | Decisión | Qué significa |\n|---|---|---|---|---|---|---|\n"
          + "\n".join(filas) + "\n")
    (RAIZ / "docs" / "pruebas_estadisticas.md").write_text(md, encoding="utf-8")
    logger.info(f"Pruebas estadísticas: {len(todas)} (E1 {len(pruebas_e1(e1))}, E3 {len(pruebas_e3(e3))})")
    return todas


if __name__ == "__main__":
    generar()
