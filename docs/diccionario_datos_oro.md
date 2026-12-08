# Diccionario de datos — capa Oro

**LimónLab Colima** · generado automáticamente por `src/publicacion/diccionario.py` el 07/12/2026 15:51
con los archivos reales de `data/gold/`. Vuelve a generarlo con `python -m src.publicacion.diccionario`.

La capa Oro es la que consumen el tablero, los notebooks de Análisis Estadístico y el dataset publicado
(`dataset/`, CC BY 4.0). Cada fila es rastreable hasta su archivo original de Bronce por las columnas de linaje.

| Tabla | Filas | Columnas | Llave primaria |
|---|---|---|---|
| [`limon_semanal.csv`](#limon_semanalcsv) | 3,478 | 52 | destino, calibre, semana |
| [`limon_semanal_nacional.csv`](#limon_semanal_nacionalcsv) | 714 | 13 | calibre, semana |
| [`mercados_geo.csv`](#mercados_geocsv) | 18 | 16 | destino |
| [`sniim_diario_limpio.csv`](#sniim_diario_limpiocsv) | 15,431 | 23 | fecha, destino, calibre |

## limon_semanal.csv

Tabla analítica principal: una fila por mercado × calibre × semana, con clima, tipo de cambio, geografía, jerarquías conceptuales, normalización y linaje.

| Columna | Tipo | Faltantes | Rango o valores | Descripción |
|---|---|---|---|---|
| `destino` | texto | 0.0 % | 16 valores distintos | Central de abasto del SNIIM (estado: nombre del mercado) donde se registró el precio |
| `producto` | texto | 0.0 % | Limón c/semilla # 3, Limón c/semilla # 4, Limón c/semilla # 5, Limón c/semilla sin clasificación | Producto del SNIIM: limón con semilla de Colima por calibre (# 2 a # 5 o sin clasificación) |
| `semana` | fecha | 0.0 % | 2023-01-02 a 2026-11-30 | Lunes de la semana (ISO, semanas de lunes a domingo) |
| `precio` | decimal | 4.1 % | 9.33 a 74.66 | Precio frecuente promedio de la semana en pesos por kilogramo (MXN/kg), ya limpio de atípicos; imputado si origen_valor = imputado |
| `precio_min` | decimal | 4.4 % | 8 a 73.33 | Precio mínimo reportado en la semana (MXN/kg) |
| `precio_max` | decimal | 4.4 % | 9.33 a 91.33 | Precio máximo reportado en la semana (MXN/kg) |
| `dias_reportados` | entero | 0.0 % | 0 a 5 | Días de la semana con publicación del SNIIM para esa serie (0 si no hubo) |
| `atipicos_corregidos` | entero | 0.0 % | 0 a 1 | Días de la semana cuyo precio se marcó como atípico (z robusto e IQR) y se reemplazó por la tendencia local |
| `estado` | texto | 0.0 % | 13 valores distintos | Estado de la república donde está el mercado |
| `calibre` | texto | 0.0 % | #3, #4, #5, S/C | Calibre abreviado: #2, #3, #4, #5 o S/C (sin clasificación) |
| `archivos_bronce` | texto | 4.4 % | 267 valores distintos | Linaje: archivos de la capa Bronce (HTML del SNIIM) de los que sale el precio, separados por ';' |
| `fecha_captura` | fecha | 4.4 % | 2026-11-12T00:32:08 a 2026-12-05T07:50:53 | Linaje: fecha y hora en que se descargó del SNIIM el dato más reciente de la semana |
| `imputado` | booleano | 0.0 % | 11 verdaderos | Verdadero si el precio de la semana se rellenó por interpolación lineal (huecos de hasta 2 semanas) |
| `origen_valor` | texto | 0.0 % | imputado, observado, sin_dato | Linaje del precio: observado (viene del SNIIM), imputado (interpolado) o sin_dato (hueco largo, no se imputa) |
| `lluvia_semana_mm` | decimal | 0.0 % | 0 a 269.8 | Lluvia acumulada en la semana en Tecomán, Colima (mm), Open-Meteo |
| `temp_media` | decimal | 0.0 % | 21.4 a 30.47 | Temperatura media de la semana en Tecomán (°C) |
| `temp_max` | decimal | 0.0 % | 28.3 a 39 | Temperatura máxima de la semana en Tecomán (°C) |
| `temp_min` | decimal | 0.0 % | 14.3 a 25.1 | Temperatura mínima de la semana en Tecomán (°C) |
| `lluvia_30d_mm` | decimal | 0.0 % | 0 a 438.6 | Lluvia acumulada en los 30 días previos al cierre de la semana en Tecomán (mm) |
| `archivo_bronce_clima` | texto | 0.0 % | open_meteo_20261112_000739.json, open_meteo_20261112_234127.json;open_meteo_20261113_172347.json;open_meteo_20261114_062703.json;open_meteo_20261117_075744.json;open_meteo_20261118_073220.json, open_meteo_20261119_072853.json;open_meteo_20261120_071920.json;open_meteo_20261121_071137.json;open_meteo_20261123_021644.json;open_meteo_20261124_095645.json;open_meteo_20261125_083821.json, open_meteo_20261126_082153.json;open_meteo_20261127_083751.json;open_meteo_20261128_075225.json;open_meteo_20261201_213001.json;open_meteo_20261202_214022.json, open_meteo_20261202_214022.json;open_meteo_20261204_010740.json;open_meteo_20261205_075055.json, open_meteo_20261205_075055.json | Linaje: archivo(s) de Bronce de Open-Meteo de los que sale el clima de la semana |
| `fecha_captura_clima` | fecha | 0.0 % | 2026-11-12T00:07:39 a 2026-12-05T07:50:55 | Linaje: fecha y hora de descarga del clima |
| `tipo_cambio` | decimal | 0.0 % | 16.53 a 20.68 | Tipo de cambio FIX pesos por dólar, promedio de la semana (días sin publicación con el último valor vigente) |
| `archivo_bronce_banxico` | texto | 0.0 % | banxico_20261112_000458.json, banxico_20261112_000458.json;banxico_20261112_234127.json;banxico_20261113_172347.json, banxico_20261114_062704.json;banxico_20261117_075744.json;banxico_20261118_073220.json;banxico_20261119_072853.json;banxico_20261120_071920.json, banxico_20261123_021644.json;banxico_20261124_095645.json;banxico_20261125_083822.json;banxico_20261126_082154.json;banxico_20261127_083751.json, banxico_20261128_075225.json;banxico_20261201_213009.json;banxico_20261202_214022.json;banxico_20261204_010741.json, banxico_20261205_075056.json | Linaje: archivo(s) de Bronce de Banxico de los que sale el tipo de cambio |
| `fecha_captura_banxico` | fecha | 0.0 % | 2026-11-12T00:04:58 a 2026-12-05T07:50:56 | Linaje: fecha y hora de descarga del tipo de cambio |
| `lat` | decimal | 0.0 % | 17.99 a 31.75 | Latitud de la localidad del mercado (grados, WGS84), INEGI |
| `lon` | decimal | 0.0 % | -111 a -92.92 | Longitud de la localidad del mercado (grados, WGS84), INEGI |
| `poblacion` | decimal | 0.0 % | 1.384e+05 a 1.502e+06 | Población total de la localidad del mercado según el Catálogo Único del INEGI |
| `distancia_tecoman_km` | decimal | 0.0 % | 39.8 a 1442 | Distancia en línea recta de Tecomán (origen del limón) al mercado, en km (EPSG:6372) |
| `fruterias_5km` | entero | 0.0 % | 47 a 1569 | Comercios al por menor de frutas y verduras registrados en el DENUE a 5 km de la localidad |
| `mayoristas_5km` | entero | 0.0 % | 2 a 524 | Comercios al por mayor de frutas y verduras registrados en el DENUE a 5 km de la localidad |
| `comercios_5km` | entero | 0.0 % | 53 a 2093 | Suma de fruterías y mayoristas de frutas y verduras a 5 km (indicador relativo, no censo) |
| `archivo_bronce_geo` | texto | 0.0 % | 15 valores distintos | Linaje: archivo de Bronce del INEGI con la ubicación de la localidad |
| `archivo_bronce_comercios` | texto | 0.0 % | 15 valores distintos | Linaje: archivo de Bronce del INEGI (DENUE, anonimizado) con los comercios cercanos |
| `fecha_captura_geo` | fecha | 0.0 % | 2026-11-22T00:02:10 a 2026-11-22T00:03:04 | Linaje: fecha y hora de descarga de la ubicación |
| `mes` | entero | 0.0 % | 1 a 12 | Mes de la semana (1-12) |
| `trimestre` | entero | 0.0 % | 1 a 4 | Trimestre de la semana (1-4) |
| `anio` | entero | 0.0 % | 2023 a 2026 | Año de la semana |
| `temporada` | texto | 0.0 % | Alta oferta (may-sep), Baja oferta (ene-abr), Transición (oct-dic) | Temporada del ciclo del limón en Colima: Baja oferta (ene-abr), Alta oferta (may-sep), Transición (oct-dic) |
| `region` | texto | 0.0 % | Centro-Norte, Golfo-Sureste, Noroeste, Norte, Occidente | Región del país del mercado (Noroeste, Norte, Centro-Norte, Occidente, Golfo-Sureste) |
| `tamano` | texto | 0.0 % | Grande, Mediano, Sin clasificar | Tamaño del limón según el calibre: Chico, Mediano, Grande o Sin clasificar |
| `lluvia_30d_nivel` | texto | 0.0 % | Alta, Baja, Media | Tercil de lluvia de 30 días: Baja, Media o Alta |
| `precio_nivel` | texto | 4.1 % | Alto, Bajo, Medio | Tercil del precio semanal: Bajo, Medio o Alto |
| `precio_minmax` | decimal | 4.1 % | 0 a 1 | precio reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json) |
| `precio_z` | decimal | 4.1 % | -1.928 a 5.967 | precio estandarizada con Z-score: (x − media) / desviación estándar |
| `lluvia_30d_mm_minmax` | decimal | 0.0 % | 0 a 1 | lluvia_30d_mm reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json) |
| `lluvia_30d_mm_z` | decimal | 0.0 % | -0.7634 a 3.605 | lluvia_30d_mm estandarizada con Z-score: (x − media) / desviación estándar |
| `lluvia_semana_mm_minmax` | decimal | 0.0 % | 0 a 1 | lluvia_semana_mm reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json) |
| `lluvia_semana_mm_z` | decimal | 0.0 % | -0.5399 a 7.39 | lluvia_semana_mm estandarizada con Z-score: (x − media) / desviación estándar |
| `temp_media_minmax` | decimal | 0.0 % | 0 a 1 | temp_media reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json) |
| `temp_media_z` | decimal | 0.0 % | -2.775 a 2.377 | temp_media estandarizada con Z-score: (x − media) / desviación estándar |
| `tipo_cambio_minmax` | decimal | 0.0 % | 0 a 1 | tipo_cambio reescalada a [0, 1] con Min-Max (parámetros en parametros_normalizacion.json) |
| `tipo_cambio_z` | decimal | 0.0 % | -1.53 a 2.167 | tipo_cambio estandarizada con Z-score: (x − media) / desviación estándar |

