# Entrega E4 · LimónLab Colima — Demo Day y reporte final

**Equipo:** Estrella Elizabeth Cárdenas Cuevas (Liza la foránea), modalidad individual autorizada · **Etiqueta:** `e4` ·
**Observatorio público:** https://estrecard.github.io/Proyecto_Limones/ · **Repositorio:** https://github.com/estrecard/Proyecto_Limones ·
**Fecha:** 04/12/2026

## Resumen en tres líneas

1. El observatorio **opera solo** cada día hábil: descarga, valida con 12 reglas, limpia, recalcula tres hallazgos y publica un **tablero** organizado en las tres preguntas del cliente.
2. **Tres hallazgos con su incertidumbre:**
   - el precio de la próxima semana se anticipa con ±$1.38/kg;
   - de octubre a diciembre el limón se paga 23 % menos (IC 95 %: −30 % a −7 %, 3 de 4 años);
   - la competencia, y no la distancia, se relaciona con el precio de cada mercado (ρ = −0.73, n = 12).
3. El **reporte técnico** permite a un tercero reproducir y operar el pipeline. Incluye la relatoría E0–E4, el modelo de negocio con costos y los pendientes declarados.

## Evidencia por criterio de la rúbrica E4

| Criterio | Evidencia (enlace) | Nota del equipo |
|---|---|---|
| **Pitch** (20) | [`docs/E4/pitch.pdf`](pitch.pdf) (11 diapositivas) · guion con tiempos: [`docs/E4/guion_pitch.pdf`](guion_pitch.pdf) · versión en línea: https://claude.ai/artifact/Ejd7aGCp9AjM8u2H7BXmFc | Organizada en las tres preguntas del cliente: de dónde salen los datos, cómo sabemos que es cierto y por qué confiar |
| **Demo en vivo** (20) | `python -m src.observatorio.demo` · [`src/observatorio/demo.py`](../../src/observatorio/demo.py) · bitácora con la ejecución "demo en vivo" en el tablero | Paso a paso frente al jurado: llegan datos del SNIIM y Banxico → puerta de calidad → **3 registros trampa rechazados** con su regla → Oro y pronóstico → tablero. **Plan B automático**: si no hay internet, sigue con la última captura y lo anuncia |
| **Reporte de inteligencia** (20) | [`docs/reporte-inteligencia.pdf`](../reporte-inteligencia.pdf) (2 páginas, fuente en `.md`) | Tres hallazgos en lenguaje claro, cada uno con **qué tan seguros estamos** y **qué hacer**; límites declarados (precio al mayoreo, sin CDMX) |
| **Reporte técnico y relatoría final** (20) | [`docs/reporte-final.pdf`](../reporte-final.pdf) (15 páginas, fuente en [`docs/reporte-final.md`](../reporte-final.md)) | Arquitectura, fuentes y ética, sistema de calidad, limpieza, análisis con supuestos, geoespacial, optimización, dataset, **guía para reproducir y operar** (sección 10), lecciones aprendidas y relatoría E0–E4 |
| **Modelo de negocio** (10) | Reporte final, sección 11 · diapositiva 10 | Tres clientes con precio: $199, $1,490 y $6,000 al mes. Costo de operación ≈ $4,600/mes (con licencia comercial de Open-Meteo). Punto de equilibrio: 4 empacadoras. Precios declarados como hipótesis por validar |
| Tablero | [`docs/index.html`](../index.html) → https://estrecard.github.io/Proyecto_Limones/ · generador [`src/observatorio/tablero.py`](../../src/observatorio/tablero.py) | Se regenera en cada ejecución; sin dependencias nuevas (gráficas SVG), funciona sin internet; modo claro y oscuro |
| Hallazgos reproducibles | [`src/observatorio/hallazgos.py`](../../src/observatorio/hallazgos.py) → [`data/gold/hallazgos.json`](../../data/gold/hallazgos.json) | Backtest con origen móvil (5 métodos), bootstrap por bloques con semilla fija y Spearman; también se reporta lo que **no** se encontró (lluvia) |

## Pendientes declarados

- Entrevista de campo con un productor real (E0): no se inventó.
- Video de 2 minutos para el portafolio.
- De Análisis Estadístico: el diseño factorial 2³ (E2) y el análisis multivariado (E3).
- De Calidad: la evaluación ISO/IEC 25010 y 25012, la auditoría cruzada, MTBF/MTTR y el plan SQA IEEE 730.

## Pruebas automáticas

49 pruebas (`python -m pytest`). Las 3 nuevas de [`tests/test_e4.py`](../../tests/test_e4.py) comprueban:
- que los hallazgos detectan una temporada y una relación conocidas en datos sintéticos;
- que son reproducibles;
- que el tablero responde las tres preguntas.

## Uso de IA generativa

Declarado en la sección 15 del reporte final.
