# Relatoría de la etapa E1 — LimónLab Colima



**Integrante:** Liza la foránea · **Periodo:** 12 al 13 de noviembre de 2026

## 1. Objetivo de la etapa

Llevar los datos crudos del observatorio (precios del SNIIM, clima de Tecomán y tipo de cambio) a las capas
**Plata** y **Oro** mediante un pipeline automático de limpieza estadística, con una **puerta de calidad** que manda
los registros inválidos a cuarentena con su motivo, sin borrar nada.

## 2. Qué se hizo

1. **Puerta de calidad con Pandera.** Las 12 reglas del plan de calidad de la E0 se convirtieron en un esquema de
   Pandera por fuente. Cada regla lleva su código (CQ-01 a CQ-12) para que la cuarentena diga exactamente qué falló.
2. **Resolución de conflictos.** Un mismo día y mercado puede reportar varias presentaciones (caja, arpilla, kilo),
   y las observaciones vienen escritas a mano con errores. Se consolidaron y se normalizaron.
3. **Diagnóstico de faltantes.** Se armó el panel completo de días hábiles por mercado y calibre, y se probó si
   los huecos dependían de la temporada, del día de la semana o del precio.
4. **Atípicos y ruido.** Se separó la tendencia del precio con una mediana móvil y se aplicaron Z-score robusto e IQR al residuo.
5. **Reducción, integración, discretización y normalización.** Paso a semanas, unión con el clima y el dólar,
   jerarquías (temporada, región, tamaño) y columnas Min-Max y Z-score.
6. **Automatización y pruebas.** La capa Oro se agregó al pipeline y a GitHub Actions, con 32 pruebas automáticas.

## 3. Decisiones importantes y por qué

| Decisión | Alternativa descartada | Razón |
|---|---|---|
| Consolidar presentaciones con la **mediana** | Promedio | Una presentación con precio extremo movería mucho el promedio |
| Buscar atípicos en el **residuo** respecto a la tendencia | Z-score sobre el precio | El limón es muy estacional: todo febrero saldría "atípico" |
| Estimar la escala con los residuos **distintos de 0** de todas las series | MAD/IQR por serie | El precio es "pegajoso" (76.7 % de residuos = 0) y la MAD por serie valía 0 |
| Corregir solo desviaciones **aisladas** (≤ 2 días) | Corregir todo lo marcado | 59 de 62 desviaciones duraban varios días: eran cambios de precio reales, no errores |
| No imputar huecos **largos** | Interpolar todo | Indicio de MNAR: el limón de Colima no llegó a ese mercado; inventar precios sesgaría el pronóstico |
| Trabajar por **semana** | Por día | Es el horizonte que necesita el cliente (pronóstico a 2–4 semanas) y reduce el ruido diario |

## 4. Problemas encontrados y cómo se resolvieron

| Problema | Solución |
|---|---|
| La primera versión de atípicos marcó **0** casos (MAD = 0) y el IQR marcó **3,552** (cualquier cambio de precio) | Residuo relativo y escala con residuos distintos de 0 (defecto D15) |
| Rachas de varios días se trataban como ruido | Regla de persistencia: solo se corrige lo aislado (D16) |
| Error de parámetros duplicados en el esquema de Pandera | Corregido antes de ejecutar (D17) |
| La expresión regular no reconocía "A LA ALAZA" | Lo detectó una prueba automática; se corrigió (D18) |
| Windows bloquea algunas librerías compiladas (Control inteligente de aplicaciones) | Se usa `python -m pip`, CSV como respaldo y GitHub Actions como entorno limpio |

## 5. Hallazgos sobre los datos

- La puerta de calidad encontró un **error real** del SNIIM: un precio frecuente menor que el mínimo (Cd. Obregón, 05/03/2025).
- Los faltantes **no son al azar**: algunos mercados no reportan ciertos días de la semana, y los huecos aparecen cuando el precio venía más bajo.
- El calibre **# 5** domina los registros, y el calibre # 2 de origen Colima no aparece en ningún mercado.
- No hay registros de origen Colima en la Central de Abasto de Iztapalapa (CDMX): el limón colimense que reporta el SNIIM va sobre todo al norte y al Bajío.

## 6. Aprendizajes

- Los datos reales no se comportan como en los ejemplos de clase: el precio del limón se repite igual muchos días, y por eso los métodos de atípicos daban resultados absurdos hasta que adapté el cálculo.
- Los datos faltantes no siempre son al azar: al probarlo descubrí que dependen del día de la semana y del precio, por eso no conviene rellenar todos los huecos.
- Las pruebas automáticas sí sirven: una prueba encontró un error en la limpieza de las observaciones antes de que afectara los datos.

## 7. Siguientes pasos

- Usar `data/gold/limon_semanal_nacional.csv` (calibre # 5) como variable objetivo del pronóstico.
- Recalcular los parámetros de normalización solo con el periodo de entrenamiento al modelar.
- La entrevista de campo de la E0 finalmente no se realizó; ver la nota en [`docs/E0/entrevista.md`](E0/entrevista.md).

## Análisis Estadístico — E1: pronóstico (entrega de diciembre)

El pronóstico se entregó después, con la fecha que amplió el Mtro. Joel.
Notebook: [`notebooks/E1_pronostico.ipynb`](../notebooks/E1_pronostico.ipynb).
Código: [`src/estadistica/series.py`](../src/estadistica/series.py) y [`pronostico.py`](../src/estadistica/pronostico.py).

- **Qué se hizo:** se caracterizó la serie nacional del limón #5 (205 semanas) y se descompuso (modelo aditivo).
  Se probó la estacionariedad con Dickey-Fuller aumentada: es estacionaria, d = 0. Se leyeron la ACF, la PACF y la
  correlación cruzada con lluvia y dólar. Compitieron cuatro modelos: suavizamiento simple, Holt, Holt-Winters y
  ARIMA elegido por AIC. La selección se hizo con 26 semanas que los modelos no vieron.
- **Decisión clave:** elegir el modelo por su error **fuera de la muestra** y no por el AIC ni por lo sofisticado.
  Holt-Winters modela la estacionalidad, pero quedó peor que el ARIMA(3,0,2).
- **Qué salió mal:** el primer optimizador del ARIMA se quedaba atorado y dejaba autocorrelación en los residuos.
  Se reescribió centrando la serie en su media, con valores iniciales de Hannan-Rissanen y varios puntos de
  arranque. Después, los residuos pasaron Ljung-Box (p ≈ 0.44). Defecto D28 del registro PSP.
- **Qué se aprendió:** el hallazgo 1 del observatorio ("ningún método simple le gana a la semana pasada") y el
  ARIMA no se contradicen. A 1 semana empatan; de 2 a 4 semanas el ARIMA reduce el error entre 3 y 30 %, y se
  comprobó en ventanas de 26, 52 y 100 semanas.

## Uso de IA generativa

Se usó **Claude (Anthropic)** como asistente para:
- diseñar las reglas de la puerta de calidad, el diagnóstico de faltantes y el tratamiento de atípicos;
- programar `gold.py`, `gates.py` y sus pruebas;
- redactar borradores del reporte de limpieza, la ficha de entrega y esta relatoría.

En la entrega de Análisis Estadístico de diciembre, Claude programó las pruebas estadísticas sin statsmodels
(ADF, ACF y PACF, suavizamiento, ARIMA, Ljung-Box) y armó el notebook.

Todo el código se ejecutó y verificó con pruebas automáticas, incluidas las de `tests/test_estadistica.py`, que
comprueban cada prueba estadística con datos sintéticos de respuesta conocida.