## limon_semanal_nacional.csv

Variable objetivo del pronóstico (E1 de Análisis Estadístico): precio semanal nacional por calibre = mediana entre mercados, con covariables.

| Columna | Tipo | Faltantes | Rango o valores | Descripción |
|---|---|---|---|---|
| `producto` | texto | 0.0 % | Limón c/semilla # 3, Limón c/semilla # 4, Limón c/semilla # 5, Limón c/semilla sin clasificación | Producto del SNIIM: limón con semilla de Colima por calibre (# 2 a # 5 o sin clasificación) |
| `calibre` | texto | 0.0 % | #3, #4, #5, S/C | Calibre abreviado: #2, #3, #4, #5 o S/C (sin clasificación) |
| `semana` | fecha | 0.0 % | 2023-01-02 a 2026-11-30 | Lunes de la semana (ISO, semanas de lunes a domingo) |
| `precio_mediana` | decimal | 0.0 % | 14.59 a 42.12 | Mediana del precio semanal entre los mercados que reportaron ese calibre (MXN/kg) |
| `mercados` | entero | 0.0 % | 1 a 12 | Número de mercados que reportaron ese calibre en la semana |
| `lluvia_semana_mm` | decimal | 0.0 % | 0 a 269.8 | Lluvia acumulada en la semana en Tecomán, Colima (mm), Open-Meteo |
| `lluvia_30d_mm` | decimal | 0.0 % | 0 a 438.6 | Lluvia acumulada en los 30 días previos al cierre de la semana en Tecomán (mm) |
| `temp_media` | decimal | 0.0 % | 21.4 a 30.47 | Temperatura media de la semana en Tecomán (°C) |
| `temp_max` | decimal | 0.0 % | 28.3 a 39 | Temperatura máxima de la semana en Tecomán (°C) |
| `tipo_cambio` | decimal | 0.0 % | 16.53 a 20.68 | Tipo de cambio FIX pesos por dólar, promedio de la semana (días sin publicación con el último valor vigente) |
| `mes` | entero | 0.0 % | 1 a 12 | Mes de la semana (1-12) |
| `anio` | entero | 0.0 % | 2023 a 2026 | Año de la semana |
| `temporada` | texto | 0.0 % | Alta oferta (may-sep), Baja oferta (ene-abr), Transición (oct-dic) | Temporada del ciclo del limón en Colima: Baja oferta (ene-abr), Alta oferta (may-sep), Transición (oct-dic) |

