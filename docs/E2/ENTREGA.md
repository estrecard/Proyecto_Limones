# Entrega E2 · LimónLab Colima — Observatorio del Limón de Colima

**Equipo:** Estrella Elizabeth Cárdenas Cuevas (Liza la foránea), modalidad individual autorizada · **Etiqueta:** `e2` ·
**Tablero:** mapa interactivo en [`dashboard/mapa_mercados.html`](../../dashboard/mapa_mercados.html) (tablero público en construcción) ·
**Repositorio:** https://github.com/estrecard/Proyecto_Limones · **Fecha:** 22/11/2026

## Resumen en tres líneas

1. Se integró una **fuente geoespacial** (servicios web del INEGI —Catálogo Único de Claves Geoestadísticas y API del DENUE— + GeoPandas): ubicación de 18 mercados, distancia a Tecomán y comercios de frutas y verduras a 5 km por **unión espacial**, con un **mapa interactivo**.
2. Se escribió la **declaración de ética y legalidad** por fuente; se **descartó Nominatim** porque su robots.txt lo prohíbe, y los datos de contacto de comercios se eliminan antes de guardar.
3. Cada registro de la capa Oro es **rastreable hasta su archivo de Bronce y su fecha de captura**: 100.0 % de trazabilidad medida automáticamente en cada ejecución.

## Ingeniería de Datos

| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Fuente especializada** (45): integrada al pipeline y visible en el tablero, sin datos personales | Extractor: [`src/ingest/inegi_geo.py`](../../src/ingest/inegi_geo.py) · GeoPandas: [`src/transform/geo.py`](../../src/transform/geo.py) · Oro: [`data/gold/mercados_geo.csv`](../../data/gold/mercados_geo.csv), [`mercados_geo.geojson`](../../data/gold/mercados_geo.geojson) · Mapa: [`dashboard/mapa_mercados.html`](../../dashboard/mapa_mercados.html) · Integración en Oro: columnas `distancia_tecoman_km`, `comercios_5km`, `poblacion`, `lat`, `lon` de [`limon_semanal.csv`](../../data/gold/limon_semanal.csv) · Orquestación: [`src/pipeline.py`](../../src/pipeline.py) | Geoespacial con INEGI. Reproyección EPSG:4326 → **EPSG:6372** (metros), distancia a Tecomán, **buffer de 5 km** y **`gpd.sjoin`** (unión espacial) con fruterías y mayoristas del DENUE. Puerta Pandera propia (GEO-01 a GEO-03) con cuarentena `data/quarantine/geo_*_cuarentena.csv`. **Cero datos personales**: `anonimizar()` borra nombres, razón social, domicilio, teléfonos y correos antes de Bronce, y el token del DENUE nunca se guarda (probado en `tests/test_e2.py`). Caché: la ejecución diaria no le pega al INEGI |
| **Declaración de ética y legalidad** (30): base legal, licencia, riesgos y sesgos por fuente | [`docs/etica-datos.md`](../etica-datos.md) | Cuatro fuentes con términos de uso, robots.txt, licencia (libre uso INEGI, CC BY 4.0), privacidad, sesgos y mitigación. Documenta dos fuentes **descartadas por su robots.txt**: Nominatim (en el diseño) y Overpass (el pipeline la detuvo solo) |
| **Linaje de datos** (15): cada registro rastreable hasta su origen | Validador y rastreador: [`src/quality/linaje.py`](../../src/quality/linaje.py) · Resultado: [`logs/linaje_resumen.json`](../../logs/linaje_resumen.json) · Columnas de linaje en Oro: `archivos_bronce`, `fecha_captura`, `origen_valor`, `archivo_bronce_clima`, `archivo_bronce_banxico`, `archivo_bronce_geo` · `id_registro` en Plata | Cadena **Oro semanal → Oro diario (`ids_plata`) → Plata (`id_registro`, `archivo_origen`, `fecha_captura`) → Bronce (`.meta.json` con URL y fecha)**. Se valida en cada ejecución que los archivos existan. Ejemplo: `python -m src.quality.linaje --destino "Jalisco: Mercado de Abasto de Guadalajara" --calibre "#5" --semana 2026-10-05` |

## Análisis Estadístico

