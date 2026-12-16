"""Tablero público del observatorio (E4): genera docs/index.html (GitHub Pages) desde Oro, la bitácora y la calidad.

Sin dependencias nuevas: las gráficas son SVG escritos por Python, así que el tablero se abre sin internet y no
necesita Streamlit ni pyarrow. Está organizado en las tres preguntas del cliente:
  1. ¿De dónde salen los datos?   2. ¿Cómo sabemos que es cierto?   3. ¿Por qué confiar en el sistema?
y muestra los tres hallazgos con su incertidumbre.

Uso:
    python -m src.observatorio.tablero        # escribe docs/index.html y copia el mapa a docs/mapa.html
"""
import glob
import html
import json
import shutil
from datetime import datetime

import pandas as pd

from src.utils import RAIZ, obtener_logger, ruta

logger = obtener_logger("tablero")
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
W, H = 720, 300
M = {"izq": 52, "der": 16, "arr": 16, "aba": 34}
e = html.escape


# ----------------------------------------------------------------------------- utilidades SVG
def escala(d0, d1, r0, r1):
    span = (d1 - d0) or 1
    return lambda v: r0 + (v - d0) * (r1 - r0) / span


def marcas(lo, hi, n=5):
    paso = (hi - lo) / n
    base = 10 ** int(f"{paso:e}".split("e")[1])
    paso = min((b * base for b in (1, 2, 2.5, 5, 10) if b * base >= paso), default=paso)
    inicio = (lo // paso) * paso
    vals, v = [], inicio
    while v <= hi + 1e-9:
        if v >= lo - 1e-9:
            vals.append(round(v, 6))
        v += paso
    return vals


def eje_y(lo, hi, y, unidad="$"):
    partes = []
    for v in marcas(lo, hi):
        yy = y(v)
        partes.append(f'<line x1="{M["izq"]}" x2="{W - M["der"]}" y1="{yy:.1f}" y2="{yy:.1f}" class="rejilla"/>'
                      f'<text x="{M["izq"] - 8}" y="{yy + 4:.1f}" class="eje" text-anchor="end">{unidad}{v:g}</text>')
    return "".join(partes)


def svg(cuerpo, alto=H, titulo=""):
    return (f'<svg viewBox="0 0 {W} {alto}" role="img" aria-label="{e(titulo)}" '
            f'preserveAspectRatio="xMidYMid meet">{cuerpo}</svg>')


# ----------------------------------------------------------------------------- gráficas
def grafica_pronostico(nac: pd.DataFrame, h3: dict) -> str:
    s = nac.set_index("semana")["precio_mediana"].dropna().iloc[-52:]
    pron = h3["datos"]["pronostico"]
    fechas = list(s.index) + [pd.Timestamp(p["semana"]) for p in pron]
    lo = min(s.min(), min(p["bajo80"] for p in pron)) * 0.95
    hi = max(s.max(), max(p["alto80"] for p in pron)) * 1.03
    x = escala(fechas[0].value, fechas[-1].value, M["izq"], W - M["der"])
    y = escala(lo, hi, H - M["aba"], M["arr"])
    linea = " ".join(f"{x(t.value):.1f},{y(v):.1f}" for t, v in s.items())
    ult_t, ult_v = s.index[-1], s.iloc[-1]
    banda = ([f"{x(ult_t.value):.1f},{y(ult_v):.1f}"] + [f"{x(pd.Timestamp(p['semana']).value):.1f},{y(p['alto80']):.1f}" for p in pron]
             + [f"{x(pd.Timestamp(p['semana']).value):.1f},{y(p['bajo80']):.1f}" for p in reversed(pron)])
    pron_linea = f"{x(ult_t.value):.1f},{y(ult_v):.1f} " + " ".join(
        f"{x(pd.Timestamp(p['semana']).value):.1f},{y(p['pronostico']):.1f}" for p in pron)
    ticks = "".join(f'<text x="{x(t.value):.1f}" y="{H - 12}" class="eje" text-anchor="middle">{MESES[t.month - 1]} {str(t.year)[2:]}</text>'
                    for t in pd.date_range(fechas[0], fechas[-1], freq="2MS"))
    puntos = "".join(f'<rect x="{x(t.value) - 3.5:.1f}" y="{M["arr"]}" width="7" height="{H - M["arr"] - M["aba"]}" class="hit">'
                     f'<title>Semana del {t.strftime("%d/%m/%Y")}: ${v:.2f}/kg</title></rect>' for t, v in s.items())
    puntos += "".join(f'<rect x="{x(pd.Timestamp(p["semana"]).value) - 6:.1f}" y="{M["arr"]}" width="12" '
                      f'height="{H - M["arr"] - M["aba"]}" class="hit"><title>Pronóstico semana del '
                      f'{pd.Timestamp(p["semana"]).strftime("%d/%m/%Y")}: ${p["pronostico"]:.2f} (rango 80 %: '
                      f'${p["bajo80"]:.2f} a ${p["alto80"]:.2f})</title></rect>' for p in pron)
    cuerpo = (eje_y(lo, hi, y) + ticks
              + f'<polygon points="{" ".join(banda)}" class="banda"/>'
              + f'<polyline points="{linea}" class="linea s1"/>'
              + f'<polyline points="{pron_linea}" class="linea s1 punteada"/>'
              + f'<circle cx="{x(ult_t.value):.1f}" cy="{y(ult_v):.1f}" r="4.5" class="punto s1"/>'
              + f'<text x="{x(ult_t.value):.1f}" y="{y(ult_v) + 22:.1f}" class="etiqueta" text-anchor="middle">'
                f'${ult_v:.2f}</text>'
              + f'<text x="{W - M["der"]:.1f}" y="{M["arr"] + 10}" class="etiqueta tenue" text-anchor="end">rango 80 % a 4 semanas</text>'
              + puntos)
    return svg(cuerpo, titulo="Precio nacional semanal del limón #5 y pronóstico a 4 semanas")


def grafica_temporada(h1: dict) -> str:
    perfil = h1["datos"]["perfil_mensual"]
    hi = max(p["mediana"] for p in perfil) * 1.15
    y = escala(0, hi, H - M["aba"], M["arr"])
    ancho = (W - M["izq"] - M["der"]) / 12
    barras = []
    for p in perfil:
        x0 = M["izq"] + (p["mes"] - 1) * ancho + 4
        clase = "s2" if p["mes"] >= 10 else "s1"
        alto = (H - M["aba"]) - y(p["mediana"])
        barras.append(
            f'<path d="M{x0:.1f},{H - M["aba"]} v{-(alto - 4):.1f} q0,-4 4,-4 h{ancho - 16:.1f} q4,0 4,4 v{alto - 4:.1f} z" '
            f'class="barra {clase}"><title>{MESES[p["mes"] - 1]}: mediana ${p["mediana"]:.2f}/kg '
            f'({p["semanas"]} semanas)</title></path>'
            f'<text x="{x0 + (ancho - 8) / 2:.1f}" y="{H - 14}" class="eje" text-anchor="middle">{MESES[p["mes"] - 1]}</text>'
            f'<text x="{x0 + (ancho - 8) / 2:.1f}" y="{y(p["mediana"]) - 6:.1f}" class="etiqueta chica" '
            f'text-anchor="middle">{p["mediana"]:.0f}</text>')
    return svg(eje_y(0, hi, y) + "".join(barras), titulo="Precio mediano del limón #5 por mes")


def grafica_mercados(h2: dict) -> str:
    ms = h2["datos"].get("mercados", [])
    if not ms:
        return "<p>Sin datos geográficos.</p>"
    xs, ys = [m["comercios_5km"] for m in ms], [m["precio"] for m in ms]
    x = escala(0, max(xs) * 1.08, M["izq"], W - M["der"] - 10)
    lo, hi = min(ys) * 0.85, max(ys) * 1.08
    y = escala(lo, hi, H - M["aba"], M["arr"])
    marcas_x = "".join(f'<text x="{x(v):.1f}" y="{H - 12}" class="eje" text-anchor="middle">{v:g}</text>'
                       for v in marcas(0, max(xs) * 1.08, 5))
    extremos = {min(ms, key=lambda m: m["precio"])["destino"], max(ms, key=lambda m: m["precio"])["destino"],
                max(ms, key=lambda m: m["comercios_5km"])["destino"]}
    pts = []
    for m in ms:
        ciudad = m["destino"].split(":")[1].strip()
        pts.append(f'<circle cx="{x(m["comercios_5km"]):.1f}" cy="{y(m["precio"]):.1f}" r="6" class="punto s1 anillo">'
                   f'<title>{e(m["destino"])}: ${m["precio"]:.2f}/kg · {m["comercios_5km"]:.0f} comercios a 5 km · '
                   f'{m["distancia_km"]:.0f} km de Tecomán</title></circle>')
        if m["destino"] in extremos:
            ancla = "end" if x(m["comercios_5km"]) > W * 0.7 else "start"
            dx = -10 if ancla == "end" else 10
            pts.append(f'<text x="{x(m["comercios_5km"]) + dx:.1f}" y="{y(m["precio"]) + 4:.1f}" class="etiqueta chica" '
                       f'text-anchor="{ancla}">{e(ciudad[:38])}</text>')
    cuerpo = (eje_y(lo, hi, y) + marcas_x
              + f'<text x="{W - M["der"]}" y="{H - 1}" class="eje" text-anchor="end">fruterías y mayoristas a 5 km (DENUE)</text>'
              + "".join(pts))
    return svg(cuerpo, alto=H + 4, titulo="Precio mediano del #5 por mercado contra comercios cercanos")


# ----------------------------------------------------------------------------- Análisis Estadístico (E1, E2, E3)
def leer_json(ruta_archivo):
    try:
        return json.loads(ruta_archivo.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def tarjeta_modelos(e1: dict) -> str:
    filas = []
    for f in e1["errores"]:
        gana = f["modelo"] == e1["ganador"]
        filas.append(f"<tr{' class=gana' if gana else ''}><td>{'★ ' if gana else ''}{e(f['modelo'])}</td>"
                     f"<td class='n'>${f['MAE']:.2f}</td><td class='n'>${f['RMSE']:.2f}</td><td class='n'>{f['MAPE']:.1f} %</td>"
                     f"<td class='n'>${f['MAE_h1']:.2f}</td><td class='n'>${f['MAE_h4']:.2f}</td></tr>")
    lb, lev = e1["ljung_box"], e1["levene_varianza"]
    return (f'<div class="card hall"><div class="tag">E1 · Pronóstico</div><h3>Cuatro modelos compitieron; ganó {e(e1["ganador"])}</h3>'
            f'<p>Cada modelo pronosticó las últimas {e1["semanas_prueba"]} semanas sin haberlas visto (origen móvil, 1 a 4 semanas adelante). '
            f'La serie es estacionaria (Dickey-Fuller p &lt; 0.001), así que no se diferencia.</p>'
            f'<table><tr><th>Modelo</th><th>MAE</th><th>RMSE</th><th>MAPE</th><th>MAE 1 sem.</th><th>MAE 4 sem.</th></tr>{"".join(filas)}</table>'
            f'<p class="inc"><b>Qué tan seguros estamos:</b> los residuos del ganador son ruido blanco (Ljung-Box p = {lb["p_valor"]:.2f}) '
            f'con varianza estable (Levene p = {lev["p_valor"]:.2f}). La ventaja se repite al evaluar 26, 52 y 100 semanas (notebook E1). '
            f'A 1 semana, "semana pasada" es igual o mejor (por eso el indicador de arriba y el hallazgo 1 la usan); '
            f'de 2 a 4 semanas el ARIMA reduce el error porque sabe que el precio regresa a su media.</p>'
            f'<p><b>Para el cliente:</b> {e(e1["frase_cliente"])}</p></div>')


def grafica_pca(e3: dict) -> str:
    """Dispersión CP1 × CP2 coloreada por clúster; viewBox propio y angosto para que el texto se lea en la tarjeta."""
    pts = e3["puntos"]
    orden = ["Grandes y volátiles", "Lejanos y mejor pagados", "Estables y baratos"]
    clase = {c: f"c{i + 1}" for i, c in enumerate(orden)}
    ancho, alto = 480, 330
    mg = {"izq": 14, "der": 14, "arr": 26, "aba": 28}
    xs, ys = [p["CP1"] for p in pts], [p["CP2"] for p in pts]
    x = escala(min(xs) - 0.3, max(xs) + 0.3, mg["izq"], ancho - mg["der"])
    y = escala(min(ys) - 0.3, max(ys) + 0.3, alto - mg["aba"], mg["arr"])
    partes = [f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="{mg["arr"]}" y2="{alto - mg["aba"]}" class="rejilla"/>',
              f'<line x1="{mg["izq"]}" x2="{ancho - mg["der"]}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="rejilla"/>']
    for p in pts:
        partes.append(f'<circle cx="{x(p["CP1"]):.1f}" cy="{y(p["CP2"]):.1f}" r="6" class="punto {clase.get(p.get("cluster"), "c3")} anillo">'
                      f'<title>{e(p.get("ciudad", p["mercado"]))} · clúster: {e(p.get("cluster", "—"))} · región: {e(p["grupo"])} · '
                      f'${p["precio"]:.2f}/kg</title></circle>')
    # etiquetas directas: el mercado más extremo de cada clúster y Colima (además de la leyenda)
    etiquetar = {max(pts, key=lambda p: p["CP1"])["destino"], max(pts, key=lambda p: p["CP2"])["destino"],
                 min(pts, key=lambda p: p["CP2"])["destino"], min(pts, key=lambda p: p["CP1"])["destino"]}
    for p in pts:
        if p["destino"] in etiquetar:
            ancla = "end" if x(p["CP1"]) > ancho * 0.6 else "start"
            dx = -10 if ancla == "end" else 10
            dy = -12 if ancla == "end" else 4
            partes.append(f'<text x="{x(p["CP1"]) + dx:.1f}" y="{y(p["CP2"]) + dy:.1f}" class="etiqueta chica" '
                          f'text-anchor="{ancla}">{e(p.get("ciudad", ""))}</text>')
    n = e3.get("nombres", {})
    v = e3.get("varianza_explicada", [0, 0])
    partes.append(f'<text x="{ancho - mg["der"]}" y="{alto - 6}" class="eje" text-anchor="end">CP1 · {e(n.get("CP1", ""))} ({100 * v[0]:.0f} %) →</text>')
    partes.append(f'<text x="{mg["izq"]}" y="14" class="eje">↑ CP2 · {e(n.get("CP2", ""))} ({100 * v[1]:.0f} %)</text>')
    return (f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-label="Mapa de componentes principales de los mercados" '
            f'preserveAspectRatio="xMidYMid meet">{"".join(partes)}</svg>')


def tarjeta_pca(e3: dict) -> str:
    man = e3["manova"]["pillai"]
    v = e3["varianza_explicada"]
    leyenda = ('<div class="leyenda">' + "".join(
        f'<span><i class="c{i + 1}"></i>{e(c)}</span>' for i, c in
        enumerate(["Grandes y volátiles", "Lejanos y mejor pagados", "Estables y baratos"])) + '</div>')
    return (f'<div class="card hall"><div class="tag">E3 · Multivariado</div><h3>Los mercados se agrupan por tamaño y lejanía, no por región</h3>'
            f'<p>Componentes principales de 7 variables de {e3["n_mercados"]} mercados: 3 componentes explican {100 * sum(v[:3]):.0f} % '
            f'de la variación. Ward y k-means forman los mismos 3 grupos. Pasa el cursor sobre un punto para ver el mercado.</p>'
            f'{leyenda}{grafica_pca(e3)}'
            f'<p class="inc"><b>Qué tan seguros estamos:</b> la región no explica el perfil de precios (MANOVA, Pillai p = {man["p_valor"]:.2f}). '
            f'Los grupos se traslapan (silueta {e3.get("clusteres", {}).get("silueta", 0):.2f}) y son solo {e3["n_mercados"]} mercados.</p>'
            f'<p><b>Qué hacer con esto:</b> los mercados lejanos del norte pagan unos $5/kg más que los estables, si el flete lo permite; '
            f'Guadalajara y Monterrey mueven volumen pero con precio inestable.</p></div>')


def tarjeta_experimento(e2: dict) -> str:
    m = e2["mejor_combinacion"]
    conf = e2.get("tiempo_confirmacion_mediana_s", e2["tiempo_confirmacion_s"])
    veces = e2["tiempo_peor_s"] / max(conf, 1e-9)
    return (f'<div class="card hall"><div class="tag">E2 · Diseño de experimentos</div><h3>¿Qué hace rápido al pipeline?</h3>'
            f'<p>Experimento factorial 2³ con bloques (parser × caché × formato, 3 réplicas aleatorizadas), dos factores con interacción '
            f'y fracción 2⁴⁻¹. Todo sobre copias locales: cero peticiones al SNIIM.</p>'
            f'<div class="kpis"><div class="kpi"><div class="l">Mejor configuración</div><div class="v" style="font-size:20px">'
            f'{e(m["A_parser"])} · caché · {e(m["C_formato"]).upper()}</div><div class="d">0 errores, mismos registros</div></div>'
            f'<div class="kpi"><div class="l">Más rápido que la peor</div><div class="v">{veces:.0f}×</div>'
            f'<div class="d">{e2["tiempo_peor_s"]:.2f} s → {conf:.3f} s (mediana de la confirmación)</div></div></div>'
            f'<p class="inc"><b>Qué tan seguros estamos:</b> la caché explica casi todo el ahorro; el parser y el formato solo importan '
            f'en interacción con ella. Los tiempos son de una máquina ({e(e2["entorno"]["sistema"].split()[0])}, Python {e(e2["entorno"]["python"])}).</p></div>')


def seccion_estadistica() -> str:
    e1 = leer_json(ruta("gold") / "pronostico_e1.json")
    e3 = leer_json(ruta("gold") / "multivariado_e3.json")
    e2 = leer_json(RAIZ / "data" / "estadistica" / "experimento_resumen.json")
    tarjetas = [t for t in [tarjeta_modelos(e1) if e1 else "", tarjeta_pca(e3) if e3 else "",
                            tarjeta_experimento(e2) if e2 else ""] if t]
    if not tarjetas:
        return ""
    return ('<h2>Análisis estadístico <small>explóralo en el <a href="laboratorio.html">laboratorio interactivo</a> · notebooks en <a href="https://github.com/estrecard/Proyecto_Limones/tree/main/notebooks">notebooks/</a></small></h2>'
            f'<div class="grid2">{"".join(tarjetas)}</div>')


# ----------------------------------------------------------------------------- datos de operación
def bitacora(n=10) -> list:
    p = RAIZ / "logs" / "ejecuciones.jsonl"
    if not p.exists():
        return []
    filas = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return filas[-n:][::-1]


def calidad_reciente() -> dict:
    archivos = sorted(glob.glob(str(RAIZ / "logs" / "calidad_*.json")))
    return json.loads(open(archivos[-1], encoding="utf-8").read()) if archivos else {"fuentes": {}}


def ultima_captura(fuente: str):
    p = ruta("silver") / f"{fuente}.csv"
    if not p.exists():
        return None, None
    d = pd.read_csv(p, usecols=["fecha", "fecha_captura"], encoding="utf-8-sig")
    return str(d["fecha"].max())[:10], str(d["fecha_captura"].max())[:16].replace("T", " ")


def fecha_corta(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return str(iso)


# ----------------------------------------------------------------------------- página
CSS = """
:root{color-scheme:light;--surface-0:#f6f5f2;--surface-1:#ffffff;--text-primary:#191919;--text-secondary:#5c5c5c;
--grid:#e6e4df;--border:#e2dfd8;--series-1:#257de0;--series-2:#f47230;--good:#0a7c2f;--good-bg:#e7f5eb;
--bad:#b42318;--bad-bg:#fdecea;--lime:#4d7c0f;--series-3:#00b894}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--surface-0:#121212;--surface-1:#1c1c1c;--text-primary:#efefef;
--text-secondary:#a3a3a3;--grid:#2e2e2e;--border:#333;--series-1:#338ced;--series-2:#e76624;--good:#4ade80;--good-bg:#12291a;
--bad:#f87171;--bad-bg:#3a1414;--lime:#a3e635;--series-3:#00a888}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
background:var(--surface-0);color:var(--text-primary)}
header{padding:28px 24px 18px;max-width:1120px;margin:auto}
h1{margin:0;font-size:28px;letter-spacing:-.01em}h1 span{color:var(--lime)}
.sub{color:var(--text-secondary);margin:4px 0 0}
main{max-width:1120px;margin:auto;padding:0 24px 40px}
.estado{display:inline-flex;gap:8px;align-items:center;padding:4px 12px;border-radius:99px;font-weight:600;font-size:13px;margin-top:10px}
.ok{background:var(--good-bg);color:var(--good)}.error{background:var(--bad-bg);color:var(--bad)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0 8px}
.kpi,.card{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;padding:16px 18px}
.kpi .v{font-size:30px;font-weight:700;letter-spacing:-.02em}.kpi .l{color:var(--text-secondary);font-size:13px}
.kpi .d{font-size:13px;color:var(--text-secondary)}
h2{font-size:20px;margin:34px 0 4px}h2 small{color:var(--text-secondary);font-weight:400;font-size:14px}
h3{margin:0 0 4px;font-size:17px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:14px;margin-top:12px}
.hall{border-left:4px solid var(--series-1)}.hall p{margin:6px 0}
.inc{background:var(--surface-0);border-radius:8px;padding:8px 10px;font-size:14px}
.tag{font-size:12px;font-weight:700;color:var(--text-secondary);text-transform:uppercase;letter-spacing:.06em}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--border)}
th{color:var(--text-secondary);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.leyenda{display:flex;gap:16px;font-size:13px;color:var(--text-secondary);margin:6px 0}
.leyenda i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
svg{width:100%;height:auto;display:block}
.rejilla{stroke:var(--grid);stroke-width:1}.eje{fill:var(--text-secondary);font-size:12px}
.etiqueta{fill:var(--text-primary);font-size:13px;font-weight:600}.etiqueta.chica{font-size:11.5px;font-weight:500}
.tenue{fill:var(--text-secondary);font-weight:400}
.linea{fill:none;stroke-width:2;stroke-linejoin:round}.s1.linea{stroke:var(--series-1)}.punteada{stroke-dasharray:5 4}
.banda{fill:var(--series-1);opacity:.14}.punto.s1{fill:var(--series-1)}.anillo{stroke:var(--surface-1);stroke-width:2}
.barra.s1{fill:var(--series-1)}.barra.s2{fill:var(--series-2)}.hit{fill:transparent}.hit:hover{fill:var(--grid);opacity:.5}
.punto.c1,i.c1{fill:var(--series-1);background:var(--series-1)}.punto.c2,i.c2{fill:var(--series-2);background:var(--series-2)}
.punto.c3,i.c3{fill:var(--series-3);background:var(--series-3)}tr.gana td{font-weight:700}
iframe{width:100%;height:460px;border:1px solid var(--border);border-radius:12px;margin-top:12px;background:var(--surface-1)}
footer{color:var(--text-secondary);font-size:13px;max-width:1120px;margin:auto;padding:0 24px 40px}
a{color:var(--series-1)}
"""


def tarjeta_hallazgo(h: dict, grafica: str, leyenda: str = "") -> str:
    return (f'<div class="card hall"><div class="tag">Hallazgo {h["id"][1]}</div><h3>{e(h["titulo"])}</h3>'
            f'<p>{e(h["resultado"])}</p>{leyenda}{grafica}'
            f'<p class="inc"><b>Qué tan seguros estamos:</b> {e(h["incertidumbre"])}</p>'
            f'<p><b>Qué hacer con esto:</b> {e(h["recomendacion"])}</p></div>')


def generar() -> str:
    hall = json.loads((ruta("gold") / "hallazgos.json").read_text(encoding="utf-8"))
    h_pron, h_temp, h_merc = hall["hallazgos"]
    nac = pd.read_csv(ruta("gold") / "limon_semanal_nacional.csv", parse_dates=["semana"], encoding="utf-8-sig")
    nac5 = nac[nac["calibre"] == hall["calibre"]].sort_values("semana")
    bit = bitacora()
    ult = bit[0] if bit else {}
    cal = calidad_reciente()
    lin = json.loads((RAIZ / "logs" / "linaje_resumen.json").read_text(encoding="utf-8")) if (RAIZ / "logs" / "linaje_resumen.json").exists() else {}

    actual = nac5.dropna(subset=["precio_mediana"]).iloc[-1]
    previo = nac5.dropna(subset=["precio_mediana"]).iloc[-2]
    cambio = actual["precio_mediana"] - previo["precio_mediana"]
    p1 = h_pron["datos"]["pronostico"][0]
    tot_eval = sum(f.get("registros_evaluados", 0) for f in cal["fuentes"].values())
    tot_ok = sum(f.get("registros_plata", 0) for f in cal["fuentes"].values())
    tot_cuar = sum(f.get("registros_cuarentena", 0) for f in cal["fuentes"].values())
    estado_ok = ult.get("estado") == "ok"

    kpis = f"""<div class="kpis">
<div class="kpi"><div class="l">Precio nacional limón {e(hall['calibre'])} · semana del {actual['semana']:%d/%m}</div>
<div class="v">${actual['precio_mediana']:.2f}<small style="font-size:15px">/kg</small></div>
<div class="d">{'▲' if cambio > 0 else '▼' if cambio < 0 else '='} ${abs(cambio):.2f} contra la semana anterior · {int(actual['mercados'])} mercados</div></div>
<div class="kpi"><div class="l">Próxima semana (rango 80 %)</div><div class="v">${p1['bajo80']:.0f}–{p1['alto80']:.0f}</div>
<div class="d">error típico ±${p1['mae']:.2f}/kg en el backtest</div></div>
<div class="kpi"><div class="l">Pasaron la puerta de calidad</div><div class="v">{int(10000 * tot_ok / max(tot_eval, 1)) / 100:.2f} %</div>
<div class="d">{tot_ok:,} registros · {tot_cuar} en cuarentena</div></div>
<div class="kpi"><div class="l">Datos rastreables hasta su archivo original</div><div class="v">{lin.get('pct_trazable_global', '—')} %</div>
<div class="d">{lin.get('filas_oro', '—')} filas de Oro revisadas</div></div></div>"""

    fuentes = [("SNIIM · Secretaría de Economía", "sniim", "Scraping (robots.txt revisado)", "Precio del limón en 16 centrales de abasto"),
               ("Open-Meteo", "open_meteo", "API (CC BY 4.0)", "Lluvia y temperatura en Tecomán"),
               ("Banco de México · SIE", "banxico", "API con token", "Tipo de cambio FIX"),
               ("INEGI · Catálogo Único y DENUE", None, "API con token, caché", "Ubicación de mercados y comercios cercanos")]
    filas_f = []
    for nombre, clave, metodo, que in fuentes:
        if clave:
            dato, captura = ultima_captura(clave)
            est = ult.get("ingesta", {}).get(clave, {}).get("estado", "—")
        else:
            dato, captura, est = "—", "captura única 22/11/2026", ult.get("ingesta", {}).get("inegi_geo", {}).get("estado", "—")
        filas_f.append(f"<tr><td><b>{e(nombre)}</b><br><span class='d'>{e(que)}</span></td><td>{e(metodo)}</td>"
                       f"<td>{e(dato or '—')}</td><td>{e(captura or '—')}</td><td>{'✅ ok' if est == 'ok' else e(est)}</td></tr>")

    filas_c = []
    for f, m in cal["fuentes"].items():
        reglas = ", ".join(f"{r['codigo']} ({r['registros_que_fallan']})" for r in m.get("reglas", []) if r["registros_que_fallan"]) or "ninguna"
        filas_c.append(f"<tr><td>{e(f)}</td><td class='n'>{m.get('registros_evaluados', 0):,}</td><td class='n'>{m.get('registros_plata', 0):,}</td>"
                       f"<td class='n'>{m.get('registros_cuarentena', 0)}</td><td class='n'>{m.get('tasa_aceptacion_pct', 0)} %</td>"
                       f"<td>{e(reglas)}</td><td class='n'>{m.get('frescura_dias', '—')} d</td></tr>")

    filas_b = []
    for b in bit:
        cuar = sum(v.get("registros_cuarentena", 0) for v in b.get("plata", {}).values())
        filas_b.append(f"<tr><td>{fecha_corta(b.get('fecha_ejecucion'))}</td><td>{e(b.get('modo', ''))}</td>"
                       f"<td>{'✅ ok' if b.get('estado') == 'ok' else '❌ ' + e(str(b.get('estado')))}</td>"
                       f"<td class='n'>{b.get('duracion_seg', '—')} s</td><td class='n'>{b.get('plata', {}).get('sniim', {}).get('registros_plata', '—')}</td>"
                       f"<td class='n'>{cuar}</td><td class='n'>{b.get('linaje_pct_trazable', '—')} %</td><td class='n'>{len(b.get('errores', []))}</td></tr>")
    sin_fallas = sum(1 for b in bitacora(1000) if b.get("estado") == "ok")
    total_ej = len(bitacora(1000))

    leyenda_h1 = ('<div class="leyenda"><span><i style="background:var(--series-1)"></i>enero a septiembre</span>'
                  '<span><i style="background:var(--series-2)"></i>octubre a diciembre</span></div>')
    pagina = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LimónLab Colima · Observatorio del Limón</title>
<style>{CSS}</style></head><body>
<header><h1>LimónLab <span>Colima</span> · Observatorio del Limón</h1>
<p class="sub">¿A qué precio se vende el limón de Colima en las centrales de abasto del país, y qué esperar en las próximas semanas?</p>
<p class="sub"><a href="laboratorio.html" style="font-weight:600">→ Laboratorio estadístico interactivo</a>: pronóstico, diseño de experimentos,
análisis multivariado y las pruebas de hipótesis del proyecto.</p>
<div class="estado {'ok' if estado_ok else 'error'}">{'● Pipeline operando' if estado_ok else '● Revisar última ejecución'} ·
última actualización {fecha_corta(ult.get('fecha_ejecucion'))} ({e(ult.get('modo', ''))})</div></header>
<main>{kpis}

<h2>Lo que descubrimos <small>con la evidencia y su incertidumbre</small></h2>
<div class="grid2">
{tarjeta_hallazgo(h_pron, grafica_pronostico(nac5, h_pron))}
{tarjeta_hallazgo(h_temp, grafica_temporada(h_temp), leyenda_h1)}
{tarjeta_hallazgo(h_merc, grafica_mercados(h_merc))}
<div class="card"><div class="tag">Mapa</div><h3>Los 18 mercados y su distancia a Tecomán</h3>
<p>Color: precio mediano de los últimos 12 meses · tamaño: comercios de frutas y verduras a 5 km.</p>
<iframe src="mapa.html" title="Mapa de mercados" loading="lazy"></iframe></div>
</div>

{seccion_estadistica()}

<h2>1 · ¿De dónde salen los datos?</h2>
<div class="card"><table><tr><th>Fuente</th><th>Cómo se obtiene</th><th>Dato más reciente</th><th>Última captura</th><th>Última ejecución</th></tr>
{''.join(filas_f)}</table>
<p class="d">Cada descarga se guarda sin modificar (capa Bronce) con su URL y hora. Se revisa robots.txt antes de cada consulta:
Nominatim y Overpass se descartaron porque lo prohibían. Cero datos personales.</p></div>

<h2>2 · ¿Cómo sabemos que es cierto?</h2>
<div class="card"><table><tr><th>Fuente</th><th>Evaluados</th><th>Aceptados</th><th>Cuarentena</th><th>Aceptación</th><th>Reglas que fallaron</th><th>Frescura</th></tr>
{''.join(filas_c)}</table>
<p class="d">Puerta de calidad con 12 reglas (Pandera): tipos, rangos, precio mínimo ≤ frecuente ≤ máximo, duplicados, fechas.
Lo que falla va a cuarentena con su motivo; nunca se borra en silencio. Atípicos corregidos solo si son aislados; huecos largos no se inventan.</p></div>

<h2>3 · ¿Por qué confiar en el sistema? <small>{sin_fallas} de {total_ej} ejecuciones sin error</small></h2>
<div class="card"><table><tr><th>Ejecución</th><th>Modo</th><th>Estado</th><th>Duración</th><th>Registros SNIIM</th><th>Cuarentena</th><th>Trazable</th><th>Errores</th></tr>
{''.join(filas_b)}</table>
<p class="d">Se ejecuta solo de lunes a viernes (GitHub Actions) · {e(str(tot_ok))} registros validados · pruebas automáticas (<code>pytest</code>) ·
cada cifra se rastrea hasta su archivo original (<code>python -m src.quality.linaje</code>).</p></div>
</main>
<footer>Datos: SNIIM (Secretaría de Economía) · Weather data by Open-Meteo.com (CC BY 4.0) · Banco de México (SIE) ·
Fuente: INEGI (Catálogo Único y DENUE) · Mapa base: Esri, © OpenStreetMap contributors.<br>
Dataset curado con licencia CC BY 4.0: <a href="https://github.com/estrecard/Proyecto_Limones/releases/tag/dataset-v1.0.0">dataset-v1.0.0</a> ·
Código: <a href="https://github.com/estrecard/Proyecto_Limones">github.com/estrecard/Proyecto_Limones</a> ·
Generado {datetime.now():%d/%m/%Y %H:%M}. Precios de referencia al mayoreo; no es el precio pagado al productor.</footer>
</body></html>"""
    destino = RAIZ / "docs"
    destino.mkdir(exist_ok=True)
    (destino / "index.html").write_text(pagina, encoding="utf-8")
    mapa = RAIZ / "dashboard" / "mapa_mercados.html"
    if mapa.exists():
        shutil.copy(mapa, destino / "mapa.html")
    logger.info("Tablero actualizado: docs/index.html")
    return str(destino / "index.html")


if __name__ == "__main__":
    generar()