## mercados_geo.csv

Los mercados de destino con ubicación, población, distancia a Tecomán y comercios cercanos (E2 de Ingeniería de Datos; variables del E3 de Análisis Estadístico).

| Columna | Tipo | Faltantes | Rango o valores | Descripción |
|---|---|---|---|---|
| `destino` | texto | 0.0 % | 18 valores distintos | Central de abasto del SNIIM (estado: nombre del mercado) donde se registró el precio |
| `ciudad` | texto | 0.0 % | 16 valores distintos | Ciudad del mercado usada para ubicarlo |
| `cve_ent` | entero | 0.0 % | 1 a 32 | Clave INEGI de la entidad federativa (2 dígitos) |
| `cvegeo` | entero | 0.0 % | 1.001e+07 a 3.206e+08 | Clave geoestadística INEGI de la localidad (9 dígitos) |
| `localidad_inegi` | texto | 0.0 % | 16 valores distintos | Nombre oficial de la localidad en el Catálogo Único del INEGI |
| `poblacion` | decimal | 0.0 % | 1.384e+05 a 1.502e+06 | Población total de la localidad del mercado según el Catálogo Único del INEGI |
| `lat` | decimal | 0.0 % | 17.99 a 31.75 | Latitud de la localidad del mercado (grados, WGS84), INEGI |
| `lon` | decimal | 0.0 % | -111 a -92.92 | Longitud de la localidad del mercado (grados, WGS84), INEGI |
| `distancia_tecoman_km` | decimal | 0.0 % | 39.8 a 1442 | Distancia en línea recta de Tecomán (origen del limón) al mercado, en km (EPSG:6372) |
| `fruterias_5km` | entero | 0.0 % | 47 a 1569 | Comercios al por menor de frutas y verduras registrados en el DENUE a 5 km de la localidad |
| `mayoristas_5km` | entero | 0.0 % | 2 a 524 | Comercios al por mayor de frutas y verduras registrados en el DENUE a 5 km de la localidad |
| `comercios_5km` | entero | 0.0 % | 53 a 2093 | Suma de fruterías y mayoristas de frutas y verduras a 5 km (indicador relativo, no censo) |
| `archivo_bronce_ciudad` | texto | 0.0 % | 16 valores distintos | Linaje: archivo de Bronce del INEGI con la ubicación de la localidad |
| `fecha_captura_ciudad` | fecha | 0.0 % | 2026-11-22T00:02:10 a 2026-11-22T00:03:04 | Linaje: fecha y hora de descarga de la ubicación |
| `archivo_bronce_comercios` | texto | 0.0 % | 16 valores distintos | Linaje: archivo de Bronce del INEGI (DENUE, anonimizado) con los comercios cercanos |
| `licencia_geo` | texto | 0.0 % | Términos de libre uso de la información del INEGI — Fuente: INEGI (Catálogo Único de Claves Geoestadísticas y DENUE) | Licencia de los datos geográficos de origen (términos de libre uso del INEGI) |

