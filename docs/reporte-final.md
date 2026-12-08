---
title: "LimónLab Colima — Observatorio del Limón de Colima"
subtitle: "Reporte técnico final del proyecto integrador Trusted Data Lab (E0–E4)"
author: "Estrella Elizabeth Cárdenas Cuevas · TecNM campus Colima"
date: "Diciembre de 2026"
---

# Resumen ejecutivo

**Pregunta del observatorio.** ¿A qué precio se vende el limón de Colima en las centrales de abasto del país, cómo
cambia con la temporada y qué precio esperar en las próximas semanas?

**Cliente.** Productores, empacadoras y comercializadoras de limón de Tecomán, Colima. Tienen que decidir cuándo y a
qué mercado vender, y hoy lo hacen preguntando por teléfono.

**Qué hace el observatorio.** Cada día hábil, sin intervención humana (GitHub Actions):

1. Descarga los precios del SNIIM, el clima de Tecomán y el tipo de cambio.
2. Los pasa por una puerta de calidad de 12 reglas.
3. Los limpia, los integra con la geografía de cada mercado (INEGI) y recalcula tres hallazgos estadísticos.
4. Publica un tablero en <https://estrecard.github.io/Proyecto_Limones/>.

Cada cifra se rastrea hasta el archivo original del que salió.

| Indicador (al 1 de diciembre de 2026) | Valor |
|---|---|
| Precios del SNIIM validados | 19,342 (2023-01-02 a 2026-11-30), de 16 centrales de abasto y 4 calibres |
| Registros que pasaron la puerta de calidad | 99.99 % (1 en cuarentena, con su motivo) |
| Valores de Oro rastreables hasta Bronce | 100 % |
| Ejecuciones registradas sin error | 22 de 22 (17 automáticas diarias y 5 manuales) |
| Pruebas automáticas | 49 |
| Tiempo de reconstrucción Bronce → Oro | 40.7 s → 9.3 s tras la optimización (×4.4), con resultados idénticos |
| Dataset publicado | `dataset-v1.0.0`, CC BY 4.0, con ficha técnica |

**Los tres hallazgos** (sección 6):

1. **Ningún método simple le gana al precio de la semana pasada.** El error típico es de ±\$1.38/kg a una semana y ±\$3.60/kg a cuatro semanas: el mes siguiente se comunica como un rango, no como un número. Un ARIMA(3,0,2) (Análisis Estadístico E1) sí reduce el error de 2 a 4 semanas, entre 3 y 30 %, y a 1 semana empata.
2. **De octubre a diciembre el limón #5 se paga 23 % menos** que de enero a septiembre (IC 95 %: −30 % a −7 %). Se cumplió en 3 de 4 años; en 2023 no.
3. **La distancia a Tecomán no explica el precio de un mercado; la competencia sí.** Donde hay más fruterías a 5 km, el limón es más barato (ρ = −0.73, p = 0.007, n = 12): es correlación, no causa.

**Lo que falta, declarado:**
- la entrevista de campo con un productor real (E0): **no se realizó** y se declara en `docs/E0/entrevista.md`;
- la auditoría con ISO/IEC 25010 y 25012.

Los análisis de Análisis Estadístico (pronóstico, diseño factorial y multivariado) se completaron en diciembre:
están en `notebooks/` y en la sección "Análisis estadístico" del tablero.

Ver sección 12.

# 1. Arquitectura

El observatorio sigue la **arquitectura medallón**: cada capa tiene una sola responsabilidad y nunca se modifica la
capa anterior.

| Capa | Carpeta | Contenido | Regla |
|---|---|---|---|
| Bronce | `data/bronze/<fuente>/` | Cada respuesta descargada **sin modificar** (HTML o JSON) y su `.meta.json` con URL, parámetros y hora de captura | Inmutable: solo se agregan archivos |
| Plata | `data/silver/` | Una tabla por fuente, tipada y validada; `id_registro` único | Solo entra lo que pasa la puerta de calidad |
| Cuarentena | `data/quarantine/` | Lo rechazado, con `regla_fallida`, `motivo` y `fecha_rechazo` | Nada se borra en silencio |
| Oro | `data/gold/` | Panel semanal mercado × calibre con clima, dólar y geografía; serie nacional; hallazgos | Cada valor conserva su linaje |
| Publicación | `dataset/`, `docs/index.html` | Dataset congelado (CC BY 4.0) y tablero público | Versionado semántico |

