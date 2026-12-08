"""Diccionario de datos de la capa Oro: genera docs/diccionario_datos_oro.md a partir de los archivos reales.

Por cada tabla de Oro lista sus columnas con tipo, porcentaje de faltantes, rango o ejemplos y descripción. Las
descripciones salen de DESCRIPCIONES (las mismas del dataset publicado) más las de columnas internas del pipeline.
Si aparece una columna sin descripción, se marca como "⚠ sin descripción" para que no pase desapercibida (y la
prueba automática falla).

Uso:
    python -m src.publicacion.diccionario
"""
from datetime import datetime

import pandas as pd

from src.publicacion.dataset import DESCRIPCIONES
from src.utils import RAIZ, obtener_logger, ruta

logger = obtener_logger("diccionario")

# Columnas internas que no se publican en dataset/ pero sí viven en Oro
INTERNAS = {
    "fecha": "Día hábil del boletín del SNIIM (AAAA-MM-DD)",
    "precio_frec": "Precio frecuente del día en $/kg, mediana entre las presentaciones que reportó el mercado ese día",
    "n_presentaciones": "Número de presentaciones distintas (caja, arpilla, kilo...) reportadas ese día; >1 indica conflicto resuelto con la mediana",
    "tendencia_obs": "Texto libre de 'observaciones' del SNIIM normalizado a categoría: Alza, Baja, Otra o Sin observación",
    "n_registros_plata": "Registros de la capa Plata que se consolidaron en esta fila (linaje)",
    "ids_plata": "Identificadores de los registros de Plata que originaron la fila, separados por '|' (linaje)",
    "tendencia_local": "Mediana móvil centrada de 15 días hábiles por mercado y calibre: separa la tendencia del ruido",
    "residuo_pct": "Desviación relativa del precio contra su tendencia local: (precio − tendencia) / tendencia",
    "z_robusto": "Z modificado de Iglewicz y Hoaglin sobre el residuo: 0.6745·(r − mediana)/MAD",
    "atipico_z": "Verdadero si |z robusto| > 3.5",
    "atipico_iqr": "Verdadero si el residuo queda fuera de Q1 − 1.5·IQR o Q3 + 1.5·IQR",
    "atipico_persistente": "Marcado por ambos criterios pero dura más de 2 días seguidos: se considera cambio de nivel real y NO se corrige",
    "atipico": "Marcado por ambos criterios y aislado (≤ 2 días): ruido que se corrige",
    "precio_frec_original": "Precio frecuente tal como llegó, antes de corregir atípicos (se conserva para auditoría)",
    "precio_frec_limpio": "Precio frecuente usado en el análisis: igual al original, salvo atípicos aislados, que se reemplazan por la tendencia local",
    "licencia_geo": "Licencia de los datos geográficos de origen (términos de libre uso del INEGI)",
}
for _var in ["precio", "lluvia_30d_mm", "lluvia_semana_mm", "temp_media", "tipo_cambio"]:
    INTERNAS[f"{_var}_minmax"] = f"{_var} reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json)"
    INTERNAS[f"{_var}_z"] = f"{_var} estandarizada con Z-score: (x − media) / desviación estándar"

TABLAS = [
    ("limon_semanal.csv", "Tabla analítica principal: una fila por mercado × calibre × semana, con clima, tipo de cambio, "
                          "geografía, jerarquías conceptuales, normalización y linaje.", ["destino", "calibre", "semana"]),
    ("limon_semanal_nacional.csv", "Variable objetivo del pronóstico (E1 de Análisis Estadístico): precio semanal "
                                   "nacional por calibre = mediana entre mercados, con covariables.", ["calibre", "semana"]),
    ("mercados_geo.csv", "Los mercados de destino con ubicación, población, distancia a Tecomán y comercios cercanos "
                         "(E2 de Ingeniería de Datos; variables del E3 de Análisis Estadístico).", ["destino"]),
    ("sniim_diario_limpio.csv", "Precio diario consolidado por mercado y calibre, con las banderas de atípicos y el "
                                "valor original para auditoría (paso intermedio hacia la tabla semanal).",
     ["fecha", "destino", "calibre"]),
]

