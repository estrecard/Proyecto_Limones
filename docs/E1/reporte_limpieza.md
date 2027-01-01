# Reporte de limpieza y preprocesamiento — E1

*Generado automáticamente por `src/transform/gold.py` el 01/01/2027 06:58.*

## 1. Resolución de conflictos de esquema (SNIIM)

El mismo día, mercado y calibre puede aparecer en varias presentaciones (caja de 20 kg, arpilla de 15 kg, kilogramo...).
Como todos los precios se pidieron en **$/kg calculado**, las presentaciones son comparables y se consolidan con la **mediana**.

| Concepto | Valor |
|---|---|
| Registros en Plata | 19725 |
| Llaves únicas (fecha, mercado, calibre) | 15690 |
| Llaves con varias presentaciones | 3066 |
| Textos distintos en 'observaciones' | 17 |
| Categorías después de normalizar | {'Sin observación': 19702, 'Baja': 10, 'Alza': 8, 'Otra': 5} |

Otras resoluciones: comillas eliminadas de los nombres de mercado; texto libre de observaciones normalizado
con expresiones regulares (corrige errores como "A LA ALAZA" o "a la alza") a *Alza / Baja / Otra*.

## 2. Valores faltantes: diagnóstico del mecanismo

Se construyó el panel completo **día hábil × serie (mercado, calibre)** dentro del periodo activo de cada serie.

| Concepto | Valor |
|---|---|
| Días hábiles con publicación del SNIIM | 1005 |
| Celdas del panel | 17109 |
| Celdas faltantes | 1419 (8.29 %) |

**Faltantes por temporada (%):** {'Alta oferta (may-sep)': 8.75, 'Baja oferta (ene-abr)': 8.03, 'Transición (oct-dic)': 7.83}

**Faltantes por día de la semana (%):** {'Jueves': 10.51, 'Lunes': 11.23, 'Martes': 4.71, 'Miércoles': 10.38, 'Viernes': 4.82}

**Pruebas:**
- Independencia faltante × temporada (χ²): p = 0.152
- Independencia faltante × día de la semana (χ²): p = 1.43e-40
- Precio previo a un hueco vs. sin hueco (Mann-Whitney): p = 1.58e-07
  (mediana 20.53 vs 23.68 $/kg)

**Interpretación:**
- **Temporada:** p = 0.152 → el porcentaje de faltantes **no** cambia de forma significativa entre temporadas.
- **Día de la semana:** p = 1.43e-40 → los faltantes **dependen del día** (algunos mercados no reportan ciertos días). La falta depende de una variable observada, así que el mecanismo **no es MCAR** sino **MAR**.
- **Precio antes del hueco:** p = 1.58e-07, mediana 20.53 vs 23.68 $/kg → los huecos aparecen cuando el precio venía **más bajo**: indicio de **MNAR** (el limón de Colima deja de llegar a ese mercado cuando no conviene enviarlo). Por eso los huecos largos **no se imputan**.
- **Conclusión:** los faltantes **no son MCAR**. Los huecos cortos se tratan como MAR (se pueden interpolar) y los huecos largos como posible MNAR (se dejan vacíos y se documentan).
- Series más incompletas: {'Colima: Centros de distribución de Colima | Limón c/semilla # 5': 58.9, 'Sonora: Central de Abasto de Cd. Obregón | Limón c/semilla # 5': 58.2, 'Sonora: Central de Abasto de Cd. Obregón | Limón c/semilla # 3': 40.6, 'Sonora: Central de Abasto de Cd. Obregón | Limón c/semilla # 4': 4.3, 'Sinaloa: Zona de Abasto de Mazatlán | Limón c/semilla # 5': 3.9, 'Durango: Centro de Distribución y Abasto de Gómez Palacio | Limón c/semilla # 5': 3.6}

**Otras fuentes:** Open-Meteo: 0 días faltantes (serie diaria completa). Banxico: fines de semana y festivos: el FIX no se publica (faltante estructural).

## 3. Imputación justificada

| Caso | Mecanismo | Tratamiento | Justificación |
|---|---|---|---|
| Huecos interiores ≤ 2 semanas en la serie semanal | MAR (festivos, días sin reporte) | Interpolación lineal | El precio cambia de forma gradual; un hueco corto se aproxima bien con sus vecinos |
| Huecos > 2 semanas | Probable MNAR (el limón de Colima no llegó a ese mercado) | **No se imputa**, queda vacío | Inventar semanas sin comercio sesgaría el modelo |
| Tipo de cambio en fines de semana y festivos | Estructural | LOCF (último valor publicado) | El FIX publicado sigue vigente hasta la siguiente publicación |

| Concepto | Valor |
|---|---|
| Semanas vacías antes de imputar | 152 |
| Semanas imputadas (interpolación) | 11 |
| Semanas que quedan vacías (huecos largos) | 141 |
| Días de tipo de cambio rellenados con LOCF | 456 |

Cada valor imputado queda marcado en la columna `imputado` de la capa Oro.

## 4. Atípicos y ruido