## sniim_diario_limpio.csv

Precio diario consolidado por mercado y calibre, con las banderas de atípicos y el valor original para auditoría (paso intermedio hacia la tabla semanal).

| Columna | Tipo | Faltantes | Rango o valores | Descripción |
|---|---|---|---|---|
| `fecha` | fecha | 0.0 % | 2023-01-02 a 2026-12-04 | Día hábil del boletín del SNIIM (AAAA-MM-DD) |
| `destino` | texto | 0.0 % | 18 valores distintos | Central de abasto del SNIIM (estado: nombre del mercado) donde se registró el precio |
| `producto` | texto | 0.0 % | Limón c/semilla # 3, Limón c/semilla # 4, Limón c/semilla # 5, Limón c/semilla sin clasificación | Producto del SNIIM: limón con semilla de Colima por calibre (# 2 a # 5 o sin clasificación) |
| `precio_frec` | decimal | 0.0 % | 9.33 a 80 | Precio frecuente del día en $/kg, mediana entre las presentaciones que reportó el mercado ese día |
| `precio_min` | decimal | 0.0 % | 8 a 80 | Precio mínimo reportado en la semana (MXN/kg) |
| `precio_max` | decimal | 0.0 % | 9.33 a 91.33 | Precio máximo reportado en la semana (MXN/kg) |
| `n_presentaciones` | entero | 0.0 % | 1 a 3 | Número de presentaciones distintas (caja, arpilla, kilo...) reportadas ese día; >1 indica conflicto resuelto con la mediana |
| `tendencia_obs` | texto | 0.0 % | Alza, Baja, Otra, Sin observación | Texto libre de 'observaciones' del SNIIM normalizado a categoría: Alza, Baja, Otra o Sin observación |
| `estado` | texto | 0.0 % | 14 valores distintos | Estado de la república donde está el mercado |
| `n_registros_plata` | entero | 0.0 % | 1 a 3 | Registros de la capa Plata que se consolidaron en esta fila (linaje) |
| `ids_plata` | texto | 0.0 % | 15431 valores distintos | Identificadores de los registros de Plata que originaron la fila, separados por '|' (linaje) |
| `archivos_bronce` | texto | 0.0 % | 217 valores distintos | Linaje: archivos de la capa Bronce (HTML del SNIIM) de los que sale el precio, separados por ';' |
| `fecha_captura` | fecha | 0.0 % | 2026-11-12T00:32:08 a 2026-12-05T07:50:53 | Linaje: fecha y hora en que se descargó del SNIIM el dato más reciente de la semana |
| `calibre` | texto | 0.0 % | #3, #4, #5, S/C | Calibre abreviado: #2, #3, #4, #5 o S/C (sin clasificación) |
| `tendencia_local` | decimal | 0.0 % | 9.33 a 73.33 | Mediana móvil centrada de 15 días hábiles por mercado y calibre: separa la tendencia del ruido |
| `residuo_pct` | decimal | 0.0 % | -0.4 a 1 | Desviación relativa del precio contra su tendencia local: (precio − tendencia) / tendencia |
| `z_robusto` | decimal | 0.0 % | -3.989 a 9.902 | Z modificado de Iglewicz y Hoaglin sobre el residuo: 0.6745·(r − mediana)/MAD |
| `atipico_z` | booleano | 0.0 % | 62 verdaderos | Verdadero si |z robusto| > 3.5 |
| `atipico_iqr` | booleano | 0.0 % | 133 verdaderos | Verdadero si el residuo queda fuera de Q1 − 1.5·IQR o Q3 + 1.5·IQR |
| `atipico_persistente` | booleano | 0.0 % | 59 verdaderos | Marcado por ambos criterios pero dura más de 2 días seguidos: se considera cambio de nivel real y NO se corrige |
| `atipico` | booleano | 0.0 % | 3 verdaderos | Marcado por ambos criterios y aislado (≤ 2 días): ruido que se corrige |
| `precio_frec_original` | decimal | 0.0 % | 9.33 a 80 | Precio frecuente tal como llegó, antes de corregir atípicos (se conserva para auditoría) |
| `precio_frec_limpio` | decimal | 0.0 % | 9.33 a 80 | Precio frecuente usado en el análisis: igual al original, salvo atípicos aislados, que se reemplazan por la tendencia local |

