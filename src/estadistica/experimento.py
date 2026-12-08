"""E2 · Análisis Estadístico: experimento factorial sobre el propio extractor (ruta ingeniería).

Se corre contra una COPIA LOCAL de las páginas del SNIIM ya guardadas en Bronce: nunca contra el sitio.
Respuestas: tiempo de procesamiento (s) y tasa de error (archivos que fallan / archivos procesados).

Diseños:
  1. 2³ con bloques: A parser (html.parser | lxml) × B caché de lectura (sin | con) × C formato de escritura
     (CSV | JSON). 3 réplicas; cada réplica es un BLOQUE (controla la carga de la máquina en ese momento)
     y dentro de cada bloque el orden de los 8 tratamientos es ALEATORIO (semilla fija).
  2. Dos factores con tres niveles: parser (2) × volumen de archivos (60 | 120 | 240), 3 réplicas,
     orden completamente aleatorio → ANOVA de dos vías con interacción.
  3. 2⁴ completo (D = volumen 80 | 160) y su fracción 2⁴⁻¹ (generador D = ABC): mismas estimaciones de
     efectos principales con la mitad de corridas.
  4. Corrida de confirmación de la mejor combinación.

Uso:  python -m src.estadistica.experimento        (unos 2-3 minutos; escribe data/estadistica/*.csv)
"""
import json
import platform
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.ingest.sniim import leer_tabla
from src.utils import RAIZ, obtener_logger, ruta

logger = obtener_logger("experimento_e2")
SEMILLA = 2026
SALIDA = RAIZ / "data" / "estadistica"
NIVELES = {"A_parser": ["html.parser", "lxml"], "B_cache": ["sin", "con"], "C_formato": ["csv", "json"]}


def archivos_sniim(n: int) -> list:
    carpeta = ruta("bronze") / "sniim"
    metas = sorted(carpeta.glob("*.meta.json"))
    html = [carpeta / json.loads(m.read_text(encoding="utf-8"))["archivo"] for m in metas]
    html = [h for h in html if h.exists()]
    paso = max(1, len(html) // n)
    return html[::paso][:n]          # muestra repartida en todo el periodo


def preparar_cache(archivos: list) -> dict:
    """Caché ya construida (como en la ejecución diaria tras la optimización O1): no se mide su creación."""
    return {a.name: leer_tabla(a.read_text(encoding="utf-8"))["renglones"] for a in archivos}


def correr(parser: str, cache: str, formato: str, archivos: list, cache_dict: dict, carpeta: Path) -> dict:
    errores = 0
    t0 = time.perf_counter()
    filas = []
    for a in archivos:
        try:
            if cache == "con":
                renglones = cache_dict[a.name]
            else:
                renglones = leer_tabla(a.read_text(encoding="utf-8"), parser)["renglones"]
            filas.extend({**r, "archivo_origen": a.name} for r in renglones)
        except Exception:
            errores += 1
    df = pd.DataFrame(filas)
    destino = carpeta / f"salida.{formato}"
    if formato == "csv":
        df.to_csv(destino, index=False, encoding="utf-8")
    else:
        df.to_json(destino, orient="records", force_ascii=False)
    segundos = time.perf_counter() - t0
    return {"tiempo_s": round(segundos, 4), "tasa_error": errores / len(archivos), "registros": len(df)}


def entorno() -> dict:
    import bs4
    import lxml
    return {"sistema": f"{platform.system()} {platform.release()}", "python": platform.python_version(),
            "pandas": pd.__version__, "beautifulsoup4": bs4.__version__, "lxml": lxml.__version__}


def disenio_2k3(replicas=3, n_archivos=120) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    archivos = archivos_sniim(n_archivos)
    cache = preparar_cache(archivos)
    tratamientos = [(a, b, c) for a in NIVELES["A_parser"] for b in NIVELES["B_cache"] for c in NIVELES["C_formato"]]
    filas, orden = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for bloque in range(1, replicas + 1):
            for i in rng.permutation(len(tratamientos)):
                a, b, c = tratamientos[i]
                orden += 1
                filas.append({"orden": orden, "bloque": bloque, "A_parser": a, "B_cache": b, "C_formato": c,
                              **correr(a, b, c, archivos, cache, Path(tmp))})
    return pd.DataFrame(filas)


def disenio_dos_factores(replicas=3, volumenes=(60, 120, 240)) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA + 1)
    corridas = [(p, v) for p in NIVELES["A_parser"] for v in volumenes for _ in range(replicas)]
    archivos = {v: archivos_sniim(v) for v in volumenes}
    filas = []
    with tempfile.TemporaryDirectory() as tmp:
        for orden, i in enumerate(rng.permutation(len(corridas)), 1):
            p, v = corridas[i]
            filas.append({"orden": orden, "parser": p, "volumen": v,
                          **correr(p, "sin", "csv", archivos[v], {}, Path(tmp))})
    return pd.DataFrame(filas)