**Flujo diario:**
`src/pipeline.py`: ingesta incremental → Plata (puerta de calidad) → capa geoespacial → Oro → mapa → linaje →
hallazgos → bitácora (`logs/ejecuciones.jsonl`) → tablero.

**Orquestación:**
- `.github/workflows/pipeline.yml` corre de lunes a viernes a las 00:17 UTC (`cron: 17 0 * * 2-6`) y también con el botón *Run workflow*.
- Primero ejecuta las 49 pruebas. Si alguna falla, no actualiza los datos.
- Al final hace commit de datos, bitácoras y tablero.

**Estructura del código:**

| Módulo | Responsabilidad |
|---|---|
| `src/ingest/` | `sniim.py` (scraping), `open_meteo.py`, `banxico.py`, `inegi_geo.py` (APIs) |
| `src/quality/` | `gates.py` (puerta Pandera), `linaje.py`, `benchmark.py` (medición antes/después) |
| `src/transform/` | `silver.py`, `gold.py` (limpieza estadística), `geo.py` (GeoPandas y mapa) |
| `src/observatorio/` | `hallazgos.py`, `tablero.py`, `demo.py` (demo en vivo) |
| `src/publicacion/` | `dataset.py` (paquete Frictionless y licencia) |
| `config/settings.yaml` | Todos los parámetros: URLs, productos, umbrales de calidad, mercados, versión del dataset |
| `tests/` | 49 pruebas (pytest) |

# 2. Fuentes de datos y ética

| Fuente | Método | Variables | Licencia o condición |
|---|---|---|---|
| SNIIM, Secretaría de Economía | Scraping de `ResultadosConsultaFechaFrutasYHortalizas.aspx` (origen Colima, 5 calibres, precio por kg) | Precio mínimo, máximo y frecuente por mercado y día | Información pública; robots.txt revisado |
| Open-Meteo, Historical Weather API | API REST | Lluvia y temperatura diarias en Tecomán | CC BY 4.0; el uso comercial requiere plan de pago |
| Banco de México, SIE (SF43718) | API REST con token | Tipo de cambio FIX | Citar la fuente |
| INEGI: Catálogo Único y DENUE | API REST (DENUE con token), con caché | Coordenadas y población de 17 localidades; 6,429 comercios de frutas y verduras | Términos de Libre Uso del INEGI |

**Ética** (detalle en `docs/etica-datos.md`):
- **robots.txt:** se revisa automáticamente **antes de cada consulta**. Nominatim se descartó en el diseño, y a Overpass (OpenStreetMap) la detuvo el propio pipeline, porque sus robots.txt lo prohíben. No se usaron servidores espejo para darle la vuelta a la prohibición.
- **Datos personales: cero.** Los nombres, razones sociales, teléfonos, correos y domicilios del DENUE se eliminan en memoria antes de escribir Bronce, y una prueba lo verifica.
- **Tokens:** viven en `.env` (excluido por `.gitignore`) y en los secretos de GitHub. El del DENUE va en la URL, así que se oculta en metadatos y mensajes de error.
- **Carga a los servidores:** pausa entre consultas, reintentos con espera creciente, ventana incremental y caché de las consultas geográficas.

# 3. Ingesta (Bronce)

- **SNIIM:** una consulta por producto y mes, con 1,000 registros por página. El modo incremental vuelve a descargar los últimos 35 días, porque el SNIIM corrige datos recientes. Si hay dos capturas del mismo dato, se conserva la más reciente (`reemplazados_por_captura_mas_reciente`).
- **Open-Meteo:** se consulta con 5 días de retraso, porque el archivo histórico se publica tarde.
- **Banxico:** serie diaria; los fines de semana y festivos no tienen dato y se tratan en Oro.
- **INEGI:**
  - El Catálogo Único da la localidad más poblada con el nombre de la ciudad de cada mercado.
  - El DENUE da los comercios de frutas y verduras a 5,000 m, el máximo que permite su API.
  - Se captura una vez y queda en caché; se refresca con `--refrescar`.