*Entregado el 07/12/2026, con la fecha ampliada por el Mtro. Joel. El 16/12/2026 se agregaron la interfaz interactiva y el catálogo de pruebas de hipótesis, según la retroalimentación del maestro.*

| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Interfaz interactiva** | [Laboratorio estadístico, pestaña E2](https://estrecard.github.io/Proyecto_Limones/laboratorio.html#e2) | Simulador: eliges parser, caché y formato y muestra el tiempo medido y el predicho por el ANOVA; matriz del diseño por bloque; gráficas de efectos e interacciones; ANOVA en log y en segundos; matriz 2⁴ con la fracción resaltada y tabla de alias |
| **Pruebas de hipótesis** | [Catálogo](../pruebas_estadisticas.md) · [pestaña de pruebas](https://estrecard.github.io/Proyecto_Limones/laboratorio.html#pr) | Shapiro y Levene (supuestos, en segundos y en log), F de cada efecto del 2³ y del ANOVA de dos vías, y t de la corrida de confirmación |
| Diseño y principios (25) | [`notebooks/E2_experimento.ipynb`](../../notebooks/E2_experimento.ipynb), §0 y §1 · código: [`src/estadistica/experimento.py`](../../src/estadistica/experimento.py) · datos crudos: [`data/estadistica/`](../../data/estadistica/) | Ruta de ingeniería sobre el propio pipeline. El plan de la E0 era observacional (no se puede asignar la temporada ni la lluvia), y el notebook explica el cambio. 2³ (parser × caché × formato) con **3 réplicas como bloques** y **orden aleatorio con semilla fija** (2026). La respuesta es el tiempo, con control de tasa de error y de registros. Se declara el entorno (SO, Python, pandas, bs4, lxml). Cero peticiones al SNIIM: solo copias locales de Bronce |
| Dos factores con interacción (20) | Mismo notebook, §2 | Parser × volumen (60/120/240 boletines), 3 réplicas, completamente aleatorizado. ANOVA de dos vías: parser F = 50.2, volumen F = 285.3, **interacción F = 7.9, p = 0.007**. La ventaja de lxml crece con el volumen. Supuestos: Shapiro p = 0.45, Levene p = 0.42 |
| Completo vs. fraccionado (20) | Mismo notebook, §3 | 2⁴ completo (16 corridas) contra 2⁴⁻¹ con **D = ABC** (I = ABCD, resolución IV, 8 corridas: 50 % menos). Tabla de alias. Los efectos principales coinciden (B: −4.13 contra −4.07; D: 0.69 contra 0.69). La fracción **confunde AD con BC** (0.08 contra −0.31), y se explica con la interacción BC real del 2³ |
| Análisis y confirmación (25) | Mismo notebook, §1.1, §1 y §4 | **Se revisaron los supuestos antes de leer p-valores.** En segundos, los residuos no son normales (Shapiro p = 0.002), así que se usa ANOVA en **log(tiempo)** (Shapiro p = 0.80, Levene p = 0.86). En log son significativos A, B, C, AB y BC; los bloques no. Gráficas de efectos principales e interacciones. Mejor configuración: lxml + caché + JSON, predicha 0.027 s. **Confirmación:** mediana de 0.023 s en 6 corridas, 0 errores, 137 veces más rápida que la peor |

## Calidad en los Sistemas de Información

| Criterio de la rúbrica | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| Evaluación ISO/IEC 25010 (30) | Pendiente | |
| Evaluación ISO/IEC 25012 (25) | Pendiente | |
| Antecedentes normativos (10) | Pendiente | |
| Auditoría cruzada (25) | Pendiente | |

## Relatoría de etapa

[`docs/relatoria-E2.md`](../relatoria-E2.md)

## Pruebas automáticas

39 pruebas (`python -m pytest`), entre ellas las nuevas de [`tests/test_e2.py`](../../tests/test_e2.py): anonimización del DENUE, token oculto, elección de localidad, respeto a robots.txt, caché, distancia y unión espacial con GeoPandas, y detección de registros sin linaje. Evidencia: [`docs/E2/evidencia_pruebas.txt`](evidencia_pruebas.txt).

## Issues de la entrega anterior

Sin issues abiertos al 22/11/2026.