## Archivos de resultados (JSON)

| Archivo | Contenido |
|---|---|
| `data/gold/parametros_normalizacion.json` | Mínimo, máximo, media y desviación de cada variable normalizada |
| `data/gold/hallazgos.json` | Los 3 hallazgos del observatorio (pronóstico, temporada, mercados) con incertidumbre; lo lee el tablero |
| `data/gold/pronostico_e1.json` | E1 de Análisis Estadístico: ADF, orden ARIMA por AIC, errores de los modelos, residuos y pronóstico a 4 semanas |
| `data/gold/multivariado_e3.json` | E3 de Análisis Estadístico: Mardia, PCA (cargas y puntajes), clústeres y MANOVA por región |

## Convenciones

- **Precios** en pesos mexicanos por kilogramo ($/kg), precio frecuente al mayoreo reportado por el SNIIM; no es el
  precio pagado al productor.
- **`semana`** es el lunes de la semana (frecuencia W-MON).
- **`origen_valor`**: `observado` = dato real del SNIIM; `imputado` = hueco interior corto (máximo 2 semanas)
  rellenado por interpolación lineal; `sin_dato` = hueco largo, que se deja vacío y no se inventa.
- **Faltantes** = celdas vacías. Su mecanismo (MCAR/MAR/MNAR) se diagnostica en `docs/E1/reporte_limpieza.md`.