def disenio_2k4(volumenes=(80, 160)) -> pd.DataFrame:
    """2⁴ completo con una réplica, en orden aleatorio. La fracción 2⁴⁻¹ (D = ABC) se toma de aquí."""
    rng = np.random.default_rng(SEMILLA + 2)
    archivos = {v: archivos_sniim(v) for v in volumenes}
    caches = {v: preparar_cache(archivos[v]) for v in volumenes}
    combos = [(a, b, c, d) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1) for d in (-1, 1)]
    filas = []
    with tempfile.TemporaryDirectory() as tmp:
        for orden, i in enumerate(rng.permutation(len(combos)), 1):
            a, b, c, d = combos[i]
            v = volumenes[(d + 1) // 2]
            r = correr(NIVELES["A_parser"][(a + 1) // 2], NIVELES["B_cache"][(b + 1) // 2],
                       NIVELES["C_formato"][(c + 1) // 2], archivos[v], caches[v], Path(tmp))
            filas.append({"orden": orden, "A": a, "B": b, "C": c, "D": d, "en_fraccion": a * b * c == d, **r})
    return pd.DataFrame(filas)


def confirmacion(parser, cache, formato, repeticiones=6, n_archivos=120) -> pd.DataFrame:
    archivos = archivos_sniim(n_archivos)
    cache_dict = preparar_cache(archivos)
    with tempfile.TemporaryDirectory() as tmp:
        return pd.DataFrame([{"corrida": i + 1, **correr(parser, cache, formato, archivos, cache_dict, Path(tmp))}
                             for i in range(repeticiones)])


# ----------------------------------------------------------------------------- análisis
def codificar(df: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=df.index)
    for f, (bajo, alto) in NIVELES.items():
        x[f[0]] = np.where(df[f] == alto, 1, -1)
    return x


def anova_2k(df: pd.DataFrame, respuesta="tiempo_s", con_bloques=True) -> pd.DataFrame:
    """ANOVA de efectos fijos para un 2³ balanceado: columnas de contraste ortogonales (±1)."""
    x = codificar(df)
    y = df[respuesta].to_numpy(float)
    columnas = {"A": x["A"], "B": x["B"], "C": x["C"], "AB": x["A"] * x["B"], "AC": x["A"] * x["C"],
                "BC": x["B"] * x["C"], "ABC": x["A"] * x["B"] * x["C"]}
    filas, ss_modelo, gl_modelo = [], 0.0, 0
    for nombre, col in columnas.items():
        col = col.to_numpy(float)
        ss = (col @ (y - y.mean())) ** 2 / (col @ col)
        efecto = y[col > 0].mean() - y[col < 0].mean()
        filas.append({"fuente": nombre, "efecto": efecto, "SS": ss, "gl": 1})
        ss_modelo += ss
        gl_modelo += 1
    ss_total = float(((y - y.mean()) ** 2).sum())
    if con_bloques and "bloque" in df:
        medias_b = df.groupby("bloque")[respuesta].mean()
        nb = df.groupby("bloque").size()
        ss_b = float((nb * (medias_b - y.mean()) ** 2).sum())
        filas.append({"fuente": "Bloque (réplica)", "efecto": np.nan, "SS": ss_b, "gl": len(medias_b) - 1})
        ss_modelo += ss_b
        gl_modelo += len(medias_b) - 1
    ss_e = ss_total - ss_modelo
    gl_e = len(y) - 1 - gl_modelo
    mse = ss_e / gl_e
    tabla = pd.DataFrame(filas)
    tabla["MS"] = tabla["SS"] / tabla["gl"]
    tabla["F"] = tabla["MS"] / mse
    tabla["p_valor"] = stats.f.sf(tabla["F"], tabla["gl"], gl_e)
    tabla = pd.concat([tabla, pd.DataFrame([{"fuente": "Error", "SS": ss_e, "gl": gl_e, "MS": mse},
                                            {"fuente": "Total", "SS": ss_total, "gl": len(y) - 1}])], ignore_index=True)
    return tabla


def anova_dos_vias(df: pd.DataFrame, a="parser", b="volumen", respuesta="tiempo_s") -> pd.DataFrame:
    """ANOVA de dos vías balanceado con interacción (efectos fijos)."""
    y = df[respuesta]
    gm = y.mean()
    na, nb = df[a].nunique(), df[b].nunique()
    r = len(df) // (na * nb)
    ma, mb = df.groupby(a)[respuesta].mean(), df.groupby(b)[respuesta].mean()
    mab = df.groupby([a, b])[respuesta].mean()
    ss_a = nb * r * ((ma - gm) ** 2).sum()
    ss_b = na * r * ((mb - gm) ** 2).sum()
    ss_ab = r * sum((mab[(i, j)] - ma[i] - mb[j] + gm) ** 2 for i in ma.index for j in mb.index)
    ss_e = sum(((g[respuesta] - g[respuesta].mean()) ** 2).sum() for _, g in df.groupby([a, b]))
    gl = {"A": na - 1, "B": nb - 1, "AB": (na - 1) * (nb - 1), "E": na * nb * (r - 1)}
    mse = ss_e / gl["E"]
    filas = [{"fuente": a, "SS": ss_a, "gl": gl["A"]}, {"fuente": b, "SS": ss_b, "gl": gl["B"]},
             {"fuente": f"{a} × {b}", "SS": ss_ab, "gl": gl["AB"]}]
    t = pd.DataFrame(filas)
    t["MS"] = t["SS"] / t["gl"]
    t["F"] = t["MS"] / mse
    t["p_valor"] = stats.f.sf(t["F"], t["gl"], gl["E"])
    return pd.concat([t, pd.DataFrame([{"fuente": "Error", "SS": ss_e, "gl": gl["E"], "MS": mse}])], ignore_index=True)


def efectos_principales_2k(df: pd.DataFrame, factores=("A", "B", "C", "D"), respuesta="tiempo_s") -> pd.Series:
    return pd.Series({f: df.loc[df[f] > 0, respuesta].mean() - df.loc[df[f] < 0, respuesta].mean() for f in factores})


def residuos_2k(df: pd.DataFrame, respuesta="tiempo_s") -> np.ndarray:
    """Residuo = observación − media de su tratamiento (modelo completo)."""
    medias = df.groupby(list(NIVELES))[respuesta].transform("mean")
    return (df[respuesta] - medias).to_numpy()


def ejecutar():
    SALIDA.mkdir(parents=True, exist_ok=True)
    logger.info("Experimento E2: 2³ con bloques...")
    d1 = disenio_2k3()
    d1.to_csv(SALIDA / "experimento_2k3.csv", index=False)
    logger.info("Experimento E2: dos factores (parser × volumen)...")
    d2 = disenio_dos_factores()
    d2.to_csv(SALIDA / "experimento_dos_factores.csv", index=False)
    logger.info("Experimento E2: 2⁴ completo y fracción 2⁴⁻¹...")
    d3 = disenio_2k4()
    d3.to_csv(SALIDA / "experimento_2k4.csv", index=False)
    medias = d1.groupby(list(NIVELES))["tiempo_s"].mean().sort_values()
    mejor = medias.index[0]
    logger.info(f"Experimento E2: confirmación de {mejor}...")
    d4 = confirmacion(*mejor)
    d4.to_csv(SALIDA / "experimento_confirmacion.csv", index=False)
    resumen = {"entorno": entorno(), "mejor_combinacion": dict(zip(NIVELES, mejor)),
               "tiempo_predicho_s": round(float(medias.iloc[0]), 4),
               "tiempo_confirmacion_s": round(float(d4["tiempo_s"].mean()), 4),
               "tiempo_confirmacion_mediana_s": round(float(d4["tiempo_s"].median()), 4),   # la 1.ª corrida es de calentamiento
               "tiempo_peor_s": round(float(medias.iloc[-1]), 4)}
    (SALIDA / "experimento_resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(f"Experimento E2 listo: {resumen}")
    return resumen


if __name__ == "__main__":
    ejecutar()
