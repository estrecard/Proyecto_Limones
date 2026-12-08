"""Pruebas del laboratorio de Análisis Estadístico (E1, E2, E3) con datos sintéticos de respuesta conocida.

Las pruebas estadísticas se programaron con numpy/scipy (sin statsmodels); aquí se comprueba que recuperan lo que se
sembró en los datos: raíz unitaria, coeficientes AR/MA, ruido blanco, normalidad, diferencias de grupos y efectos
de un factorial.
"""
import numpy as np
import pandas as pd
import pytest

from src.estadistica import experimento as E
from src.estadistica import multivariado as MV
from src.estadistica import series as S


def ar2(n=600, phi=(0.5, 0.3), mu=0.0, semilla=1):
    rng = np.random.default_rng(semilla)
    y = np.zeros(n)
    e = rng.normal(0, 1, n)
    for t in range(2, n):
        y[t] = phi[0] * y[t - 1] + phi[1] * y[t - 2] + e[t]
    return y + mu


# ----------------------------------------------------------------------------- E1 · series de tiempo
def test_adf_distingue_caminata_aleatoria_de_ruido_blanco():
    rng = np.random.default_rng(7)
    caminata = np.cumsum(rng.normal(size=400))
    ruido = rng.normal(size=400)
    assert not S.adf(caminata)["estacionaria"]
    assert S.adf(caminata)["p_valor"] > 0.10
    assert S.adf(ruido)["estacionaria"]
    assert S.adf(ruido)["p_valor"] < 0.01


def test_arima_recupera_coeficientes_ar2():
    m = S.ARIMA(2, 0, 0).ajustar(ar2(mu=20))
    assert m.ar == pytest.approx([0.5, 0.3], abs=0.1)
    assert m.mu == pytest.approx(20, abs=0.6)


def test_arima_recupera_coeficiente_ma1():
    rng = np.random.default_rng(3)
    e = rng.normal(size=800)
    y = 10 + e[1:] + 0.6 * e[:-1]
    m = S.ARIMA(0, 0, 1).ajustar(y)
    assert m.ma[0] == pytest.approx(0.6, abs=0.1)


def test_aic_prefiere_el_orden_verdadero_frente_a_ruido():
    mejor, tabla = S.seleccionar_arima(ar2(), p_max=2, d=0, q_max=1)
    assert mejor.orden[0] >= 1                     # nunca un modelo sin memoria para un AR(2)
    assert tabla.iloc[0]["AIC"] < tabla[(tabla.p == 0) & (tabla.q == 0)]["AIC"].iloc[0]


def test_ljung_box_acepta_ruido_y_rechaza_autocorrelacion():
    rng = np.random.default_rng(11)
    assert S.ljung_box(rng.normal(size=300), rezagos=10)["ruido_blanco"]
    assert not S.ljung_box(ar2(300), rezagos=10)["ruido_blanco"]


def test_pacf_de_ar2_se_corta_despues_del_rezago_2():
    p = S.pacf(ar2(2000), 6)
    banda = S.banda_confianza(2000)
    assert abs(p[1]) > banda and abs(p[2]) > banda
    assert all(abs(p[k]) < 2 * banda for k in range(3, 7))


def test_holt_winters_sigue_una_estacionalidad_conocida():
    t = np.arange(52 * 4)
    y = 20 + 5 * np.sin(2 * np.pi * t / 52)
    m = S.Suavizamiento("holt-winters", 52).ajustar(y[:-4])
    assert np.abs(m.pronosticar(4) - y[-4:]).max() < 0.5


def test_metricas_de_error():
    r = S.metricas(np.array([10.0, 20.0]), np.array([12.0, 18.0]))
    assert r["MAE"] == pytest.approx(2.0)
    assert r["RMSE"] == pytest.approx(2.0)
    assert r["MAPE"] == pytest.approx(15.0)


# ----------------------------------------------------------------------------- E3 · multivariado
def test_mardia_acepta_normal_y_rechaza_asimetrica():
    rng = np.random.default_rng(5)
    normal = rng.multivariate_normal([0, 0, 0], np.eye(3), size=300)
    sesgada = rng.exponential(size=(300, 3)) ** 2
    assert MV.mardia(normal)["normal_multivariada"]
    assert not MV.mardia(sesgada)["normal_multivariada"]


def test_pca_varianza_suma_uno_y_cargas_son_correlaciones():
    rng = np.random.default_rng(2)
    base = rng.normal(size=200)
    X = np.column_stack([base + rng.normal(0, .1, 200), base + rng.normal(0, .1, 200), rng.normal(size=200)])
    r = MV.pca(X)
    assert r["varianza"].sum() == pytest.approx(1.0)
    assert r["varianza"][0] > 0.6                    # las dos variables gemelas forman la CP1
    assert np.abs(r["cargas"]).max() <= 1.0 + 1e-9
    assert abs(r["cargas"][0, 0]) == pytest.approx(abs(np.corrcoef(X[:, 0], r["puntajes"][:, 0])[0, 1]), abs=1e-6)