ARCHIVOS_JSON = [
    ("parametros_normalizacion.json", "Mínimo, máximo, media y desviación de cada variable normalizada"),
    ("hallazgos.json", "Los 3 hallazgos del observatorio (pronóstico, temporada, mercados) con incertidumbre; lo lee el tablero"),
    ("pronostico_e1.json", "E1 de Análisis Estadístico: ADF, orden ARIMA por AIC, errores de los modelos, residuos y pronóstico a 4 semanas"),
    ("multivariado_e3.json", "E3 de Análisis Estadístico: Mardia, PCA (cargas y puntajes), clústeres y MANOVA por región"),
]


def descripcion(columna: str) -> str:
    return DESCRIPCIONES.get(columna) or INTERNAS.get(columna) or "⚠ sin descripción"


def tipo(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "booleano"
    if pd.api.types.is_integer_dtype(s):
        return "entero"
    if pd.api.types.is_float_dtype(s):
        return "decimal"
    if s.name in ("semana", "fecha", "fecha_captura") or str(s.name).startswith("fecha"):
        return "fecha"
    return "texto"


def rango(s: pd.Series) -> str:
    v = s.dropna()
    if v.empty:
        return "—"
    if pd.api.types.is_bool_dtype(v):
        return f"{int(v.sum())} verdaderos"
    if pd.api.types.is_numeric_dtype(v):
        return f"{v.min():.4g} a {v.max():.4g}"
    if tipo(s) == "fecha":
        return f"{v.min()} a {v.max()}"
    unicos = v.astype(str).unique()
    if len(unicos) <= 6:
        return ", ".join(sorted(unicos))
    return f"{len(unicos)} valores distintos"


def generar() -> str:
    partes = [f"""# Diccionario de datos — capa Oro

**LimónLab Colima** · generado automáticamente por `src/publicacion/diccionario.py` el {datetime.now():%d/%m/%Y %H:%M}
con los archivos reales de `data/gold/`. Vuelve a generarlo con `python -m src.publicacion.diccionario`.

La capa Oro es la que consumen el tablero, los notebooks de Análisis Estadístico y el dataset publicado
(`dataset/`, CC BY 4.0). Cada fila es rastreable hasta su archivo original de Bronce por las columnas de linaje.

| Tabla | Filas | Columnas | Llave primaria |
|---|---|---|---|
"""]
    detalles = []
    for archivo, que, llave in TABLAS:
        p = ruta("gold") / archivo
        if not p.exists():
            continue
        t = pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
        partes.append(f"| [`{archivo}`](#{archivo.replace('.', '')}) | {len(t):,} | {len(t.columns)} | {', '.join(llave)} |\n")
        filas = [f"| `{c}` | {tipo(t[c])} | {100 * t[c].isna().mean():.1f} % | {rango(t[c])} | {descripcion(c)} |"
                 for c in t.columns]
        detalles.append(f"\n## {archivo}\n\n{que}\n\n| Columna | Tipo | Faltantes | Rango o valores | Descripción |\n"
                        f"|---|---|---|---|---|\n" + "\n".join(filas) + "\n")
    partes += detalles
    partes.append("\n## Archivos de resultados (JSON)\n\n| Archivo | Contenido |\n|---|---|\n" +
                  "\n".join(f"| `data/gold/{a}` | {d} |" for a, d in ARCHIVOS_JSON if (ruta("gold") / a).exists()) + "\n")
    partes.append("""
## Convenciones

- **Precios** en pesos mexicanos por kilogramo ($/kg), precio frecuente al mayoreo reportado por el SNIIM; no es el
  precio pagado al productor.
- **`semana`** es el lunes de la semana (frecuencia W-MON).
- **`origen_valor`**: `observado` = dato real del SNIIM; `imputado` = hueco interior corto (máximo 2 semanas)
  rellenado por interpolación lineal; `sin_dato` = hueco largo, que se deja vacío y no se inventa.
- **Faltantes** = celdas vacías. Su mecanismo (MCAR/MAR/MNAR) se diagnostica en `docs/E1/reporte_limpieza.md`.
""")
    texto = "".join(partes)
    destino = RAIZ / "docs" / "diccionario_datos_oro.md"
    destino.write_text(texto, encoding="utf-8")
    faltan = texto.count("⚠ sin descripción")
    logger.info(f"Diccionario de Oro: {destino} ({faltan} columnas sin descripción)")
    return str(destino)


if __name__ == "__main__":
    generar()