- **Archivos:** cada uno se guarda con un nombre único `<fuente>_<etiqueta>_<AAAAmmdd_HHMMSS>` y su `.meta.json`.

# 4. Sistema de calidad

## 4.1 Puerta de calidad (Bronce → Plata)

Se implementa con **Pandera** (`src/quality/gates.py`) y validación *lazy*: se reportan **todas** las reglas que falla
cada registro, no solo la primera.

| Código | Dimensión (ISO/IEC 25012) | Regla | Tipo |
|---|---|---|---|
| CQ-01 | Completitud | Campo obligatorio vacío | Bloqueante |
| CQ-02 | Exactitud sintáctica | Fecha inválida o futura | Bloqueante |
| CQ-03 | Exactitud semántica | Precio fuera de [2, 150] $/kg | Bloqueante |
| CQ-04 | Consistencia | Precio mínimo ≤ frecuente ≤ máximo | Bloqueante |
| CQ-05 | Unicidad | Registro duplicado (se conserva el primero) | Bloqueante |
| CQ-06 | Exactitud semántica | Lluvia < 0 o temperatura fuera de rango | Bloqueante |
| CQ-07 | Consistencia | Temperatura mínima ≤ media ≤ máxima | Bloqueante |
| CQ-08 | Exactitud semántica | Tipo de cambio fuera de rango | Bloqueante |
| CQ-09 | Credibilidad | Variación diaria del precio > 50 % | Advertencia |
| CQ-10 | Actualidad | Dato más reciente con más días de los permitidos | Advertencia |
| CQ-11 | Conformidad | Producto, origen o destino fuera del catálogo | Bloqueante |
| CQ-12 | Trazabilidad | Falta fuente, fecha de captura o archivo de origen | Bloqueante |

**Resultado (1 de diciembre de 2026):**

| Fuente | Registros | Aceptados | Rechazados | Motivo |
|---|---|---|---|---|
| SNIIM | 19,343 | 19,342 | 1 | CQ-04, un error real del SNIIM (Cd. Obregón, 05/03/2025) |
| Open-Meteo | 1,426 | 1,426 | 0 | — |
| Banxico | 982 | 982 | 0 | — |

Además, 57 registros tienen la advertencia CQ-09. No se rechazan: son cambios de precio grandes, pero posibles.

## 4.2 Linaje

Cada fila de Oro conserva los archivos de Bronce y la hora de captura de cada fuente:
- **Precio:** `archivos_bronce` y `fecha_captura`.
- **Clima:** `archivo_bronce_clima`.
- **Tipo de cambio:** `archivo_bronce_banxico`.
- **Geografía:** `archivo_bronce_geo` y `archivo_bronce_comercios`.

La cadena es: **Oro semanal → Oro diario (`ids_plata`) → Plata (`id_registro`) → Bronce (`.meta.json` con URL)**.
`src/quality/linaje.py` comprueba en cada ejecución que esos archivos existen (hoy, **100 %**). Para rastrear
cualquier cifra:
`python -m src.quality.linaje --destino "Jalisco: Mercado de Abasto de Guadalajara" --calibre "#5" --semana 2026-10-05`.

## 4.3 Pruebas, integración continua y proceso

- **49 pruebas automáticas** (pytest), que cubren:
  - la lectura del SNIIM con una página real;
  - cada regla de la puerta;
  - la limpieza de Oro;
  - la anonimización y el respeto a robots.txt;
  - el linaje;
  - la equivalencia de las optimizaciones;
  - la publicación;
  - los hallazgos y el tablero.

  Corren en GitHub Actions antes de cada ejecución.