def test_manova_detecta_diferencia_sembrada_y_no_inventa_una():
    rng = np.random.default_rng(9)
    grupos = np.repeat(["a", "b", "c"], 30)
    iguales = rng.normal(size=(90, 3))
    distintos = iguales + np.where(grupos == "c", 1.5, 0)[:, None]
    assert MV.manova(distintos, grupos)["wilks"]["p_valor"] < 0.001
    assert MV.manova(distintos, grupos)["pillai"]["p_valor"] < 0.001
    assert MV.manova(iguales, grupos)["pillai"]["p_valor"] > 0.05


def test_clusteres_ward_y_kmeans_separan_grupos_claros():
    rng = np.random.default_rng(4)
    Z = np.vstack([rng.normal(0, .3, (10, 2)), rng.normal(5, .3, (10, 2))])
    c = MV.clusteres(Z, 2)
    assert c["coinciden"] == 1.0
    assert len(set(c["ward"][:10])) == 1 and len(set(c["ward"][10:])) == 1
    assert c["silueta"] > 0.8


def test_nombre_componente_usa_las_cargas_fuertes():
    cargas = pd.Series({"precio_mediano": .92, "volatilidad_cv": .29, "amplitud_estacional": .47, "pct_calibre5": .18,
                        "log_distancia_km": .12, "log_comercios_5km": -.51, "log_poblacion": -.16})
    assert MV.nombre_componente(cargas) == "Precio alto con poca competencia"


# ----------------------------------------------------------------------------- E2 · diseño de experimentos
def factorial_sintetico(efectos, replicas=3, ruido=0.05, semilla=0):
    rng = np.random.default_rng(semilla)
    filas = []
    for bloque in range(1, replicas + 1):
        for a in E.NIVELES["A_parser"]:
            for b in E.NIVELES["B_cache"]:
                for c in E.NIVELES["C_formato"]:
                    xa, xb, xc = (1 if a == E.NIVELES["A_parser"][1] else -1, 1 if b == E.NIVELES["B_cache"][1] else -1,
                                  1 if c == E.NIVELES["C_formato"][1] else -1)
                    y = 5 + efectos["A"] / 2 * xa + efectos["B"] / 2 * xb + efectos["AB"] / 2 * xa * xb + rng.normal(0, ruido)
                    filas.append({"bloque": bloque, "A_parser": a, "B_cache": b, "C_formato": c, "tiempo_s": y})
    return pd.DataFrame(filas)


def test_anova_2k_recupera_efectos_y_no_ve_el_que_no_existe():
    d = factorial_sintetico({"A": -1.0, "B": -3.0, "AB": 0.8})
    t = E.anova_2k(d).set_index("fuente")
    assert t.loc["A", "efecto"] == pytest.approx(-1.0, abs=0.1)
    assert t.loc["B", "efecto"] == pytest.approx(-3.0, abs=0.1)
    assert t.loc["AB", "efecto"] == pytest.approx(0.8, abs=0.1)
    assert t.loc["A", "p_valor"] < 0.001 and t.loc["AB", "p_valor"] < 0.001
    assert t.loc["C", "p_valor"] > 0.01               # C no tiene efecto sembrado
    assert t.loc["Error", "gl"] == 24 - 1 - 7 - 2     # 14 gl de error, como en el experimento real
    assert t.loc["Total", "SS"] == pytest.approx(t.drop(["Total"])["SS"].sum())


def test_anova_dos_vias_detecta_interaccion():
    rng = np.random.default_rng(1)
    filas = []
    for p in ["lento", "rapido"]:
        for v in [60, 120, 240]:
            for _ in range(3):
                pendiente = 0.02 if p == "lento" else 0.015
                filas.append({"parser": p, "volumen": v, "tiempo_s": pendiente * v + rng.normal(0, .05)})
    t = E.anova_dos_vias(pd.DataFrame(filas)).set_index("fuente")
    assert t.loc["parser × volumen", "p_valor"] < 0.01
    assert t.loc["Error", "gl"] == 12


def test_fraccion_2k4_es_la_mitad_con_generador_d_abc():
    combos = pd.DataFrame([(a, b, c, d) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1) for d in (-1, 1)],
                          columns=list("ABCD"))
    frac = combos[combos.A * combos.B * combos.C == combos.D]
    assert len(frac) == 8
    assert (frac.A * frac.B * frac.C * frac.D == 1).all()            # relación definidora I = ABCD
    assert ((frac.A * frac.B) == (frac.C * frac.D)).all()            # alias AB = CD (resolución IV)
