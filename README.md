# LimónLab Colima — Observatorio del Limón

**Proyecto Integrador Colegiado "Trusted Data Lab" — Unidades 3 y 4**
Tecnológico Nacional de México, campus Colima

| Asignatura | Docente |
|---|---|
| Ingeniería de Datos | Armando Roman Gallardo Heredia |
| Análisis Estadístico para Ciencia de Datos | Mtro. Joel |
| Calidad en los Sistemas de Información | Mtra. Isis |

**Integrante:** Estrella Elizabeth Cárdenas Cuevas (trabajo individual)

> ### Análisis Estadístico (Mtro. Joel): dónde está todo
> | Qué | Enlace |
> |---|---|
> | **Interfaz interactiva** (pronóstico, diseño de experimentos, multivariado y pruebas de hipótesis) | **[Laboratorio estadístico](https://estrecard.github.io/Proyecto_Limones/laboratorio.html)** |
> | Tablero público del observatorio | [estrecard.github.io/Proyecto_Limones](https://estrecard.github.io/Proyecto_Limones/) |
> | **Catálogo de las 29 pruebas de hipótesis** (H₀, estadístico, p, decisión) | [`docs/pruebas_estadisticas.md`](docs/pruebas_estadisticas.md) |
> | E1 · Pronóstico (series de tiempo) | [`notebooks/E1_pronostico.ipynb`](notebooks/E1_pronostico.ipynb) |
> | E2 · Diseño de experimentos (2³ con bloques, dos factores, 2⁴ vs 2⁴⁻¹) | [`notebooks/E2_experimento.ipynb`](notebooks/E2_experimento.ipynb) |
> | E3 · Multivariado (Mardia, PCA, MANOVA) | [`notebooks/E3_multivariado.ipynb`](notebooks/E3_multivariado.ipynb) |
> | Código de los análisis y sus pruebas automáticas | [`src/estadistica/`](src/estadistica/) · [`tests/test_estadistica.py`](tests/test_estadistica.py) · [`tests/test_laboratorio.py`](tests/test_laboratorio.py) |
>
> Las etiquetas `e1`, `e2` y `e3` se crearon antes de esta parte; la entrega de Análisis Estadístico está en la etiqueta
> [`estadistica`](https://github.com/estrecard/Proyecto_Limones/tree/estadistica) y en la rama principal.

## ¿Qué es LimónLab Colima?

Un laboratorio de inteligencia de datos que construye un **observatorio en línea del precio del limón mexicano (origen Colima)** en las principales centrales de abasto del país. El precio se integra con el **clima de la zona productora (Tecomán)** y el **tipo de cambio USD/MXN**.

### Pregunta de investigación

> ¿En qué medida la lluvia, la temperatura de la zona productora y el tipo de cambio explican las variaciones del precio de mayoreo del limón mexicano de Colima?

## Arquitectura (Medallón)

```mermaid
flowchart LR
    A[SNIIM<br/>web scraping] --> B
    C[Open-Meteo<br/>API] --> B
    D[Banxico SIE<br/>API] --> B
    B[(Bronce<br/>datos crudos)] --> Q{Puertas de<br/>calidad}
    Q -- pasa --> S[(Plata<br/>limpios y validados)]
    Q -- falla --> X[(Cuarentena)]
    S --> G[(Oro<br/>integrados y enriquecidos)]
    G --> M[Modelos estadísticos]
    G --> T[Tablero / Observatorio]
```

| Capa | Contenido | Carpeta |
|---|---|---|
| Bronce | Respuesta original de cada fuente, sin modificar, con fecha de captura | `data/bronze/` |
| Plata | Datos tipificados, normalizados, deduplicados y validados | `data/silver/` |
| Cuarentena | Registros rechazados por las puertas de calidad, con el motivo | `data/quarantine/` |
| Oro | Tabla analítica diaria: precio + clima + tipo de cambio + variables derivadas | `data/gold/` |

## Fuentes de datos

| Fuente | Método | Variables |
|---|---|---|
| SNIIM – Secretaría de Economía | Web scraping | Precio mín/máx/frecuente del limón por central, origen y presentación |
| Open-Meteo (Historical Weather API) | API REST, sin clave | Precipitación y temperatura diarias en Tecomán, Colima |
| Banxico SIE (serie SF43718) | API REST, token gratuito | Tipo de cambio FIX USD/MXN |
| INEGI: Catálogo Único + API del DENUE — *fuente geoespacial E2* | API REST, con caché (DENUE con token) | Ubicación de mercados, distancia a Tecomán y comercios de frutas y verduras a 5 km (GeoPandas) |

Detalle en [`docs/catalogo_fuentes.md`](docs/catalogo_fuentes.md).

**Atribución:** datos meteorológicos de [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0); precios del SNIIM, Secretaría de Economía; tipo de cambio de Banco de México (SIE); datos geográficos: Fuente INEGI, Catálogo Único de Claves Geoestadísticas y DENUE; mapa base © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Declaración completa: [`docs/etica-datos.md`](docs/etica-datos.md).

## Observatorio en línea

**Tablero:** https://estrecard.github.io/Proyecto_Limones/ (se actualiza solo cada día hábil). Responde las tres preguntas:
de dónde salen los datos, cómo sabemos que es cierto y por qué confiar. Muestra los tres hallazgos con su incertidumbre.
Reporte para el cliente: [`docs/reporte-inteligencia.pdf`](docs/reporte-inteligencia.pdf) · reporte técnico: [`docs/reporte-final.pdf`](docs/reporte-final.pdf).

## Dataset publicado

El dataset curado está en [`dataset/`](dataset/) bajo licencia **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es)**
(versión congelada 1.0.0, semanas de 2023-01-02 a 2026-11-22). Incluye el esquema estándar
[`datapackage.json`](dataset/datapackage.json) y su ficha técnica [`docs/E3/datasheet.md`](docs/E3/datasheet.md).
Descarga en un solo archivo: GitHub Release `dataset-v1.0.0`.

## Análisis Estadístico (Mtro. Joel)

Notebooks ejecutados, con sus resultados y gráficas visibles en GitHub:

| Entrega | Notebook | Qué responde |
|---|---|---|
| E1 · Series de tiempo | [`notebooks/E1_pronostico.ipynb`](notebooks/E1_pronostico.ipynb) | Descomposición, Dickey-Fuller, ACF/PACF/CCF; suavizamiento simple, Holt, Holt-Winters y ARIMA; selección con 26 semanas no vistas; residuos; pronóstico con intervalo |
| E2 · Diseño de experimentos | [`notebooks/E2_experimento.ipynb`](notebooks/E2_experimento.ipynb) | 2³ con bloques y aleatorización; dos factores con interacción; 2⁴ contra 2⁴⁻¹ (alias); supuestos y transformación log; corrida de confirmación |
| E3 · Multivariado | [`notebooks/E3_multivariado.ipynb`](notebooks/E3_multivariado.ipynb) | Covarianza y correlación; Mardia y Q-Q de Mahalanobis; PCA con nombres de negocio; clústeres Ward y k-means; MANOVA (Wilks y Pillai) contra ANOVAs separados |

Las pruebas estadísticas están programadas en [`src/estadistica/`](src/estadistica/) con numpy y scipy, y se
verifican con datos sintéticos en [`tests/test_estadistica.py`](tests/test_estadistica.py). Para recalcular:

```powershell
python -m src.estadistica.pronostico      # E1 → data/gold/pronostico_e1.json (también lo hace el pipeline diario)
python -m src.estadistica.multivariado    # E3 → data/gold/multivariado_e3.json (también lo hace el pipeline diario)
python -m src.estadistica.experimento     # E2 → data/estadistica/ (≈ 2 min; se corre a mano, no en el pipeline)
```

Diccionario de datos de la capa Oro: [`docs/diccionario_datos_oro.md`](docs/diccionario_datos_oro.md).

## Estructura del repositorio

```
Proyecto_Limones/
├── config/            # parámetros del pipeline
├── data/
│   ├── bronze/        # crudo
│   ├── silver/        # limpio
│   ├── gold/          # analítico
│   ├── cache/         # renglones ya interpretados del SNIIM (acelera Plata)
│   └── quarantine/    # rechazados
├── dataset/           # dataset curado publicado (CC BY 4.0) con datapackage.json
├── src/
│   ├── ingest/        # scrapers y clientes de API
│   ├── quality/       # puertas de calidad, linaje y medición de rendimiento
│   ├── estadistica/   # series de tiempo, diseño de experimentos y multivariado (Análisis Estadístico)
│   ├── publicacion/   # empaquetado del dataset y diccionario de datos
│   └── transform/     # bronce → plata → oro
├── notebooks/         # notebooks de Análisis Estadístico E1, E2 y E3 (ya ejecutados)
├── dashboard/         # observatorio en línea
├── docs/              # documentación
├── tests/             # pruebas automáticas
└── logs/              # bitácoras de ejecución
```

## Entregas

| Etiqueta | Entrega | Peso | Estado |
|---|---|---|---|
| `e0` | Propuesta, máquina de captura (Bronce) y sistema de calidad inicial — [`docs/E0/`](docs/E0/) | 10 % | Entregada (entrevista de campo no realizada, declarada) |
| `e1` | Limpieza estadística, puerta de calidad Pandera y capa Oro — [`docs/E1/`](docs/E1/) | 40 % | Entregada |
| `e2` | Fuente geoespacial (INEGI + GeoPandas), ética y linaje — [`docs/E2/`](docs/E2/) | 20 % | Entregada |
| `e3` | Optimización medida del pipeline y publicación del dataset con ficha técnica — [`docs/E3/`](docs/E3/) | 15 % | Entregada |
| `e4` | Demo Day, tablero público, hallazgos y reporte final — [`docs/E4/`](docs/E4/), [`reporte-final.pdf`](docs/reporte-final.pdf) | 15 % | Entregada |

Detalle en [`docs/plan_entregas.md`](docs/plan_entregas.md).

## Cómo ejecutar

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # y pega tu token de Banxico
python -m pytest         # pruebas automáticas
python -m src.pipeline   # captura incremental + Plata + Oro + linaje
python -m src.quality.benchmark      # comparativa de rendimiento antes (e2) vs. después
python -m src.publicacion.dataset    # genera dataset/ y el .zip para el Release
python -m src.observatorio.demo      # demo en vivo: datos → puerta de calidad → tablero
```