El precio del limón es muy estacional: una regla global marcaría como "atípico" todo febrero. Por eso se calcula una
**tendencia local** (mediana móvil centrada de 15 días hábiles por serie) y los métodos se aplican al
**residuo relativo** = (precio − tendencia) / tendencia.

**Hallazgo:** el precio es "pegajoso" — el **76.5 %** de los residuos es exactamente 0 porque el mismo
precio se repite varios días. Serie por serie, la MAD y el IQR valen 0, lo que hace inútiles ambos métodos
(el Z robusto divide entre 0 y el IQR marcaría cualquier cambio de precio). Por eso la escala se estima con los
**3683 residuos distintos de 0, juntando todas las series** (al ser porcentajes son comparables):
mediana = 0.2 %, MAD = 6.85 %.

- **Z-score robusto** (Iglewicz y Hoaglin, 1993): z = 0.6745·(x − mediana)/MAD; atípico si |z| > 3.5 (equivale a desviarse más de ~35.8 % de la tendencia).
- **IQR de Tukey**: atípico fuera de [-27.0 %, 27.2 %].

**Tratamiento:** solo se corrige lo que **ambos** métodos marcan **y es aislado** (≤ 2 días seguidos): eso es ruido
(error de captura o una venta puntual). Si la desviación se sostiene más días, es un **cambio de nivel real** del mercado:
se marca en `atipico_persistente` pero **no se modifica**. El valor corregido va en `precio_frec_limpio` y el original
se conserva en `precio_frec_original` (nada se borra).

| Concepto | Valor |
|---|---|
| Registros diarios evaluados | 15690 |
| Marcados por Z robusto | 63 |
| Marcados por IQR | 133 |
| Marcados por ambos | 63 |
| Persistentes (cambio de nivel, no se corrigen) | 58 |
| Aislados (ruido, corregidos) | 5 (0.03 %) |

Ejemplos de valores corregidos:

| Fecha | Mercado | Calibre | Precio reportado | Tendencia local | Z robusto |
|---|---|---|---|---|---|
| 28/02/2023 | Jalisco: Mercado Felipe Ángeles de Guadalajara | #5 | 40.0 | 20.0 | 9.82 |
| 05/06/2023 | Sonora: Central de Abasto de Cd. Obregón | #5 | 35.68 | 22.89 | 5.48 |
| 18/12/2026 | Colima: Centros de distribución de Colima | #5 | 32.0 | 22.0 | 4.45 |
| 11/03/2025 | Jalisco: Mercado Felipe Ángeles de Guadalajara | #5 | 36.67 | 26.0 | 4.02 |
| 22/12/2026 | Colima: Centros de distribución de Colima | #5 | 31.0 | 22.0 | 4.01 |

## 5. Reducción de datos

- **Agregación:** de 15690 registros diarios a 3538 registros semanales (factor 4.4×). La semana es el horizonte que necesita el cliente.
- **Selección de variables:** se eliminan las constantes ["calidad (siempre 'Primera')", "origen (siempre 'Colima')", "seccion (siempre 'Frutas')", 'fuente'] y las técnicas ['fecha_captura', 'archivo_origen', 'producto_id', 'advertencias'] (se conservan en Plata para trazabilidad).
- **Selección de series:** 19 series con al menos 26 semanas; descartadas por cortas: {'Aguascalientes: Central de Abasto de Aguascalientes | Limón c/semilla # 5': 1, 'Sinaloa: Zona de Abasto de Mazatlán | Limón c/semilla # 5': 22}.

## 6. Integración de fuentes heterogéneas

| Conflicto | SNIIM | Open-Meteo | Banxico | Resolución |
|---|---|---|---|---|
| Formato de fecha | `dd/mm/aaaa` (texto) | `aaaa-mm-dd` | `dd/mm/aaaa` | Conversión explícita a `datetime` con formato fijo (Plata) |
| Tipo de los valores | Texto (`"20.00"`) | Número | Texto, con `"N/E"` | Conversión a número; lo no convertible queda vacío y lo atrapa la puerta de calidad |
| Calendario | Días hábiles | Todos los días | Días hábiles bancarios | Agregación a **semana (lunes a domingo)**; LOCF diario para el tipo de cambio |
| Granularidad | Mercado × calibre × presentación | Un punto (Tecomán) | Nacional | Clima y tipo de cambio se replican para todos los mercados de la semana |
| Unidades | $/kg calculado | mm, °C | MXN/USD | Se documentan en el nombre de la columna (`_mm`, `_kg`) |
| Llave | (fecha, mercado, calibre) | fecha | fecha | Llave común: `semana` |

| Concepto | Valor |
|---|---|
| Filas integradas | 3538 |
| Semanas sin clima | 15 |
| Semanas sin tipo de cambio | 0 |

Las semanas sin clima corresponden a la semana más reciente: Open-Meteo publica el reanálisis con ~5 días de retraso,
así que esos valores se completan solos en la siguiente ejecución automática.

## 7. Discretización y jerarquías conceptuales