- **Registro de proceso (PSP)**, en `calidad/tiempo-liza.csv` y `calidad/defectos-liza.csv`:
  - 717 minutos registrados en 34 sesiones: codificación 225, documentación 194, pruebas 75, entorno 74, planeación 56, análisis 50, diseño 43.
  - 26 defectos. Los más comunes fueron de función (6) y de entorno (5). Las pruebas detectaron 11 de los 26.

## 4.4 Tolerancia a fallas

- Un archivo de Bronce dañado ya no detiene la ejecución: se aísla en `data/quarantine/bronce_ilegible.csv` (O4, E3).
- La capa geoespacial y el mapa se omiten con aviso si Windows bloquea una librería compilada; en GitHub Actions corren completos.
- La demo en vivo sigue con la última captura si no hay internet.

# 5. Limpieza estadística (Plata → Oro)

Detalle y cifras en `docs/E1/reporte_limpieza.md`.

1. **Conflictos:**
   - Varias presentaciones del mismo día y mercado se consolidan con la **mediana** del precio frecuente.
   - Las observaciones en texto libre ("A LA ALZA", "ALAZA") se normalizan con una expresión regular probada.
2. **Faltantes:**
   - Se armó el panel completo de días hábiles y se probó el mecanismo de los huecos: χ² contra el día de la semana y Mann-Whitney contra el precio previo.
   - **No son al azar** (indicio de MAR/MNAR), por eso solo se interpolan huecos interiores de **2 semanas o menos** (11 semanas).
   - Las 141 semanas restantes quedan como `sin_dato`.
   - El tipo de cambio usa el último valor vigente (LOCF) en fines de semana.
3. **Atípicos:**
   - El precio es "pegajoso": el 76.7 % de los residuos diarios valen 0, así que MAD e IQR por serie daban 0.
   - Se usa el **residuo relativo** respecto a una mediana móvil de 15 días, con escala común entre series.
   - Un día es atípico si lo marcan el **z robusto (> 3.5) y el IQR**. Solo se corrige si la desviación dura 2 días o menos: 5 de 15,301 días.
   - Los 62 cambios de nivel persistentes se respetan.
4. **Reducción y jerarquías:**
   - Se agrega por semana (factor 4.4).
   - Jerarquías: semana → mes → trimestre → año → temporada; mercado → estado → región; calibre → tamaño.
   - Se agregan terciles de precio y lluvia, y normalización Min-Max y z (parámetros en `parametros_normalizacion.json`).
5. **Integración:** precio + clima de Tecomán + tipo de cambio + geografía del mercado, por semana.

# 6. Hallazgos y análisis estadísticos

Los calcula `src/observatorio/hallazgos.py` en cada ejecución, con semilla fija (reproducibles), sobre el precio
nacional semanal del calibre #5 (mediana entre mercados, 205 semanas).

## 6.1 Hallazgo 1 · Entre los métodos simples, ninguno le gana al precio de la semana pasada

**Método.** Validación con origen móvil (*backtest*) en las últimas 100 semanas: para cada semana se pronostica de
1 a 4 semanas usando **solo** lo que se sabía en ese momento.

| Método | MAE 1 sem. | MAE 4 sem. | MAPE 1 sem. | MAPE 4 sem. |
|---|---|---|---|---|
| **Semana pasada (ingenuo)** | **\$1.38** | **\$3.60** | **5.8 %** | **15.0 %** |
| Semana pasada + cambio del año anterior | \$1.77 | \$3.79 | 7.5 % | 16.1 % |
| Suavizamiento exponencial (α = 0.5) | \$1.86 | \$3.99 | 7.8 % | 16.6 % |
| Promedio de 4 semanas | \$2.34 | \$4.30 | 9.8 % | 18.0 % |
| Mismo periodo del año anterior | \$4.37 | \$4.14 | 17.6 % | 16.0 % |

**Actualización de diciembre (Análisis Estadístico E1).** Se agregó un ARIMA(3,0,2), elegido por AIC, al mismo tipo
de backtest. En 100 semanas su MAE fue de \$1.38 a 1 semana (empate con "semana pasada") y de \$3.00 a 4 semanas
(18 % menos error). Ver `notebooks/E1_pronostico.ipynb`.

