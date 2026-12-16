# Pruebas estadísticas del proyecto

**LimónLab Colima** · 29 pruebas de hipótesis, α = 0.05. Generado automáticamente por `src/estadistica/pruebas.py` el 16/12/2026 00:33. La versión interactiva está en el [laboratorio estadístico](https://estrecard.github.io/Proyecto_Limones/laboratorio.html).

| Entrega | Prueba | H₀ | Estadístico | p-valor | Decisión | Qué significa |
|---|---|---|---|---|---|---|
| E1 | Dickey-Fuller aumentada (nivel) | La serie tiene raíz unitaria (no es estacionaria) | τ = -4.782 (3 rezagos) | < 0.001 | Se rechaza H₀ | Estacionaria: el precio regresa a su media; no se diferencia (d = 0). |
| E1 | Dickey-Fuller aumentada (1.ª diferencia) | La serie diferenciada tiene raíz unitaria | τ = -6.231 | < 0.001 | Se rechaza H₀ | También estacionaria; diferenciar sería sobrediferenciar. |
| E1 | Ljung-Box sobre residuos de ARIMA(3, 0, 2) | Los residuos son ruido blanco (sin autocorrelación) | Q = 4.96 (10 rezagos, 5 gl) | 0.4203 | No se rechaza H₀ | Ruido blanco: el modelo capturó la estructura de la serie. |
| E1 | Levene (varianza 1.ª vs 2.ª mitad de residuos) | Las dos mitades tienen la misma varianza | W = 0.000 | 0.9842 | No se rechaza H₀ | Varianza estable: el intervalo es confiable. |
| E1 | Shapiro-Wilk sobre residuos | Los residuos vienen de una distribución normal | W = 0.9922 | 0.3456 | No se rechaza H₀ | Compatibles con normalidad. |
| E2 | Shapiro-Wilk de residuos del 2³ en segundos | Los residuos son normales | W = 0.845 | 0.0018 | Se rechaza H₀ | No se cumple: el ANOVA en esta escala no es válido. |
| E2 | Levene entre los 8 tratamientos del 2³ en segundos | Los 8 tratamientos tienen la misma varianza | W = 1.740 | 0.1696 | No se rechaza H₀ | Varianzas iguales. |
| E2 | Shapiro-Wilk de residuos del 2³ en log(segundos) | Los residuos son normales | W = 0.975 | 0.7989 | No se rechaza H₀ | Se cumple el supuesto de normalidad. |
| E2 | Levene entre los 8 tratamientos del 2³ en log(segundos) | Los 8 tratamientos tienen la misma varianza | W = 0.441 | 0.8617 | No se rechaza H₀ | Varianzas iguales. |
| E2 | ANOVA 2³ con bloques, log(tiempo): A · parser | El efecto es cero | F = 23.02 (gl 1, 14), cambio -20 % | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA 2³ con bloques, log(tiempo): B · caché | El efecto es cero | F = 8020.68 (gl 1, 14), cambio -99 % | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA 2³ con bloques, log(tiempo): C · formato | El efecto es cero | F = 27.72 (gl 1, 14), cambio -22 % | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA 2³ con bloques, log(tiempo): AB · parser × caché | El efecto es cero | F = 10.88 (gl 1, 14), cambio +17 % | 0.0053 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA 2³ con bloques, log(tiempo): AC · parser × formato | El efecto es cero | F = 0.96 (gl 1, 14), cambio +5 % | 0.3433 | No se rechaza H₀ | Sin efecto detectable. |
| E2 | ANOVA 2³ con bloques, log(tiempo): BC · caché × formato | El efecto es cero | F = 30.12 (gl 1, 14), cambio -23 % | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA 2³ con bloques, log(tiempo): ABC | El efecto es cero | F = 0.57 (gl 1, 14), cambio -4 % | 0.4615 | No se rechaza H₀ | Sin efecto detectable. |
| E2 | ANOVA 2³ con bloques, log(tiempo): Bloques (réplica) | El efecto es cero | F = 2.07 (gl 1, 14) | 0.1627 | No se rechaza H₀ | Sin efecto detectable. |
| E2 | ANOVA de dos vías: parser | El efecto es cero | F = 50.23 (gl 1, 12) | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA de dos vías: volumen | El efecto es cero | F = 285.27 (gl 2, 12) | < 0.001 | Se rechaza H₀ | Efecto significativo. |
| E2 | ANOVA de dos vías: parser × volumen | El efecto es cero | F = 7.90 (gl 2, 12) | 0.0065 | Se rechaza H₀ | Efecto significativo. |
| E2 | Shapiro-Wilk de residuos (dos factores) | Los residuos son normales | W = 0.952 | 0.4524 | No se rechaza H₀ | Se cumple el supuesto de normalidad. |
| E2 | t de una muestra: corrida de confirmación vs. predicción (log, sin calentamiento) | La media de la confirmación es igual a la predicha (0.0268 s) | t = -5.38 (gl 4) | 0.0058 | Se rechaza H₀ | El óptimo resultó aún más rápido que lo predicho (0.0229 s contra 0.0268 s, 15 % menos): se confirma que es la mejor combinación; la predicción del 2³ fue conservadora. |
| E3 | Mardia — asimetría multivariada | Asimetría multivariada igual a la normal | χ² = 71.85 (gl 84) | 0.8251 | No se rechaza H₀ | Compatible con normalidad multivariada. |
| E3 | Mardia — curtosis multivariada | Curtosis multivariada igual a la normal | z = -1.642 | 0.1007 | No se rechaza H₀ | Compatible con normalidad multivariada. |
| E3 | MANOVA — Lambda de Wilks | Los vectores de medias de las regiones son iguales | Λ = 0.5605, F = 1.231 (gl 6, 22) | 0.3286 | No se rechaza H₀ | La región no explica el perfil de precios. |
| E3 | MANOVA — Traza de Pillai | Los vectores de medias de las regiones son iguales | V = 0.4744, F = 1.244 (gl 6, 24) | 0.3196 | No se rechaza H₀ | La región no explica el perfil de precios. |
| E3 | ANOVA separado: precio_mediano | Las medias de las regiones son iguales | F = 2.478 | 0.1226 | No se rechaza H₀ | Sin diferencia en esta variable. |
| E3 | ANOVA separado: volatilidad_cv | Las medias de las regiones son iguales | F = 1.497 | 0.2600 | No se rechaza H₀ | Sin diferencia en esta variable. |
| E3 | ANOVA separado: amplitud_estacional | Las medias de las regiones son iguales | F = 0.82 | 0.4622 | No se rechaza H₀ | Sin diferencia en esta variable. |
