"""Laboratorio estadístico interactivo: genera docs/laboratorio.html (se publica en GitHub Pages junto al tablero).

Es la interfaz del Análisis Estadístico del proyecto: E1 (pronóstico), E2 (diseño de experimentos), E3 (multivariado)
y el catálogo de pruebas de hipótesis. Python reúne los resultados reales que calculan los módulos de
src/estadistica/ y los incrusta como JSON; el JavaScript de la página dibuja las gráficas (SVG, sin librerías
externas) y responde a lo que elige el usuario: modelo y horizonte, niveles de los factores, bloque, fracción del
diseño, color del mapa, filtro de pruebas.

Uso:
    python -m src.observatorio.laboratorio
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd

from src.estadistica import experimento as E
from src.estadistica import multivariado as MV
from src.observatorio.tablero import CSS
from src.utils import RAIZ, obtener_logger, ruta

logger = obtener_logger("laboratorio")
CARPETA_E2 = RAIZ / "data" / "estadistica"
ALIAS = {"A": "BCD", "B": "ACD", "C": "ABD", "D": "ABC", "AB": "CD", "AC": "BD", "AD": "BC"}


def leer(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def datos_e2() -> dict:
    d1 = pd.read_csv(CARPETA_E2 / "experimento_2k3.csv")
    d1["log_t"] = np.log(d1["tiempo_s"])
    seg = E.anova_2k(d1, "tiempo_s")
    log = E.anova_2k(d1, "log_t")
    # modelo en log con los términos significativos: sirve para el simulador
    sig = [f for f in log.dropna(subset=["p_valor"])["fuente"] if f in ("A", "B", "C", "AB", "AC", "BC", "ABC")
           and float(log.loc[log.fuente == f, "p_valor"].iloc[0]) < 0.05]
    modelo = {"media": float(d1["log_t"].mean()),
              "efectos": {f: float(log.loc[log.fuente == f, "efecto"].iloc[0]) for f in sig}}
    medias = (d1.groupby(list(E.NIVELES))["tiempo_s"].agg(["mean", "std", "count"]).reset_index()
              .rename(columns={"mean": "media", "std": "de", "count": "n"}))
    d2 = pd.read_csv(CARPETA_E2 / "experimento_dos_factores.csv")
    d3 = pd.read_csv(CARPETA_E2 / "experimento_2k4.csv")
    d3["log_t"] = np.log(d3["tiempo_s"])
    frac = d3[d3["en_fraccion"]]

    def efectos(df):
        e = E.efectos_principales_2k(df, respuesta="log_t").to_dict()
        for par in ("AB", "AC", "AD"):
            x = df[par[0]] * df[par[1]]
            e[par] = df.loc[x > 0, "log_t"].mean() - df.loc[x < 0, "log_t"].mean()
        return {k: round(float(v), 3) for k, v in e.items()}

    def tabla(t):
        t = t.replace({np.nan: None})
        return [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in fila.items()} for fila in t.to_dict("records")]

    return {"niveles": E.NIVELES, "corridas": d1[["orden", "bloque", "A_parser", "B_cache", "C_formato", "tiempo_s",
                                                  "tasa_error", "registros"]].to_dict("records"),
            "anova_seg": tabla(seg), "anova_log": tabla(log), "modelo_log": modelo, "medias": medias.round(4).to_dict("records"),
            "dos_factores": d2.to_dict("records"), "anova_dos": tabla(E.anova_dos_vias(d2)),
            "k4": d3[["orden", "A", "B", "C", "D", "en_fraccion", "tiempo_s"]].to_dict("records"),
            "efectos_completo": efectos(d3), "efectos_fraccion": efectos(frac), "alias": ALIAS,
            "confirmacion": pd.read_csv(CARPETA_E2 / "experimento_confirmacion.csv").to_dict("records"),
            "resumen": leer(CARPETA_E2 / "experimento_resumen.json")}


def datos_e3() -> dict:
    m = leer(ruta("gold") / "multivariado_e3.json")
    if not m:
        return None
    try:  # perfil de cada mercado en unidades originales, para el panel de detalle
        x = MV.matriz_mercados()
        if "destino" in x.columns:
            x = x.set_index("destino")
        cols = ["precio_mediano", "volatilidad_cv", "amplitud_estacional", "pct_calibre5", "distancia_tecoman_km",
                "comercios_5km", "semanas"]
        for p in m["puntos"]:
            if p["destino"] in x.index:
                p["perfil"] = {c: (round(float(x.loc[p["destino"], c]), 2) if c in x.columns else None) for c in cols}
    except Exception as e:  # el mapa funciona aunque falte el perfil
        logger.warning(f"Sin perfil de mercados: {e}")
    return m


def generar() -> str:
    datos = {"generado": datetime.now().strftime("%d/%m/%Y %H:%M"),
             "e1": leer(ruta("gold") / "pronostico_e1.json"), "e2": datos_e2() if (CARPETA_E2 / "experimento_2k3.csv").exists() else None,
             "e3": datos_e3(), "pruebas": (leer(ruta("gold") / "pruebas_estadisticas.json") or {}).get("pruebas", [])}
    carga = json.dumps(datos, ensure_ascii=False, default=float).replace("</", "<\\/")
    html = PLANTILLA.replace("/*CSS*/", CSS + CSS_LAB).replace("__DATOS__", carga)
    destino = RAIZ / "docs" / "laboratorio.html"
    destino.write_text(html, encoding="utf-8")
    logger.info(f"Laboratorio estadístico: {destino} ({len(html) // 1024} KB, {len(datos['pruebas'])} pruebas)")
    return str(destino)


CSS_LAB = """
nav.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:14px 0 6px;position:sticky;top:0;background:var(--surface-0);padding:8px 0;z-index:5}
nav.tabs button,.seg button{font:inherit;font-size:14px;border:1px solid var(--border);background:var(--surface-1);color:var(--text-primary);
padding:7px 14px;border-radius:99px;cursor:pointer}
nav.tabs button[aria-selected=true],.seg button.on{background:var(--text-primary);color:var(--surface-1);border-color:var(--text-primary)}
.seg{display:inline-flex;gap:4px;flex-wrap:wrap;margin:4px 0}.seg button{padding:4px 11px;font-size:13px}
.ctl{display:flex;gap:18px;flex-wrap:wrap;align-items:center;margin:8px 0;font-size:14px;color:var(--text-secondary)}
select{font:inherit;font-size:14px;padding:5px 8px;border-radius:8px;border:1px solid var(--border);background:var(--surface-1);color:var(--text-primary)}
section.panel{display:none}section.panel.on{display:block}
.card{margin-top:14px}.card>p{margin:6px 0}
.big{font-size:34px;font-weight:700;letter-spacing:-.02em}.mut{color:var(--text-secondary);font-size:13px}
.badge{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600}
.si{background:var(--good-bg);color:var(--good)}.no{background:var(--surface-0);color:var(--text-secondary);border:1px solid var(--border)}
tr.hl td{background:var(--good-bg)}tr.dim td{opacity:.38}td.c{text-align:center;font-variant-numeric:tabular-nums}
.tablas{max-height:360px;overflow:auto}
.punto{cursor:pointer}.punto:hover{stroke:var(--text-primary);stroke-width:2}
.c1{fill:var(--series-1)}.c2{fill:var(--series-2)}.c3{fill:var(--series-3)}
.l1{stroke:var(--series-1)}.l2{stroke:var(--series-2)}.l3{stroke:var(--series-3)}.lg{stroke:var(--text-secondary)}
.banda{fill:var(--series-2);opacity:.16}.banda2{fill:var(--series-2);opacity:.09}
.barra{fill:var(--series-1)}.barra.neg{fill:var(--series-2)}.zona{fill:var(--series-1);opacity:.1}
#tip{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);font-size:12.5px;padding:6px 9px;
border-radius:8px;display:none;z-index:9;max-width:260px}
.kv{display:grid;grid-template-columns:auto 1fr;gap:2px 14px;font-size:14px}.kv b{font-variant-numeric:tabular-nums}
.toggle{display:flex;gap:10px;flex-wrap:wrap}.toggle label{display:flex;gap:6px;align-items:center;background:var(--surface-0);
padding:6px 10px;border-radius:8px;font-size:14px}
a{color:var(--series-1)}
"""

PLANTILLA = r"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LimónLab Colima · Laboratorio estadístico</title><style>/*CSS*/</style></head><body>
<header><h1>LimónLab <span>Colima</span> · Laboratorio estadístico</h1>
<p class="sub">La interfaz del Análisis Estadístico del observatorio: pronóstico (E1), diseño de experimentos (E2), análisis multivariado (E3)
y todas las pruebas de hipótesis. Cambia las opciones y las gráficas se recalculan con los datos reales.
<a href="index.html">← volver al tablero</a> · <a href="https://github.com/estrecard/Proyecto_Limones/tree/main/notebooks">notebooks</a></p>
<p class="mut" id="gen"></p></header>
<main>
<nav class="tabs" role="tablist">
<button role="tab" data-p="e1" aria-selected="true">E1 · Pronóstico</button>
<button role="tab" data-p="e2">E2 · Diseño de experimentos</button>
<button role="tab" data-p="e3">E3 · Multivariado</button>
<button role="tab" data-p="pr">Pruebas de hipótesis</button>
</nav>

<!-- ======================================================== E1 -->
<section class="panel on" id="e1">
<div class="card hall"><div class="tag">Pronóstico publicado</div><h3 id="e1-frase"></h3>
<div id="e1-fc"></div><p class="mut">Línea azul: precio observado. Naranja: pronóstico del modelo ganador; banda oscura = 80 %, clara = 95 %,
construidas con los errores reales del backtest. Pasa el cursor sobre la gráfica.</p></div>

<div class="card"><div class="tag">Selección del modelo con datos que no vio</div>
<h3>¿Qué tan bien habría pronosticado cada modelo?</h3>
<div class="ctl"><span>Modelo <select id="e1-mod"></select></span>
<span>Semanas adelante <span class="seg" id="e1-h"></span></span></div>
<div id="e1-bt"></div>
<div class="kpis" id="e1-met"></div>
<table id="e1-err"></table>
<p class="mut">Origen móvil: en cada semana de prueba, el modelo se reajusta solo con lo que se sabía hasta entonces. Gana el de menor error,
no el más sofisticado.</p></div>

<div class="grid2">
<div class="card"><div class="tag">Autocorrelación</div><h3>ACF y PACF (entrenamiento)</h3>
<div class="seg" id="e1-acfsel"><button class="on" data-v="acf">ACF</button><button data-v="pacf">PACF</button></div>
<div id="e1-acf"></div><p class="mut" id="e1-acfnota"></p></div>
<div class="card"><div class="tag">Orden del ARIMA</div><h3>Los 5 mejores por AIC</h3><table id="e1-aic"></table>
<p class="mut">d = 0 porque Dickey-Fuller rechaza la raíz unitaria; p y q se eligen por AIC y se contrastan con la PACF.</p></div>
</div>
<div class="card"><div class="tag">Supuestos del modelo ganador</div><h3>Pruebas de E1</h3><table class="pt" data-e="E1"></table></div>
</section>

<!-- ======================================================== E2 -->
<section class="panel" id="e2">
<div class="card hall"><div class="tag">Simulador del experimento 2³</div>
<h3>Elige una configuración del pipeline y mira cuánto tarda</h3>
<div class="toggle" id="e2-sim"></div>
<div class="kpis" id="e2-simk"></div>
<p class="mut">"Medido" = promedio de las 3 réplicas reales. "Modelo" = predicción del ANOVA en log(tiempo) con los términos significativos.
Todo se corrió contra copias locales de los boletines: cero peticiones al SNIIM.</p></div>

<div class="card"><div class="tag">Diseño</div><h3>Matriz del 2³ con bloques y orden aleatorio</h3>
<div class="ctl"><span>Bloque <span class="seg" id="e2-blq"></span></span></div>
<div class="tablas"><table id="e2-mat"></table></div>
<p class="mut">3 réplicas = 3 bloques (se corrió una réplica completa antes de la siguiente). Dentro de cada bloque el orden se sorteó con
semilla 2026. −1/+1 = nivel bajo/alto de cada factor.</p></div>

<div class="grid2">
<div class="card"><div class="tag">Efectos principales</div><h3>Media de log(tiempo) por nivel</h3><div id="e2-ef"></div></div>
<div class="card"><div class="tag">Interacción</div><h3 id="e2-int-t"></h3>
<div class="seg" id="e2-intsel"><button class="on" data-v="AB">parser × caché</button><button data-v="BC">formato × caché</button>
<button data-v="AC">parser × formato</button></div><div class="leyenda" id="e2-int-ley"></div><div id="e2-int"></div>
<p class="mut">Líneas no paralelas = interacción: el efecto de un factor depende del nivel del otro.</p></div>
</div>

<div class="card"><div class="tag">ANOVA del 2³</div><h3>¿Qué factores importan?</h3>
<div class="seg" id="e2-esc"><button class="on" data-v="log">log(tiempo) · válido</button><button data-v="seg">segundos · no cumple normalidad</button></div>
<table id="e2-anova"></table><p class="mut" id="e2-anova-n"></p></div>

<div class="grid2">
<div class="card"><div class="tag">Dos factores, 3 niveles</div><h3>Parser × volumen de boletines</h3>
<div class="leyenda"><span><i style="background:var(--series-1)"></i>html.parser</span><span><i style="background:var(--series-2)"></i>lxml</span></div><div id="e2-dos"></div>
<table id="e2-anova2"></table></div>
<div class="card"><div class="tag">Completo vs. fraccionado</div><h3>2⁴ (16 corridas) contra 2⁴⁻¹ (8 corridas)</h3>
<div class="seg" id="e2-fsel"><button class="on" data-v="todo">Ver las 16</button><button data-v="frac">Solo la fracción D = ABC</button></div>
<div class="tablas"><table id="e2-k4"></table></div></div>
</div>
<div class="card"><div class="tag">Alias y efectos</div><h3>¿La fracción estima lo mismo que el diseño completo?</h3>
<div class="leyenda"><span><i style="background:var(--series-1)"></i>2⁴ completo (16 corridas)</span><span><i style="background:var(--series-2)"></i>fracción 2⁴⁻¹ (8 corridas)</span></div>
<div id="e2-efk"></div><table id="e2-alias"></table>
<p class="mut">Relación definidora I = ABCD (resolución IV): cada efecto principal se confunde con una interacción triple y las interacciones dobles se
confunden entre sí. Ahorro: 8 de 16 corridas (50 %).</p></div>
<div class="card"><div class="tag">Confirmación</div><h3>Corrida de confirmación del óptimo</h3><div id="e2-conf"></div></div>
<div class="card"><div class="tag">Supuestos y significancia</div><h3>Pruebas de E2</h3><table class="pt" data-e="E2"></table></div>
</section>

<!-- ======================================================== E3 -->
<section class="panel" id="e3">
<div class="card hall"><div class="tag">Mapa multivariado</div><h3>Los mercados en sus dos componentes principales</h3>
<div class="ctl"><span>Color por <span class="seg" id="e3-col"><button class="on" data-v="cluster">clúster</button><button data-v="grupo">región</button></span></span></div>
<div class="leyenda" id="e3-ley"></div>
<div class="grid2" style="grid-template-columns:2fr 1fr"><div id="e3-map"></div><div id="e3-det" class="inc"></div></div>
<p class="mut">Da clic en un punto para ver el perfil del mercado. Los puntos cercanos tienen perfiles parecidos.</p></div>
<div class="grid2">
<div class="card"><div class="tag">Componentes</div><h3>Varianza explicada</h3><div id="e3-scree"></div><p class="mut" id="e3-scree-n"></p></div>
<div class="card"><div class="tag">Cargas</div><h3>¿Qué mide cada componente?</h3>
<div class="seg" id="e3-cpsel"></div><div id="e3-carg"></div><p class="mut" id="e3-carg-n"></p></div>
</div>
<div class="card"><div class="tag">MANOVA</div><h3>¿La región explica el perfil de precios?</h3><div id="e3-man"></div></div>
<div class="card"><div class="tag">Supuestos y comparación</div><h3>Pruebas de E3</h3><table class="pt" data-e="E3"></table></div>
</section>

<!-- ======================================================== PRUEBAS -->
<section class="panel" id="pr">
<div class="card"><div class="tag">Catálogo</div><h3 id="pr-t"></h3>
<div class="ctl"><span class="seg" id="pr-f"><button class="on" data-v="">Todas</button><button data-v="E1">E1</button><button data-v="E2">E2</button>
<button data-v="E3">E3</button></span><label><input type="checkbox" id="pr-rech"> solo las que rechazan H₀</label></div>
<table id="pr-tab"></table>
<p class="mut">α = 0.05. "Se rechaza H₀" no siempre es malo: en Dickey-Fuller significa que la serie sí es estacionaria; en Ljung-Box,
no rechazar es lo deseado. La columna "Qué significa" lo traduce para el proyecto.</p></div>
</section>
</main>
<div id="tip"></div>
<script id="datos" type="application/json">__DATOS__</script>
<script>
const D = JSON.parse(document.getElementById("datos").textContent);
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const NS = "http://www.w3.org/2000/svg";
const f2 = v => v == null ? "—" : (+v).toLocaleString("es-MX", {minimumFractionDigits: 2, maximumFractionDigits: 2});
const fp = p => p == null ? "—" : (p < 0.001 ? "< 0.001" : (+p).toFixed(4));
const fs = v => v == null ? "—" : (v < 1 ? (+v).toFixed(4) : f2(v));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
$("#gen").textContent = "Generado con los datos del " + D.generado + " · se regenera en cada ejecución del pipeline.";

// --- tooltip
const tip = $("#tip");
function showTip(ev, html) { tip.innerHTML = html; tip.style.display = "block";
  tip.style.left = Math.min(ev.clientX + 14, innerWidth - 270) + "px"; tip.style.top = (ev.clientY + 14) + "px"; }
function hideTip() { tip.style.display = "none"; }

// --- mini librería SVG
function svgEl(w, h) { const s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", `0 0 ${w} ${h}`); return s; }
function el(tag, attrs, parent, text) { const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function esc_(a, b, c, d) { return v => c + (v - a) / ((b - a) || 1) * (d - c); }
function ticks(a, b, n = 5) { const paso = Math.pow(10, Math.floor(Math.log10((b - a) / n || 1))); const m = [1, 2, 2.5, 5, 10].find(k => (b - a) / (k * paso) <= n) * paso;
  const out = []; for (let v = Math.ceil(a / m) * m; v <= b + 1e-9; v += m) out.push(+v.toFixed(6)); return out; }
function ejes(s, x, y, W, H, M, yt, fmt = f2) {
  for (const t of yt) { el("line", {x1: M.l, x2: W - M.r, y1: y(t), y2: y(t), class: "rejilla"}, s);
    el("text", {x: M.l - 6, y: y(t) + 4, class: "eje", "text-anchor": "end"}, s, fmt(t)); }
}
function lineas(cont, series, opts = {}) {
  // series: [{nombre, clase, puntos:[{x(Date|num), y}], punteada}]
  const W = opts.W || 760, H = opts.H || 280, M = {l: 46, r: 16, t: 14, b: 30};
  const s = svgEl(W, H); const todos = series.flatMap(z => z.puntos).concat(opts.extra || []);
  const xs = todos.map(p => +p.x), ys = todos.flatMap(p => [p.y, p.y0 ?? p.y, p.y1 ?? p.y]);
  const pad = opts.padX ? (Math.max(...xs) - Math.min(...xs)) * opts.padX : 0;
  const x = esc_(Math.min(...xs) - pad, Math.max(...xs) + pad, M.l, W - M.r);
  let ymin = opts.ymin ?? Math.min(...ys), ymax = Math.max(...ys); const pady = (ymax - ymin) * .06; ymin -= pady; ymax += pady;
  const y = esc_(ymin, ymax, H - M.b, M.t);
  ejes(s, x, y, W, H, M, ticks(ymin, ymax), opts.fmtY);
  (opts.bandas || []).forEach(b => { const ar = b.puntos.map(p => `${x(+p.x)},${y(p.y1)}`).concat(b.puntos.slice().reverse().map(p => `${x(+p.x)},${y(p.y0)}`));
    el("polygon", {points: ar.join(" "), class: b.clase}, s); });
  if (opts.zona) el("rect", {x: x(+opts.zona[0]), y: M.t, width: x(+opts.zona[1]) - x(+opts.zona[0]), height: H - M.b - M.t, class: "zona"}, s);
  series.forEach(z => { el("polyline", {points: z.puntos.map(p => `${x(+p.x)},${y(p.y)}`).join(" "), fill: "none", class: z.clase,
    "stroke-width": z.ancho || 2, "stroke-dasharray": z.punteada ? "5 4" : "", "stroke-linejoin": "round"}, s);
    if (z.marcas) z.puntos.forEach(p => el("circle", {cx: x(+p.x), cy: y(p.y), r: 3.2, class: z.clase.replace("l", "c")}, s)); });
  // eje x: fechas o números
  const esFecha = series[0].puntos[0].x instanceof Date;
  ticks(Math.min(...xs), Math.max(...xs), 6).forEach(t => { if (esFecha) return;
    el("text", {x: x(t), y: H - 8, class: "eje", "text-anchor": "middle"}, s, opts.fmtX ? opts.fmtX(t) : t); });
  if (esFecha) { const a = new Date(Math.min(...xs)), b = new Date(Math.max(...xs)); const meses = (b - a) / 2.6e9;
    const paso = meses > 30 ? 6 : meses > 12 ? 3 : 1;
    for (let d = new Date(a.getFullYear(), Math.ceil((a.getMonth() + 1) / paso) * paso, 1); d <= b; d.setMonth(d.getMonth() + paso)) {
      el("text", {x: x(+d), y: H - 8, class: "eje", "text-anchor": "middle"}, s,
        d.toLocaleDateString("es-MX", {month: "short", year: "2-digit"})); } }
  // cursor
  const guia = el("line", {y1: M.t, y2: H - M.b, class: "rejilla", "stroke-dasharray": "3 3", visibility: "hidden"}, s);
  const capa = el("rect", {x: M.l, y: M.t, width: W - M.l - M.r, height: H - M.t - M.b, fill: "transparent"}, s);
  capa.addEventListener("mousemove", ev => { const r = s.getBoundingClientRect(); const vx = (ev.clientX - r.left) * W / r.width;
    let best = null; series.forEach(z => z.puntos.forEach(p => { const dx = Math.abs(x(+p.x) - vx); if (!best || dx < best.dx) best = {dx, p}; }));
    if (!best) return; guia.setAttribute("x1", x(+best.p.x)); guia.setAttribute("x2", x(+best.p.x)); guia.setAttribute("visibility", "visible");
    const X = +best.p.x; const filas = series.map(z => { const q = z.puntos.find(p => +p.x === X); return q ? `${esc(z.nombre)}: <b>${(opts.fmtTip || f2)(q.y)}</b>` : ""; }).filter(Boolean);
    (opts.bandas || []).forEach(b => { const q = b.puntos.find(p => +p.x === X); if (q) filas.push(`${esc(b.nombre)}: ${f2(q.y0)} a ${f2(q.y1)}`); });
    showTip(ev, `<b>${esFecha ? new Date(X).toLocaleDateString("es-MX", {day: "numeric", month: "short", year: "numeric"}) : X}</b><br>${filas.join("<br>")}`); });
  capa.addEventListener("mouseleave", () => { hideTip(); guia.setAttribute("visibility", "hidden"); });
  cont.replaceChildren(s);
}
function barras(cont, datos, opts = {}) {
  // datos: [{etq, v, clase, tip}] ; barras verticales con línea de banda opcional
  const W = opts.W || 760, H = opts.H || 220, M = {l: opts.rot ? 64 : 46, r: 10, t: 12, b: opts.rot ? 96 : 28};
  const s = svgEl(W, H); const vs = datos.map(d => d.v).concat(opts.banda ? [opts.banda, -opts.banda] : []).concat([0]);
  const y = esc_(Math.min(...vs), Math.max(...vs), H - M.b, M.t);
  ejes(s, null, y, W, H, M, ticks(Math.min(...vs), Math.max(...vs)), opts.fmtY || (v => (+v).toFixed(1)));
  if (opts.banda) el("rect", {x: M.l, y: y(opts.banda), width: W - M.l - M.r, height: y(-opts.banda) - y(opts.banda), class: "zona"}, s);
  const bw = (W - M.l - M.r) / datos.length;
  datos.forEach((d, i) => { const x0 = M.l + i * bw + bw * .18, h = y(Math.min(d.v, 0)) - y(Math.max(d.v, 0));
    const r = el("rect", {x: x0, y: y(Math.max(d.v, 0)), width: Math.max(bw * .64, 2), height: Math.max(h, .5), rx: Math.min(4, bw * .2),
      class: "barra " + (d.clase || (d.v < 0 && opts.neg ? "neg" : ""))}, s);
    r.addEventListener("mousemove", ev => showTip(ev, d.tip || `${esc(d.etq)}: <b>${f2(d.v)}</b>`)); r.addEventListener("mouseleave", hideTip);
    if (opts.etq !== false && (datos.length <= 16 || i % Math.ceil(datos.length / 16) === 0)) {
      const t = el("text", {x: x0 + bw * .32, y: H - M.b + 16, class: "eje", "text-anchor": opts.rot ? "end" : "middle",
        transform: opts.rot ? `rotate(-35 ${x0 + bw * .32} ${H - M.b + 16})` : ""}, s, d.etq); } });
  el("line", {x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), stroke: "currentColor", "stroke-width": .6, opacity: .5}, s);
  cont.replaceChildren(s);
}
function seg(cont, valores, inicial, cb) {
  const c = typeof cont === "string" ? $(cont) : cont;
  if (valores) c.innerHTML = valores.map(([v, t]) => `<button data-v="${esc(v)}" class="${String(v) === String(inicial) ? "on" : ""}">${esc(t)}</button>`).join("");
  c.querySelectorAll("button").forEach(b => b.onclick = () => { c.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); cb(b.dataset.v); });
}
function tablaPruebas(tab, filtro, soloRech) {
  const ps = D.pruebas.filter(p => (!filtro || p.entrega === filtro) && (!soloRech || p.decision.startsWith("Se rechaza")));
  tab.innerHTML = `<tr><th>Prueba</th><th>H₀</th><th>Estadístico</th><th>p</th><th>Decisión</th><th>Qué significa</th></tr>` +
    ps.map(p => `<tr><td><b>${esc(p.prueba)}</b><div class="mut">${esc(p.pregunta)}</div></td><td>${esc(p.h0)}</td><td>${esc(p.estadistico)}</td>
    <td class="n">${fp(p.p_valor)}</td><td><span class="badge ${p.decision.startsWith("Se rechaza") ? "si" : "no"}">${esc(p.decision)}</span></td>
    <td>${esc(p.lectura)}</td></tr>`).join("");
  return ps.length;
}

// --- pestañas
$$("nav.tabs button").forEach(b => b.onclick = () => { $$("nav.tabs button").forEach(x => x.setAttribute("aria-selected", x === b));
  $$("section.panel").forEach(p => p.classList.toggle("on", p.id === b.dataset.p)); location.hash = b.dataset.p; });
if (location.hash) { const b = $(`nav.tabs button[data-p="${location.hash.slice(1)}"]`); if (b) b.click(); }
$$("table.pt").forEach(t => tablaPruebas(t, t.dataset.e, false));

// ===================================================================== E1
(function () {
  const e = D.e1; if (!e) { $("#e1").innerHTML = "<p>Falta data/gold/pronostico_e1.json</p>"; return; }
  const fecha = s => new Date(s + "T00:00:00");
  $("#e1-frase").textContent = e.frase_cliente;
  const hist = e.historia.slice(-60).map(p => ({x: fecha(p.semana), y: p.precio}));
  const ult = hist[hist.length - 1];
  const pr = [{x: ult.x, y: ult.y, y0: ult.y, y1: ult.y}].concat(e.pronostico.map(p => ({x: fecha(p.semana), y: p.pronostico, y0: p.bajo80, y1: p.alto80})));
  const pr95 = [{x: ult.x, y0: ult.y, y1: ult.y}].concat(e.pronostico.map(p => ({x: fecha(p.semana), y0: p.bajo95, y1: p.alto95})));
  lineas($("#e1-fc"), [{nombre: "Observado ($/kg)", clase: "l1", puntos: hist}, {nombre: "Pronóstico ($/kg)", clase: "l2", puntos: pr, punteada: true, marcas: true}],
    {bandas: [{nombre: "Intervalo 95 %", clase: "banda2", puntos: pr95}, {nombre: "Intervalo 80 %", clase: "banda", puntos: pr}], fmtTip: v => "$" + f2(v)});
  const modelos = [...new Set(e.backtest.map(b => b.modelo))];
  $("#e1-mod").innerHTML = modelos.map(m => `<option ${m === e.ganador ? "selected" : ""}>${esc(m)}</option>`).join("");
  let h = 1;
  function met(rs) { const er = rs.map(r => r.real - r.pronostico);
    return {MAE: er.reduce((a, b) => a + Math.abs(b), 0) / er.length, RMSE: Math.sqrt(er.reduce((a, b) => a + b * b, 0) / er.length),
      MAPE: 100 * rs.reduce((a, r) => a + Math.abs(r.real - r.pronostico) / Math.abs(r.real), 0) / rs.length}; }
  function pintar() {
    const m = $("#e1-mod").value; const rs = e.backtest.filter(b => b.modelo === m && b.h === h);
    const real = e.historia.filter(p => p.semana >= e.prueba_desde || p.semana >= rs[0].semana).map(p => ({x: fecha(p.semana), y: p.precio}));
    lineas($("#e1-bt"), [{nombre: "Real", clase: "l1", puntos: real}, {nombre: `${m} (a ${h} sem.)`, clase: "l2", puntos: rs.map(r => ({x: fecha(r.semana), y: r.pronostico})), punteada: true, marcas: true}],
      {H: 250, fmtTip: v => "$" + f2(v)});
    const k = met(rs), base = met(e.backtest.filter(b => b.modelo.toLowerCase().includes("semana pasada") && b.h === h));
    $("#e1-met").innerHTML = [["MAE", "$" + f2(k.MAE), `"semana pasada": $${f2(base.MAE)}`], ["RMSE", "$" + f2(k.RMSE), `"semana pasada": $${f2(base.RMSE)}`],
      ["MAPE", f2(k.MAPE) + " %", `"semana pasada": ${f2(base.MAPE)} %`],
      ["Contra la línea base", (k.MAE <= base.MAE ? "−" : "+") + f2(Math.abs(100 * (1 - k.MAE / base.MAE))) + " %", k.MAE <= base.MAE ? "menos error" : "más error"]]
      .map(([l, v, d]) => `<div class="kpi"><div class="l">${l} a ${h} semana${h > 1 ? "s" : ""}</div><div class="v">${v}</div><div class="d">${esc(d)}</div></div>`).join("");
    $("#e1-err").innerHTML = `<tr><th>Modelo</th><th class="n">MAE</th><th class="n">RMSE</th><th class="n">MAPE</th>${[1, 2, 3, 4].map(i => `<th class="n">MAE ${i} sem.</th>`).join("")}</tr>` +
      e.errores.map(r => `<tr class="${r.modelo === m ? "hl" : ""}"><td>${r.modelo === e.ganador ? "★ " : ""}${esc(r.modelo)}</td><td class="n">$${f2(r.MAE)}</td>
      <td class="n">$${f2(r.RMSE)}</td><td class="n">${f2(r.MAPE)} %</td>${[1, 2, 3, 4].map(i => `<td class="n">$${f2(r["MAE_h" + i])}</td>`).join("")}</tr>`).join("");
  }
  seg("#e1-h", [[1, "1"], [2, "2"], [3, "3"], [4, "4"]], 1, v => { h = +v; pintar(); });
  $("#e1-mod").onchange = pintar; pintar();
  function acf(cual) { const v = e[cual]; const ini = cual === "acf" ? 1 : 1;
    barras($("#e1-acf"), v.slice(ini).map((y, i) => ({etq: i + ini, v: y, clase: Math.abs(y) > e.banda_acf ? "" : "neg",
      tip: `Rezago ${i + ini}: <b>${y.toFixed(3)}</b>${Math.abs(y) > e.banda_acf ? " (significativo)" : ""}`})), {banda: e.banda_acf, fmtY: v => (+v).toFixed(1), W: 480, H: 260});
    const sig = v.map((y, i) => i >= 1 && Math.abs(y) > e.banda_acf ? i : null).filter(i => i);
    $("#e1-acfnota").textContent = `Azul = fuera de la banda del 95 % (±${e.banda_acf.toFixed(2)}). Rezagos significativos: ${sig.slice(0, 12).join(", ")}${sig.length > 12 ? "…" : ""}.` +
      (cual === "pacf" ? " La PACF se corta tras los primeros rezagos: un AR de orden bajo." : " La ACF decae poco a poco: memoria autorregresiva.");
  }
  seg("#e1-acfsel", null, "acf", acf); acf("acf");
  $("#e1-aic").innerHTML = "<tr><th>p</th><th>d</th><th>q</th><th class='n'>AIC</th></tr>" + e.arima_aic_top5.map((r, i) =>
    `<tr class="${i === 0 ? "hl" : ""}"><td>${r.p}</td><td>${r.d ?? e.d}</td><td>${r.q}</td><td class="n">${f2(r.AIC)}</td></tr>`).join("");
})();

// ===================================================================== E2
(function () {
  const e = D.e2; if (!e) { $("#e2").innerHTML = "<p>Faltan los datos del experimento (data/estadistica/).</p>"; return; }
  const N = e.niveles, F = {A: "A_parser", B: "B_cache", C: "C_formato"};
  const nombre = {A_parser: "Parser", B_cache: "Caché", C_formato: "Formato"};
  const sel = {A_parser: N.A_parser[0], B_cache: N.B_cache[0], C_formato: N.C_formato[0]};
  const x = (col, v) => v === N[col][1] ? 1 : -1;
  const peor = Math.max(...e.medias.map(m => m.media));
  $("#e2-sim").innerHTML = Object.keys(sel).map(col => `<label>${nombre[col]} <span class="seg" data-c="${col}">${N[col].map(v =>
    `<button data-v="${esc(v)}" class="${v === sel[col] ? "on" : ""}">${esc(v)}</button>`).join("")}</span></label>`).join("");
  function sim() {
    const m = e.medias.find(r => r.A_parser === sel.A_parser && r.B_cache === sel.B_cache && r.C_formato === sel.C_formato);
    const xa = x("A_parser", sel.A_parser), xb = x("B_cache", sel.B_cache), xc = x("C_formato", sel.C_formato);
    const cod = {A: xa, B: xb, C: xc, AB: xa * xb, AC: xa * xc, BC: xb * xc, ABC: xa * xb * xc};
    let lg = e.modelo_log.media; for (const k in e.modelo_log.efectos) lg += e.modelo_log.efectos[k] / 2 * cod[k];
    const mejor = Math.min(...e.medias.map(r => r.media));
    $("#e2-simk").innerHTML = [["Tiempo medido", fs(m.media) + " s", `± ${fs(m.de)} s (3 réplicas)`],
      ["Predicho por el modelo", fs(Math.exp(lg)) + " s", "ANOVA en log, términos significativos"],
      ["Contra la peor configuración", (peor / m.media).toFixed(m.media > .5 ? 1 : 0) + "× más rápido", `peor: ${fs(peor)} s`],
      ["¿Es la mejor?", m.media === mejor ? "Sí ★" : "No", m.media === mejor ? "lxml + caché + JSON" : `la mejor tarda ${fs(mejor)} s`]]
      .map(([l, v, d]) => `<div class="kpi"><div class="l">${l}</div><div class="v" style="font-size:24px">${v}</div><div class="d">${esc(d)}</div></div>`).join("");
  }
  $$("#e2-sim .seg").forEach(c => seg(c, null, null, v => { sel[c.dataset.c] = v; sim(); })); sim();
  // matriz
  function mat(b) { const rs = e.corridas.filter(r => !b || String(r.bloque) === b);
    $("#e2-mat").innerHTML = "<tr><th>Orden</th><th>Bloque</th><th>A parser</th><th>B caché</th><th>C formato</th><th class='c'>A</th><th class='c'>B</th><th class='c'>C</th><th class='n'>Tiempo (s)</th><th class='n'>Errores</th><th class='n'>Registros</th></tr>" +
      rs.map(r => `<tr><td>${r.orden}</td><td>${r.bloque}</td><td>${esc(r.A_parser)}</td><td>${esc(r.B_cache)}</td><td>${esc(r.C_formato)}</td>
      ${["A_parser", "B_cache", "C_formato"].map(c => `<td class="c">${x(c, r[c]) > 0 ? "+1" : "−1"}</td>`).join("")}
      <td class="n">${(+r.tiempo_s).toFixed(4)}</td><td class="n">${(100 * r.tasa_error).toFixed(0)} %</td><td class="n">${r.registros}</td></tr>`).join(""); }
  seg("#e2-blq", [["", "Todos"], ["1", "1"], ["2", "2"], ["3", "3"]], "", mat); mat("");
  // efectos principales (log)
  const lg = r => Math.log(r.tiempo_s);
  const ef = []; for (const col of ["A_parser", "B_cache", "C_formato"]) for (const v of N[col]) {
    const g = e.corridas.filter(r => r[col] === v); ef.push({etq: `${nombre[col]}: ${v}`, v: g.reduce((a, r) => a + lg(r), 0) / g.length,
      tip: `${nombre[col]} = ${esc(v)}: media log(t) <b>${(g.reduce((a, r) => a + lg(r), 0) / g.length).toFixed(3)}</b> · ${f2(Math.exp(g.reduce((a, r) => a + lg(r), 0) / g.length))} s`}); }
  barras($("#e2-ef"), ef, {fmtY: v => (+v).toFixed(1), H: 300, W: 480, rot: true});
  // interacción
  function inter(par) { const c1 = F[par[0]], c2 = F[par[1]];
    $("#e2-int-t").textContent = `Interacción ${par}: ${nombre[c1].toLowerCase()} según ${nombre[c2].toLowerCase()}`;
    const series = N[c1].map((v1, i) => ({nombre: `${nombre[c1]} = ${v1}`, clase: i ? "l2" : "l1", marcas: true,
      puntos: N[c2].map((v2, j) => { const g = e.corridas.filter(r => r[c1] === v1 && r[c2] === v2); return {x: j, y: g.reduce((a, r) => a + lg(r), 0) / g.length}; })}));
    $("#e2-int-ley").innerHTML = series.map((z, i) => `<span><i style="background:var(--series-${i + 1})"></i>${esc(z.nombre)}</span>`).join("");
    lineas($("#e2-int"), series, {H: 280, W: 480, padX: .18, fmtX: t => Number.isInteger(t) ? `${nombre[c2]}: ${N[c2][t] ?? ""}` : "", fmtY: v => (+v).toFixed(1),
      fmtTip: v => `log ${(+v).toFixed(3)} (${f2(Math.exp(v))} s)`});
  }
  seg("#e2-intsel", null, "AB", inter); inter("AB");
  // ANOVA
  const nf = {A: "A · parser", B: "B · caché", C: "C · formato", AB: "AB", AC: "AC", BC: "BC", ABC: "ABC"};
  function anova(esc_) { const t = esc_ === "log" ? e.anova_log : e.anova_seg;
    $("#e2-anova").innerHTML = "<tr><th>Fuente</th><th class='n'>Efecto</th><th class='n'>SS</th><th class='n'>gl</th><th class='n'>MS</th><th class='n'>F</th><th class='n'>p</th><th></th></tr>" +
      t.map(r => `<tr><td>${esc(nf[r.fuente] || r.fuente)}</td><td class="n">${r.efecto == null ? "" : (+r.efecto).toFixed(3)}${r.efecto != null && esc_ === "log" ? ` <span class="mut">(${(100 * (Math.exp(r.efecto) - 1)).toFixed(0)} %)</span>` : ""}</td>
      <td class="n">${r.SS == null ? "" : (+r.SS).toFixed(4)}</td><td class="n">${r.gl ?? ""}</td><td class="n">${r.MS == null ? "" : (+r.MS).toFixed(4)}</td>
      <td class="n">${r.F == null ? "" : (+r.F).toFixed(2)}</td><td class="n">${fp(r.p_valor)}</td>
      <td>${r.p_valor == null ? "" : `<span class="badge ${r.p_valor < .05 ? "si" : "no"}">${r.p_valor < .05 ? "significativo" : "no"}</span>`}</td></tr>`).join("");
    $("#e2-anova-n").textContent = esc_ === "log" ? "Escala válida: residuos normales (Shapiro p ≈ 0.80) y varianzas iguales (Levene p ≈ 0.86). Efecto en % = cambio del tiempo al pasar del nivel bajo al alto."
      : "En segundos los residuos NO son normales (Shapiro p ≈ 0.002): esta tabla se muestra solo para comparar. Nota que aquí el formato (C) parece no importar."; }
  seg("#e2-esc", null, "log", anova); anova("log");
  // dos factores
  const vols = [...new Set(e.dos_factores.map(r => r.volumen))].sort((a, b) => a - b), parsers = [...new Set(e.dos_factores.map(r => r.parser))];
  lineas($("#e2-dos"), parsers.map((p, i) => ({nombre: p, clase: i ? "l2" : "l1", marcas: true, puntos: vols.map(v => {
    const g = e.dos_factores.filter(r => r.parser === p && r.volumen === v); return {x: v, y: g.reduce((a, r) => a + r.tiempo_s, 0) / g.length}; })})),
    {H: 260, W: 480, padX: .08, fmtX: t => vols.includes(t) ? t + " bol." : "", fmtTip: v => f2(v) + " s", ymin: 0});
  $("#e2-anova2").innerHTML = "<tr><th>Fuente</th><th class='n'>gl</th><th class='n'>F</th><th class='n'>p</th></tr>" + e.anova_dos.map(r =>
    `<tr><td>${esc(r.fuente)}</td><td class="n">${r.gl}</td><td class="n">${r.F == null ? "" : (+r.F).toFixed(2)}</td><td class="n">${fp(r.p_valor)}</td></tr>`).join("");
  // 2^4
  function k4(v) { $("#e2-k4").innerHTML = "<tr><th>Orden</th><th class='c'>A</th><th class='c'>B</th><th class='c'>C</th><th class='c'>D</th><th class='c'>ABC</th><th>¿En la fracción?</th><th class='n'>Tiempo (s)</th></tr>" +
    e.k4.filter(r => v !== "frac" || r.en_fraccion).sort((a, b) => a.D - b.D || a.C - b.C || a.B - b.B || a.A - b.A).map(r =>
      `<tr class="${r.en_fraccion ? "hl" : ""}"><td>${r.orden}</td>${["A", "B", "C", "D"].map(k => `<td class="c">${r[k] > 0 ? "+" : "−"}</td>`).join("")}
      <td class="c">${r.A * r.B * r.C > 0 ? "+" : "−"}</td><td>${r.en_fraccion ? "sí (D = ABC)" : "no"}</td><td class="n">${(+r.tiempo_s).toFixed(4)}</td></tr>`).join(""); }
  seg("#e2-fsel", null, "todo", k4); k4("todo");
  const ks = Object.keys(e.efectos_completo);
  $("#e2-alias").innerHTML = "<tr><th>Efecto</th><th>Alias en la fracción</th><th class='n'>2⁴ completo</th><th class='n'>2⁴⁻¹</th><th class='n'>Diferencia</th></tr>" +
    ks.map(k => { const dif = e.efectos_fraccion[k] - e.efectos_completo[k];
      return `<tr class="${Math.abs(dif) > .2 ? "hl" : ""}"><td>${k}</td><td>${k} = ${e.alias[k]}</td><td class="n">${e.efectos_completo[k].toFixed(3)}</td>
      <td class="n">${e.efectos_fraccion[k].toFixed(3)}</td><td class="n">${dif.toFixed(3)}</td></tr>`; }).join("");
  barras($("#e2-efk"), ks.flatMap(k => [{etq: k + " (16)", v: e.efectos_completo[k], tip: `${k}, 2⁴ completo: <b>${e.efectos_completo[k].toFixed(3)}</b>`},
    {etq: k + " (8)", v: e.efectos_fraccion[k], clase: "neg", tip: `${k}, fracción: <b>${e.efectos_fraccion[k].toFixed(3)}</b> (alias ${k} = ${e.alias[k]})`}]),
    {H: 230, rot: true, fmtY: v => (+v).toFixed(1)});
  const c = e.confirmacion, r = e.resumen; const med = [...c.map(z => z.tiempo_s)].sort((a, b) => a - b); const mediana = (med[2] + med[3]) / 2;
  $("#e2-conf").innerHTML = `<div class="kpis"><div class="kpi"><div class="l">Óptimo</div><div class="v" style="font-size:22px">${esc(r.mejor_combinacion.A_parser)} · caché · ${esc(r.mejor_combinacion.C_formato).toUpperCase()}</div></div>
    <div class="kpi"><div class="l">Predicho</div><div class="v">${(+r.tiempo_predicho_s).toFixed(4)} s</div></div>
    <div class="kpi"><div class="l">Confirmación (mediana de ${c.length})</div><div class="v">${mediana.toFixed(4)} s</div><div class="d">1.ª corrida de calentamiento: ${(+c[0].tiempo_s).toFixed(3)} s</div></div>
    <div class="kpi"><div class="l">Errores en la confirmación</div><div class="v">${(100 * Math.max(...c.map(z => z.tasa_error))).toFixed(0)} %</div><div class="d">mismos registros en todas</div></div></div>`;
})();

// ===================================================================== E3
(function () {
  const e = D.e3; if (!e) { $("#e3").innerHTML = "<p>Falta data/gold/multivariado_e3.json</p>"; return; }
  let colorPor = "cluster";
  const ETQ = {precio_mediano: "Precio mediano ($/kg)", volatilidad_cv: "Volatilidad (CV %)", amplitud_estacional: "Amplitud estacional %",
    pct_calibre5: "% calibre #5", log_distancia_km: "log distancia", log_comercios_5km: "log comercios 5 km", log_poblacion: "log población",
    distancia_tecoman_km: "Distancia a Tecomán (km)", comercios_5km: "Comercios a 5 km", semanas: "Semanas observadas"};
  function cats() { return [...new Set(e.puntos.map(p => p[colorPor]))].sort(); }
  function mapa() {
    const W = 560, H = 380, M = {l: 34, r: 14, t: 14, b: 32}; const s = svgEl(W, H);
    const xs = e.puntos.map(p => p.CP1), ys = e.puntos.map(p => p.CP2);
    const x = esc_(Math.min(...xs) - .4, Math.max(...xs) + .4, M.l, W - M.r), y = esc_(Math.min(...ys) - .4, Math.max(...ys) + .4, H - M.b, M.t);
    el("line", {x1: x(0), x2: x(0), y1: M.t, y2: H - M.b, class: "rejilla"}, s); el("line", {x1: M.l, x2: W - M.r, y1: y(0), y2: y(0), class: "rejilla"}, s);
    const cs = cats();
    const puestas = [];
    e.puntos.slice().sort((a, b) => b.CP1 - a.CP1).forEach(p => { const c = el("circle", {cx: x(p.CP1), cy: y(p.CP2), r: 8, class: "punto c" + (cs.indexOf(p[colorPor]) + 1), stroke: "var(--surface-1)", "stroke-width": 2}, s);
      c.addEventListener("mousemove", ev => showTip(ev, `<b>${esc(p.ciudad)}</b><br>Clúster: ${esc(p.cluster)}<br>Región: ${esc(p.grupo)}<br>Precio: $${f2(p.precio)}/kg`));
      c.addEventListener("mouseleave", hideTip); c.addEventListener("click", () => detalle(p));
      const fin = x(p.CP1) > W * .72, tx = fin ? x(p.CP1) + 4 : x(p.CP1) + 11; let ty = fin ? y(p.CP2) - 12 : y(p.CP2) + 4;
      const choca = q => Math.abs(q.y - ty) < 13 && Math.abs(q.x - tx) < 95;
      if (puestas.some(choca)) ty += 14; if (puestas.some(choca)) return;     // sin espacio: queda en el tooltip y el panel
      puestas.push({x: tx, y: ty});
      el("text", {x: tx, y: ty, class: "etiqueta chica", "text-anchor": fin ? "end" : "start"}, s, p.ciudad); });
    const v = e.varianza_explicada;
    el("text", {x: W - M.r, y: H - 6, class: "eje", "text-anchor": "end"}, s, `CP1 · ${e.nombres.CP1} (${(100 * v[0]).toFixed(0)} %) →`);
    el("text", {x: M.l, y: 11, class: "eje"}, s, `↑ CP2 · ${e.nombres.CP2} (${(100 * v[1]).toFixed(0)} %)`);
    $("#e3-map").replaceChildren(s);
    $("#e3-ley").innerHTML = cs.map((c, i) => `<span><i style="background:var(--series-${i + 1})"></i>${esc(c)} (${e.puntos.filter(p => p[colorPor] === c).length})</span>`).join("");
  }
  function detalle(p) { const pf = p.perfil || {};
    $("#e3-det").innerHTML = `<h3>${esc(p.ciudad)}</h3><p class="mut">${esc(p.mercado)}</p><div class="kv">` +
      [["Clúster", esc(p.cluster)], ["Región", esc(p.grupo)], ["CP1", p.CP1.toFixed(2)], ["CP2", p.CP2.toFixed(2)]].concat(
        Object.entries(pf).filter(([k, v]) => v != null).map(([k, v]) => [ETQ[k] || k, Number.isInteger(v) ? v.toLocaleString("es-MX") : f2(v)])).map(([k, v]) => `<span>${k}</span><b>${v}</b>`).join("") + "</div>"; }
  seg("#e3-col", null, "cluster", v => { colorPor = v; mapa(); }); mapa();
  detalle(e.puntos.reduce((a, b) => b.CP1 > a.CP1 ? b : a));
  const av = e.autovalores; barras($("#e3-scree"), av.map((v, i) => ({etq: "CP" + (i + 1), v, clase: v >= 1 ? "" : "neg",
    tip: `CP${i + 1}: autovalor <b>${v.toFixed(2)}</b>, ${(100 * e.varianza_explicada[i]).toFixed(1)} % de la varianza`})), {H: 240, W: 480, fmtY: v => (+v).toFixed(1)});
  const n3 = e.varianza_explicada.slice(0, 3).reduce((a, b) => a + b, 0);
  $("#e3-scree-n").textContent = `Azul = autovalor ≥ 1 (criterio de Kaiser). Se conservan ${av.filter(v => v >= 1).length} componentes, que explican ${(100 * n3).toFixed(0)} % de la varianza.`;
  function carg(cp) { const c = e.cargas[cp];
    barras($("#e3-carg"), Object.entries(c).map(([k, v]) => ({etq: ETQ[k] || k, v, clase: Math.abs(v) >= .5 ? "" : "neg", tip: `${ETQ[k] || k}: <b>${v.toFixed(3)}</b>`})),
      {H: 320, W: 480, rot: true, fmtY: v => (+v).toFixed(1)});
    $("#e3-carg-n").textContent = `${cp} = "${e.nombres[cp] || ""}". Azul = carga fuerte (|carga| ≥ 0.5), que es la que da el nombre de negocio.`; }
  seg("#e3-cpsel", Object.keys(e.cargas).slice(0, 3).map(k => [k, k]), "CP1", carg); carg("CP1");
  const w = e.manova.wilks, p = e.manova.pillai;
  $("#e3-man").innerHTML = `<div class="kpis"><div class="kpi"><div class="l">Lambda de Wilks</div><div class="v">${w.lambda}</div><div class="d">F(${w.gl1}, ${w.gl2}) = ${w.F} · p = ${fp(w.p_valor)}</div></div>
    <div class="kpi"><div class="l">Traza de Pillai</div><div class="v">${p.traza}</div><div class="d">F(${p.gl1}, ${p.gl2}) = ${p.F} · p = ${fp(p.p_valor)}</div></div>
    <div class="kpi"><div class="l">Mardia (normalidad)</div><div class="v" style="font-size:22px">${e.mardia.normal_multivariada ? "Se cumple" : "No se cumple"}</div>
    <div class="d">asimetría p = ${fp(e.mardia.p_asimetria)} · curtosis p = ${fp(e.mardia.p_curtosis)}</div></div></div>
    <p><b>Conclusión:</b> ${p.p_valor > .05 ? "la región no explica el perfil de precios (precio, volatilidad y amplitud juntos)" : "la región sí cambia el perfil de precios"}.
    Una sola MANOVA en lugar de ${e.anovas_separados.length} ANOVAs evita inflar el error tipo I (hasta ${(100 * (1 - Math.pow(.95, e.anovas_separados.length))).toFixed(0)} % con α = 0.05)
    y toma en cuenta la correlación entre las respuestas. Grupos: ${Object.entries(e.grupos).map(([k, v]) => `${esc(k)} (${v})`).join(", ")}.</p>`;
})();

// ===================================================================== PRUEBAS
(function () { let f = "", rech = false;
  const pintar = () => { const n = tablaPruebas($("#pr-tab"), f, rech); $("#pr-t").textContent = `${n} de ${D.pruebas.length} pruebas de hipótesis del proyecto`; };
  seg("#pr-f", null, "", v => { f = v; pintar(); }); $("#pr-rech").onchange = ev => { rech = ev.target.checked; pintar(); }; pintar(); })();
</script></body></html>"""


if __name__ == "__main__":
    generar()