**Incertidumbre.** El intervalo del 80 % sale de los percentiles 10 y 90 de los **errores reales** del backtest, sin
suponer normalidad. A 4 semanas mide unos \$12/kg.

**Supuestos y límites.** El futuro se parece al pasado reciente: un choque nuevo, como una helada, una plaga o un
arancel, queda fuera del rango.

**Recomendación.** Usar el observatorio para decidir la próxima semana y tratar el mes siguiente como un rango.

## 6.2 Hallazgo 2 · De octubre a diciembre el limón se paga 23 % menos

**Método.** Razón de medianas oct–dic contra ene–sep, con intervalo de confianza por **bootstrap por bloques de 8
semanas** (4,000 remuestras). Los bloques respetan que las semanas seguidas se parecen (autocorrelación); un bootstrap
simple daría un intervalo falsamente estrecho. Se usó Kruskal-Wallis como apoyo (p = 2×10⁻¹⁰), pero supone
independencia, así que no es la prueba principal.

| Año | Mediana oct–dic | Mediana ene–sep | Diferencia |
|---|---|---|---|
| 2023 | \$26.67 | \$27.00 | −1 % |
| 2024 | \$18.25 | \$24.73 | −26 % |
| 2025 | \$19.36 | \$22.80 | −15 % |
| 2026 (hasta el 30/11) | \$18.62 | \$27.50 | −32 % |

**Resultado.** −23 % (IC 95 %: −30 % a −7 %). Se cumplió en 3 de 4 años; en 2023 no hubo diferencia.

**Recomendación.** Negociar contratos antes de octubre y, si se puede, escalonar cortes.

## 6.3 Hallazgo 3 · La competencia se relaciona con el precio; la distancia no

**Método.** Mediana del precio #5 por mercado (12 mercados con suficientes semanas). Correlación de **Spearman**, que
no supone normalidad ni linealidad, contra la distancia a Tecomán y contra los comercios de frutas y verduras a 5 km
(DENUE).

| Variable | ρ de Spearman | p |
|---|---|---|
| Distancia a Tecomán (km) | 0.39 | 0.21 |
| Fruterías y mayoristas a 5 km | **−0.73** | **0.007** |

**Límites.**
- Con n = 12, es una correlación, no una causa.
- Los dos mercados de Guadalajara tienen el mismo conteo y \$7 de diferencia.
- El DENUE no incluye el comercio informal.

## 6.4 Lo que buscamos y no encontramos

Reportarlo es parte de la honestidad del observatorio:
- **La lluvia** acumulada de 30 días en Tecomán no se relaciona con el precio ni con su cambio a 4 semanas (Spearman ρ = −0.02 y 0.04; p > 0.6).
- **El tipo de cambio** muestra una correlación negativa (ρ = −0.32), pero es muy probablemente espuria: dos series con tendencia. No se reporta como hallazgo.

# 7. Capa geoespacial (E2)

`src/transform/geo.py`:
1. Reproyecta de EPSG:4326 a **EPSG:6372** (México, en metros).
2. Calcula la distancia de cada mercado a Tecomán (de 39.8 a 1,441.8 km).
3. Traza un buffer de 5 km y hace una **unión espacial** (`gpd.sjoin`) con 6,429 comercios.
4. Escribe `mercados_geo.csv` y `.geojson` y genera un mapa Folium, que va incrustado en el tablero.

Tiene una puerta Pandera propia (GEO-01 a GEO-03) con cuarentena.

# 8. Optimización medida (E3)

`python -m src.quality.benchmark` compara la etiqueta `e2` contra el código actual con la **misma capa Bronce**, en
carpetas temporales. Resultados medidos en la laptop de la autora (Windows):