| Jerarquía | Niveles |
|---|---|
| Tiempo | semana → mes → trimestre → año; y **temporada** del ciclo del limón (baja oferta ene-abr, alta oferta may-sep, transición oct-dic) |
| Geografía | mercado → estado → **región** {'Centro-Norte': 3, 'Golfo-Sureste': 2, 'Noroeste': 3, 'Norte': 5, 'Occidente': 3} |
| Producto | calibre (#3, #4, #5, S/C) → **tamaño** (Mediano, Grande, Sin clasificar) |

Discretización por terciles:
- `lluvia_30d_nivel`: Baja / Media / Alta, cortes en [4.1, 86.9] mm.
- `precio_nivel`: Bajo / Medio / Alto, cortes en [20.75, 27.33] $/kg.

## 8. Normalización y estandarización

Para cada variable continua se agregan dos columnas: `_minmax` = (x − min)/(max − min) en [0, 1] y `_z` = (x − media)/desv.

| Variable | Mín | Máx | Media | Desv. estándar |
|---|---|---|---|---|
| precio | 9.33 | 74.664 | 25.2107 | 8.2344 |
| lluvia_30d_mm | 0.0 | 438.6 | 76.4428 | 99.9007 |
| lluvia_semana_mm | 0.0 | 269.8 | 18.1351 | 33.8654 |
| temp_media | 21.4 | 30.4714 | 26.2855 | 1.7477 |
| tipo_cambio | 16.5262 | 20.6838 | 18.275 | 1.1362 |

Los parámetros se guardan en `data/gold/parametros_normalizacion.json`. **Nota para el modelado (E1/E3):** al entrenar un modelo,
los parámetros deben recalcularse solo con el periodo de entrenamiento para no filtrar información del futuro.

### 8.1 Análisis comparativo: Min-Max contra Z-score

Las dos técnicas cambian la escala sin cambiar la forma de la distribución, pero responden distinto a los extremos.
Se midió con los datos de esta ejecución:

| Variable | Asimetría | Min-Max: mediana | Min-Max: ancho del 50 % central | Z-score: rango | Z-score: % con &#124;z&#124; > 3 |
|---|---|---|---|---|---|
| precio | 1.27 | 0.225 | 0.164 | -1.93 a 6.01 | 1.12 % |
| lluvia_30d_mm | 1.64 | 0.058 | 0.298 | -0.77 a 3.63 | 2.44 % |
| lluvia_semana_mm | 3.43 | 0.008 | 0.079 | -0.54 a 7.43 | 1.99 % |
| temp_media | -0.23 | 0.561 | 0.309 | -2.8 a 2.4 | 0.0 % |
| tipo_cambio | 0.52 | 0.387 | 0.399 | -1.54 a 2.12 | 0.0 % |

**Cómo leer la tabla:**
- **Min-Max depende de solo dos valores**, el mínimo y el máximo. Si una variable tiene un extremo muy alejado
  (asimetría alta, como la lluvia, con muchas semanas en 0 mm y unas pocas de tormenta), el grueso de los datos
  queda comprimido en una franja angosta cerca de 0. Lo muestra el ancho del 50 % central: entre más chico, más
  información se pierde a la vista.
- **Z-score usa todos los datos** (media y desviación). No tiene límites fijos, así que un extremo sigue viéndose
  como extremo (|z| > 3) sin aplastar a los demás. Su debilidad es que la media y la desviación también se mueven
  con los extremos.
- **Ninguna de las dos corrige la asimetría.** Para eso sirve una transformación logarítmica, como la que se usó en
  el E3 de Análisis Estadístico para distancia, comercios y población.

**Decisión de uso en el proyecto:**

| Técnica | Dónde se usa | Por qué |
|---|---|---|
| Min-Max `[0, 1]` | Tablero y comparaciones visuales | Escala acotada e intuitiva ("0 = el más bajo observado, 1 = el más alto") |
| Z-score | PCA, clústeres y MANOVA (E3 de Análisis Estadístico) | Las técnicas basadas en varianza y distancias necesitan variables centradas con la misma varianza. Además, el PCA sobre datos estandarizados equivale a usar la matriz de correlación |
| Ninguna | Pronóstico ARIMA (E1 de Análisis Estadístico) | El modelo trabaja en $/kg para que el error y el intervalo se lean en pesos. El ARIMA centra la serie en su media internamente |

**Riesgo común a ambas:** si los parámetros se calculan con toda la serie y luego se evalúa un modelo, se filtra
información del futuro. Por eso los modelos del E1 y E3 recalculan su propia escala dentro de cada ajuste.

## 9. Salidas en la capa Oro

| Archivo | Contenido |
|---|---|
| `data/gold/sniim_diario_limpio.csv` | Precio diario consolidado con banderas de atípico y valor original |
| `data/gold/limon_semanal.csv` | Tabla analítica: mercado × calibre × semana + clima + tipo de cambio + jerarquías + normalización |
| `data/gold/limon_semanal_nacional.csv` | Variable objetivo para el pronóstico: mediana semanal por calibre + covariables |
| `data/gold/parametros_normalizacion.json` | Parámetros Min-Max y Z-score |
