# Ficha de entrega técnica — E1

| Campo | Valor |
|---|---|
| Proyecto | Trusted Data Lab — **LimónLab Colima** (Observatorio del Limón de Colima) |
| Entrega | **E1** — Pipelines de limpieza estadística hacia Plata y Oro, con puerta de calidad automática y cuarentena |
| Integrante | Liza la foránea (trabajo individual) · GitHub: `estrecard` |
| Repositorio | https://github.com/estrecard/Proyecto_Limones |
| Etiqueta | `e1` → https://github.com/estrecard/Proyecto_Limones/tree/e1 |
| Fecha de entrega | 13/11/2026 |
| Docentes | Armando Roman Gallardo Heredia (Ingeniería de Datos) · Mtro. Joel (Análisis Estadístico) · Mtra. Isis (Calidad en los Sistemas de Información) |

## 1. Entregables y ubicación

| # | Entregable solicitado | Dónde está | Evidencia |
|---|---|---|---|
| 1a | Valores faltantes: diagnóstico MCAR/MAR/MNAR e imputación justificada | `src/transform/gold.py` → `diagnosticar_faltantes()`, `semanal_sniim()`, `semanal_dolar()` | [Reporte §2–3](reporte_limpieza.md#2-valores-faltantes-diagnóstico-del-mecanismo) |
| 1b | Atípicos y ruido (IQR y Z-score robusto) | `tratar_atipicos()` | [Reporte §4](reporte_limpieza.md#4-atípicos-y-ruido) |
| 1c | Normalización Min-Max y Z-score | `normalizar()` → columnas `_minmax` y `_z`; `data/gold/parametros_normalizacion.json` | [Reporte §8](reporte_limpieza.md#8-normalización-y-estandarización) · análisis comparativo Min-Max contra Z-score en el §8.1 (agregado el 07/12) |
| 1d | Discretización y jerarquías conceptuales | `discretizar()` → temporada, región, tamaño, terciles de lluvia y precio | [Reporte §7](reporte_limpieza.md#7-discretización-y-jerarquías-conceptuales) |
| 1e | Reducción de datos | `semanal_sniim()` → agregación diaria → semanal y selección de variables y series | [Reporte §5](reporte_limpieza.md#5-reducción-de-datos) |
| 2 | Integración y resolución de conflictos de esquema y tipos | `consolidar_sniim()`, `integrar()`; conversión de tipos en `src/transform/silver.py` | [Reporte §1 y §6](reporte_limpieza.md#6-integración-de-fuentes-heterogéneas) |
| 3 | Puerta de calidad automática con **Pandera** y cuarentena con motivo | `src/quality/gates.py` (un `DataFrameSchema` por fuente) → `data/quarantine/*_cuarentena.csv` | [`docs/plan_calidad.md`](../plan_calidad.md) · `logs/calidad_AAAAMMDD.json` |
| 3b | Diccionario de datos de la capa Oro | [`docs/diccionario_datos_oro.md`](../diccionario_datos_oro.md), generado por `src/publicacion/diccionario.py` | 4 tablas, tipo, % faltantes, rango y descripción por columna (agregado el 07/12) |
| 4 | Ficha técnica y relatoría | Este archivo · [`docs/relatoria-E1.md`](../relatoria-E1.md) | — |

Se entregan **scripts en `src/`** (opción permitida por la rúbrica). El reporte [`docs/E1/reporte_limpieza.md`](reporte_limpieza.md)
se **genera automáticamente** en cada ejecución con los números reales de esa corrida.

## 1b. Análisis Estadístico — pronóstico (Mtro. Joel)

*Entregado el 07/12/2026, con la fecha ampliada; interfaz interactiva y catálogo de pruebas agregados el 16/12/2026, según la retroalimentación del maestro.* Notebook: [`notebooks/E1_pronostico.ipynb`](../../notebooks/E1_pronostico.ipynb) ·
código: [`src/estadistica/series.py`](../../src/estadistica/series.py), [`pronostico.py`](../../src/estadistica/pronostico.py) ·
resultado: [`data/gold/pronostico_e1.json`](../../data/gold/pronostico_e1.json), que se recalcula en cada ejecución del pipeline.

| Elemento | Dónde (notebook) | Resultado |
|---|---|---|
| Caracterización (tendencia, estacionalidad, ciclos) | §1 | 205 semanas (2023-01 a 2026-11); picos en marzo y agosto-septiembre, valle de octubre a diciembre |
| Descomposición aditiva contra multiplicativa | §2 | Aditiva: la dispersión anual no crece con el nivel de forma significativa (r = 0.66, p = 0.34, 4 años) |
| Estacionariedad: Dickey-Fuller aumentada | §3 | τ = −4.49, p < 0.001 en entrenamiento: estacionaria, **d = 0** |
| ACF, PACF y correlación cruzada | §4 | PACF significativa en los rezagos 1–3. Lluvia: sin relación de 0 a 10 semanas y −0.27 a 12 semanas (se confunde con la estacionalidad). Dólar: correlación por tendencia común, no se usa |
| Cuatro modelos más línea base | §5 | Suavizamiento simple, Holt, Holt-Winters aditivo (periodo 52) y ARIMA elegido por AIC en una malla p, q = 0…3: **ARIMA(3,0,2)**, AIC 183.1 |
| Selección con datos no vistos | §6 y §6.1 | Origen móvil, 26 semanas, horizontes 1–4. **ARIMA: MAE $2.31, RMSE $3.12, MAPE 10.2 %**, el mejor. Gana de 2 a 4 semanas también en ventanas de 52 y 100; a 1 semana empata con "semana pasada" |
| Residuos del ganador | §7 | Ljung-Box p = 0.44 (ruido blanco), Levene p = 0.94 (varianza estable), Shapiro p = 0.30 |
| Pronóstico para el cliente | §8 y tablero | Próxima semana ≈ $20.21/kg (80 %: $16.62–$22.47). Intervalos a partir de los errores reales del backtest |
| **Interfaz interactiva** | [Laboratorio estadístico, pestaña E1](https://estrecard.github.io/Proyecto_Limones/laboratorio.html#e1) | Elegir modelo y horizonte (1–4 semanas) recalcula MAE, RMSE y MAPE contra "semana pasada"; pronóstico con bandas del 80 y 95 %; ACF/PACF; tabla AIC |
| **Pruebas de hipótesis** | [Catálogo](../pruebas_estadisticas.md) · [pestaña de pruebas](https://estrecard.github.io/Proyecto_Limones/laboratorio.html#pr) | ADF en nivel y en diferencia, Ljung-Box, Levene y Shapiro de residuos: H₀, estadístico, p y decisión |

Las pruebas (ADF con valores p de MacKinnon, ACF/PACF, suavizamiento, ARIMA por mínimos cuadrados condicionales y
Ljung-Box) se programaron con numpy y scipy. Cada una se verifica con datos sintéticos de respuesta conocida en
[`tests/test_estadistica.py`](../../tests/test_estadistica.py).

## 2. Flujo implementado

```
Bronce (crudo) ─► silver.py: tipos y fechas ─► Pandera (CQ-01..CQ-12, CQ-ESQ) ─┬─► Plata
                                                                               └─► Cuarentena (regla_fallida, motivo, fecha_rechazo)
Plata ─► gold.py: conflictos ─► faltantes ─► atípicos ─► reducción semanal ─► imputación
               ─► integración (SNIIM + clima + tipo de cambio) ─► discretización ─► normalización ─► Oro
```

Todo corre con un solo comando (`python -m src.pipeline`) y de forma automática en **GitHub Actions** de lunes a viernes.

## 3. Resultados principales (ejecución del 13/11/2026)

| Etapa | Resultado |
|---|---|
| Puerta de calidad | SNIIM 19,150/19,151 aceptados (99.99 %); **1 registro en cuarentena** (CQ-04: precio frecuente menor que el mínimo, Cd. Obregón, 05/03/2025); 57 advertencias CQ-09. Open-Meteo y Banxico, 100 % |
| Conflictos de esquema | 2,064 + 936 llaves (fecha, mercado, calibre) con varias presentaciones, consolidadas con la mediana del precio en $/kg |
| Faltantes | 8.42 % del panel diario. **No son MCAR**: dependen del día de la semana (χ², p ≈ 1e-38 → MAR) y aparecen cuando el precio venía más bajo (Mann-Whitney, p ≈ 3e-6 → indicio de MNAR) |
| Imputación | 11 semanas interpoladas (huecos ≤ 2 semanas); 141 semanas de huecos largos sin imputar; 440 días de tipo de cambio con LOCF |
| Atípicos | Precio "pegajoso" (76.7 % de residuos = 0) → escala estimada con residuos distintos de 0. 62 desviaciones fuertes: **59 cambios de nivel reales** (se marcan) y **3 ruidos aislados** (se corrigen) |
| Reducción | 15,214 registros diarios → 3,433 semanales (4.4×); 19 series válidas |
| Oro | `limon_semanal.csv` (tabla analítica), `limon_semanal_nacional.csv` (variable objetivo), `sniim_diario_limpio.csv` |

## 4. Cómo reproducir

```powershell
git clone https://github.com/estrecard/Proyecto_Limones.git
cd Proyecto_Limones
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env               # pegar el token de Banxico
python -m pytest                     # 32 pruebas
python -m src.pipeline --solo-plata  # Plata (Pandera) + Oro con los datos de Bronce ya descargados
python -m src.pipeline               # captura incremental + Plata + Oro
```

## 5. Pruebas automáticas

| Archivo | Qué prueba |
|---|---|
| `tests/test_gates.py` | Cada regla de la puerta Pandera manda a cuarentena el error que le corresponde, con su motivo |
| `tests/test_ingesta_y_plata.py` | Lector del SNIIM con una página real, conversión de tipos y consolidación de capturas |
| `tests/test_gold.py` | Mediana de presentaciones, texto libre, atípico aislado vs. cambio de nivel, imputación solo de huecos cortos, LOCF, Min-Max y Z-score |

## 6. Evidencias

- Ejecuciones de GitHub Actions (Bronce → Plata → Oro), manuales y programadas: https://github.com/estrecard/Proyecto_Limones/actions/workflows/pipeline.yml
- Pruebas: [`docs/E1/evidencia_pruebas.txt`](evidencia_pruebas.txt) (32 pruebas aprobadas)
- Reporte de calidad: `logs/calidad_AAAAMMDD.json` · Resumen de Oro: `logs/gold_resumen.json`
- Registros en cuarentena: `data/quarantine/sniim_cuarentena.csv`