| Medida | Antes (e2) | Después | Cambio |
|---|---|---|---|
| Tiempo Plata (mediana) | 27.21 s | 5.00 s | −81.6 % |
| Tiempo Oro | 13.17 s | 4.06 s | −69.2 % |
| Tiempo total | 40.67 s | 9.33 s | ×4.4 más rápido |
| Memoria pico Oro | 16.8 MB | 14.6 MB | −13.1 % |
| Memoria pico Plata | 49.7 MB | 55.6 MB | +11.9 % (costo de la caché, aceptado) |
| Ejecución con 3 archivos dañados | error, Oro sin actualizar | ok, 3 archivos aislados | 1 → 0 errores |
| Salidas de Plata y Oro | — | 7 de 7 idénticas (SHA-256) | sin cambio en resultados |

**Cambios:**
- **O1:** caché de los HTML ya interpretados.
- **O2:** agregaciones vectorizadas.
- **O3:** `usecols` y liberación de memoria.
- **O4:** tolerancia a Bronce dañado.
- **O5:** avisos sin repetir.

# 9. Dataset publicado

- **Carpeta:** `dataset/`, y el Release `dataset-v1.0.0` en GitHub.
- **Licencia:** CC BY 4.0, con atribución de las cuatro fuentes.
- **Archivos:**
  - `limon_semanal.csv`: 3,448 filas, 42 columnas.
  - `limon_semanal_nacional.csv`: 708 filas.
  - `mercados_geo.csv`: 18 filas.
- **Esquema estándar Frictionless** (`datapackage.json`): tipo y descripción de cada columna, llave primaria y huella SHA-256.
- **Ficha técnica:** `docs/E3/datasheet.md`, con el formato *Datasheets for Datasets*, que incluye usos no recomendados.

# 10. Guía para reproducir y operar el observatorio

## 10.1 Instalación (Windows, macOS o Linux, Python 3.11)

```bash
git clone https://github.com/estrecard/Proyecto_Limones.git
cd Proyecto_Limones
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (en macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
copy .env.example .env              # en macOS/Linux: cp .env.example .env
```

Edita `.env` y pega dos tokens gratuitos:
- `BANXICO_TOKEN`: <https://www.banxico.org.mx/SieAPIRest/service/v1/token>
- `DENUE_TOKEN`: <https://www.inegi.org.mx/servicios/api_denue.html>

## 10.2 Comandos

| Para… | Comando |
|---|---|
| Verificar que todo funciona | `python -m pytest` (49 pruebas) |
| Descargar todo el histórico desde 2023 (primera vez, unos 20 min) | `python -m src.pipeline --historico` |
| Ejecución diaria incremental | `python -m src.pipeline` |
| Reconstruir Plata, Oro y tablero sin descargar | `python -m src.pipeline --solo-plata` |
| Solo algunas fuentes | `python -m src.pipeline --fuentes sniim banxico` |
| Refrescar ubicaciones y comercios del INEGI (máximo una vez al mes) | `python -m src.ingest.inegi_geo --refrescar` |
| Rastrear una cifra hasta su origen | `python -m src.quality.linaje --destino "…" --calibre "#5" --semana AAAA-MM-DD` |
| Medir el rendimiento contra una versión anterior | `python -m src.quality.benchmark --antes e2` |
| Publicar una nueva versión del dataset | Cambiar `publicacion.version` y `corte` en `config/settings.yaml` y ejecutar `python -m src.publicacion.dataset` |
| Demo en vivo | `python -m src.observatorio.demo` |

## 10.3 Operación automática en GitHub

1. Haz un fork o una copia del repositorio.
2. En *Settings → Secrets and variables → Actions*, crea `BANXICO_TOKEN` y `DENUE_TOKEN`.
3. En *Settings → Pages*, publica desde la rama `main`, carpeta `/docs`.
4. El workflow corre solo de lunes a viernes. Para correrlo a mano: *Actions → Pipeline LimónLab Colima → Run workflow*.

## 10.4 Qué vigilar y cómo responder

| Señal | Dónde se ve | Qué hacer |
|---|---|---|
| Ejecución en rojo | *Actions* y la sección 3 del tablero | Abrir el paso que falló. Si fueron las pruebas, no se actualizaron datos: corregir y volver a ejecutar |
| Muchos registros en cuarentena | Sección 2 del tablero, `data/quarantine/*_cuarentena.csv` | Leer `regla_fallida` y `motivo`. Si el SNIIM cambió su formato, ajustar `leer_tabla` y subir `VERSION_LECTOR_SNIIM` |
| Frescura mayor a 5 días (CQ-10) | `logs/calidad_*.json` | Revisar si el SNIIM está caído o si cambió la URL |
| `bronce_ilegible.csv` con filas | Bitácora | Volver a descargar ese periodo |
| Windows bloquea una librería ("Control inteligente de aplicaciones") | Terminal | Usar `python -m pip`. La capa geo se omite con aviso y corre completa en Actions |

# 11. Modelo de negocio y sostenibilidad

| Cliente | Qué recibe | Precio mensual (hipótesis) |
|---|---|---|
| Productor | Reporte semanal por WhatsApp: precio por mercado y rango de la próxima semana | \$199 |
| Empacadora o comercializadora | Tablero, alertas por mercado y datos por API | \$1,490 |
| Asociación de productores o gobierno | Observatorio operado por convenio para sus socios | \$6,000 |

| Costo de operación mensual | MXN |
|---|---|
| GitHub Actions y Pages (repositorio público); APIs del SNIIM, Banxico e INEGI | \$0 |
| Open-Meteo con licencia comercial que incluya histórico (presupuesto ≈ US\$100, a confirmar) | ≈ \$2,000 |
| Operación y reporte: 4 h/semana × \$150/h | \$2,600 |
| **Total** | **≈ \$4,600** |

**Punto de equilibrio.** El costo se cubre con 4 empacadoras (\$5,960), con 24 productores o con un convenio.

**Riesgos:**
- Que el SNIIM cambie su página; lo mitigan las pruebas con página real y la cuarentena.
- Que la licencia gratuita de Open-Meteo no permita uso comercial; alternativa: CONAGUA/SMN o un servidor propio de Open-Meteo, que es de código abierto.

**Siguiente paso.** Validar los precios con 10 productores y 3 empacadoras de Tecomán. Sigue pendiente; la
entrevista de E0 no se realizó.

# 12. Estado de los entregables y pendientes

| Etapa | Ingeniería de Datos | Análisis Estadístico | Calidad en los SI |
|---|---|---|---|
| E0 | Entregada (98/100); entrevista de campo no realizada (declarada) | — | Plan de calidad entregado |
| E1 | Entregada: puerta Pandera, limpieza, Oro | Entregado en diciembre: descomposición, ADF, ACF/PACF, 4 modelos y ARIMA(3,0,2) ganador (`notebooks/E1_pronostico.ipynb`) | MTBF/MTTR y SQA IEEE 730: pendientes |
| E2 | Entregada: INEGI + GeoPandas, ética y linaje | Entregado en diciembre: 2³ con bloques, dos factores, 2⁴ contra 2⁴⁻¹ y confirmación (`notebooks/E2_experimento.ipynb`) | ISO/IEC 25010 y 25012, auditoría cruzada: pendientes |
| E3 | Entregada: optimización medida, dataset CC BY 4.0 y *datasheet* | Entregado en diciembre: Mardia, PCA, clústeres y MANOVA (`notebooks/E3_multivariado.ipynb`) | Pendiente |
| E4 | Tablero, demo en vivo, hallazgos, este reporte | Hallazgos con incertidumbre (sección 6) | — |

# 13. Lecciones aprendidas

1. **Medir antes de optimizar.** El perfilado mostró que el 73 % del tiempo se iba en releer archivos que nunca cambian; una caché resolvió más que cualquier ajuste fino.
2. **Los datos reales no se parecen a los de clase.** Un precio "pegajoso" rompe la MAD y el IQR por serie. Los métodos se adaptan a los datos, no al revés.
3. **La ética tiene que ser código.** Revisar robots.txt "de memoria" falló una vez (Overpass). Que el pipeline lo revise solo lo convirtió en una garantía.
4. **No inventar datos.** Dejar 141 semanas vacías es más honesto, y mejor para el pronóstico, que interpolarlas.
5. **Un resultado negativo también es un hallazgo.** Que el modelo más simple gane, o que la lluvia no explique el precio, es información útil para el cliente.
6. **Las herramientas del entorno importan.** El Control inteligente de aplicaciones de Windows bloqueó pandas 3, pyarrow y pip. GitHub Actions dio un entorno limpio y reproducible.

# 14. Relatoría final del proyecto (E0 a E4)

**E0 · Fundación (noviembre 10–12).**
- Se eligió el limón de Colima porque Tecomán es uno de los principales productores del país y el precio cambia mucho con la temporada.
- Se definió la pregunta, se verificaron los robots.txt y se construyó la captura a Bronce del SNIIM, Open-Meteo y Banxico, con GitHub Actions.
- Se escribió el plan de calidad con las 12 reglas.
- La entrevista con un productor no se realizó, y no se inventó.

**E1 · Limpieza (noviembre 12–13).**
- Las 12 reglas se volvieron una puerta Pandera con cuarentena.
- Los primeros métodos de atípicos dieron resultados absurdos (0 y 3,552 casos) hasta entender que el precio es pegajoso.
- La prueba de faltantes mostró que no son al azar, y se decidió no imputar huecos largos.

**E2 · Fuente geoespacial, ética y linaje (noviembre 21–22).**
- El pipeline se detuvo solo ante el robots.txt de Overpass y se cambió a INEGI.
- Se agregaron la distancia a Tecomán y los comercios cercanos con GeoPandas.
- Se logró el 100 % de linaje.

**E3 · Optimización y publicación (noviembre 24–26).**
- El perfilado guió dos optimizaciones que hicieron el pipeline 4.4 veces más rápido sin cambiar un byte del resultado. La memoria de Plata subió y se declaró como intercambio.
- Se publicó el dataset con licencia abierta y ficha técnica.

**E4 · Demo Day (diciembre 1–2).**
- Tablero público organizado en las tres preguntas del cliente.
- Tres hallazgos con su incertidumbre.
- Demo en vivo con registros trampa y plan B automático.
- Este reporte.

## Reflexión por materia

> *Borrador basado en las relatorías de etapa; la autora lo revisa y lo ajusta con sus propias palabras.*

**Ingeniería de Datos.** Aprendí que un pipeline confiable no es el que nunca falla, sino el que falla de forma
visible: cuarentena con motivo, bitácora de cada ejecución, linaje y pruebas antes de tocar los datos. Lo que más me
marcó fue ver al pipeline detenerse solo por un robots.txt que yo había dado por bueno.

**Análisis Estadístico.** Entendí que la estadística sirve tanto para decir qué tan seguros estamos como para
encontrar efectos. Usé bootstrap por bloques porque las semanas no son independientes, y Spearman porque solo tenía
12 mercados. Además, aprendí a reportar que el modelo más simple ganó.

**Calidad en los Sistemas de Información.** Las dimensiones de calidad de datos dejaron de ser una lista teórica
cuando cada una se volvió una regla con código, una prueba y un número en el tablero. El registro de tiempos y
defectos me mostró dónde se me va el tiempo: en el entorno y en la documentación, no solo en programar.

# 15. Uso de IA generativa

Se usó **Claude (Anthropic)** como asistente en todo el proyecto para:
- proponer la arquitectura;
- escribir y depurar código y pruebas;
- calcular y redactar los hallazgos;
- diseñar el tablero y la presentación;
- redactar borradores de las relatorías y de este reporte, incluida la reflexión por materia.

La autora ejecutó todo el código en su equipo y en GitHub Actions, verificó los resultados con las 49 pruebas
automáticas y es responsable del contenido. La entrevista de campo no se realizó y no se generó con IA.

# Referencias

- Gebru, T. et al. (2021). Datasheets for Datasets. *Communications of the ACM*, 64(12), 86–92.
- ISO/IEC 25012:2008. Software engineering — Data quality model.
- Kunsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics*, 17(3).
- Hyndman, R. J. y Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3.ª ed.), OTexts.
- Secretaría de Economía, SNIIM · Open-Meteo.com · Banco de México, SIE · INEGI, Catálogo Único y DENUE.
