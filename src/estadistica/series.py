"""Herramientas de series de tiempo para Análisis Estadístico (E1), solo con numpy y scipy.

Se programan aquí (en lugar de depender de statsmodels) para que el laboratorio corra igual en Windows,
en GitHub Actions y en cualquier equipo con las dependencias del proyecto. Cada función sigue la
fórmula estándar del libro de texto y está probada en tests/test_estadistica.py.

Contenido:
  - descomposicion(): clásica aditiva o multiplicativa con media móvil centrada.
  - adf(): prueba de Dickey-Fuller aumentada (rezagos por AIC, p-valor de MacKinnon 1994).
  - acf(), pacf(), ccf(): autocorrelación, autocorrelación parcial (Durbin-Levinson) y correlación cruzada.
  - SES, Holt y Holt-Winters aditivo: parámetros por mínimos cuadrados de los errores a un paso.
  - ARIMA(p, d, q) por suma de cuadrados condicional (CSS) y AIC.
  - ljung_box(): prueba de Ljung-Box sobre residuos.
  - metricas(): MAE, RMSE y MAPE.
"""
import numpy as np
import pandas as pd
from scipy import optimize, stats


# ----------------------------------------------------------------------------- descriptivos
def descomposicion(y: pd.Series, periodo: int, modelo: str = "aditivo") -> pd.DataFrame:
    """Descomposición clásica: tendencia (media móvil centrada 2×periodo), estacionalidad y residuo."""
    x = y.astype(float)
    if periodo % 2 == 0:
        tendencia = x.rolling(periodo, center=True).mean().rolling(2).mean().shift(-1)
    else:
        tendencia = x.rolling(periodo, center=True).mean()
    sin_tend = x - tendencia if modelo == "aditivo" else x / tendencia
    fase = np.arange(len(x)) % periodo
    indice = pd.Series(sin_tend.values).groupby(fase).mean()
    indice = indice - indice.mean() if modelo == "aditivo" else indice / indice.mean()
    estacional = pd.Series(indice.values[fase], index=x.index)
    residuo = x - tendencia - estacional if modelo == "aditivo" else x / (tendencia * estacional)
    return pd.DataFrame({"observado": x, "tendencia": tendencia, "estacional": estacional, "residuo": residuo})


def acf(y, nlags: int = 30) -> np.ndarray:
    x = np.asarray(y, float) - np.mean(y)
    den = np.sum(x ** 2)
    return np.array([1.0] + [np.sum(x[k:] * x[:-k]) / den for k in range(1, nlags + 1)])


def pacf(y, nlags: int = 30) -> np.ndarray:
    """Autocorrelación parcial por la recursión de Durbin-Levinson."""
    r = acf(y, nlags)
    phi = np.zeros((nlags + 1, nlags + 1))
    salida = [1.0]
    phi[1, 1] = r[1]
    salida.append(r[1])
    for k in range(2, nlags + 1):
        num = r[k] - np.sum(phi[k - 1, 1:k] * r[1:k][::-1])
        den = 1 - np.sum(phi[k - 1, 1:k] * r[1:k])
        phi[k, k] = num / den
        phi[k, 1:k] = phi[k - 1, 1:k] - phi[k, k] * phi[k - 1, 1:k][::-1]
        salida.append(phi[k, k])
    return np.array(salida)


def ccf(x, y, max_rezago: int = 12) -> pd.Series:
    """Correlación de x(t - k) con y(t) para k = 0..max_rezago (¿x anticipa a y?)."""
    x, y = pd.Series(np.asarray(x, float)), pd.Series(np.asarray(y, float))
    return pd.Series({k: x.shift(k).corr(y) for k in range(0, max_rezago + 1)}, name="correlacion")


def banda_confianza(n: int) -> float:
    return 1.96 / np.sqrt(n)


# ----------------------------------------------------------------------------- Dickey-Fuller aumentada
_TAU_C = {"max": 2.74, "min": -18.83, "star": -1.61,
          "small": [2.1659, 1.4412, 0.038269], "large": [1.7339, 0.93202, -0.12745, -0.010368]}
CRITICOS_ADF_C = {"1%": -3.43, "5%": -2.86, "10%": -2.57}   # asintóticos, modelo con constante


def _p_mackinnon(tau: float) -> float:
    """p-valor aproximado de MacKinnon (1994) para el modelo con constante y una serie."""
    if tau > _TAU_C["max"]:
        return 1.0
    if tau < _TAU_C["min"]:
        return 0.0
    coef = _TAU_C["small"] if tau <= _TAU_C["star"] else _TAU_C["large"]
    return float(stats.norm.cdf(np.polyval(coef[::-1], tau)))


def _ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    s2 = resid @ resid / (n - k)
    cov = s2 * np.linalg.inv(X.T @ X)
    return beta, np.sqrt(np.diag(cov)), resid


def adf(y, max_rezago: int = None) -> dict:
    """Δy_t = a + γ·y_{t-1} + Σ φ_i·Δy_{t-i} + e_t. H0: γ = 0 (raíz unitaria, NO estacionaria)."""
    y = np.asarray(pd.Series(y).dropna(), float)
    n = len(y)
    if max_rezago is None:
        max_rezago = int(np.floor(12 * (n / 100) ** 0.25))
    dy = np.diff(y)
    mejor = None
    for p in range(0, max_rezago + 1):
        # misma muestra para todos los rezagos (comparables por AIC)
        Y = dy[max_rezago:]
        cols = [np.ones_like(Y), y[max_rezago:-1]] + [dy[max_rezago - i:-i] for i in range(1, p + 1)]
        X = np.column_stack(cols)
        beta, se, resid = _ols(X, Y)
        aic = len(Y) * np.log(resid @ resid / len(Y)) + 2 * X.shape[1]
        if mejor is None or aic < mejor["aic"]:
            mejor = {"aic": aic, "rezagos": p, "tau": beta[1] / se[1]}
    tau = float(mejor["tau"])
    p_valor = _p_mackinnon(tau)
    return {"estadistico": round(tau, 3), "p_valor": round(p_valor, 4), "rezagos": mejor["rezagos"],
            "criticos": CRITICOS_ADF_C, "estacionaria": p_valor < 0.05, "n": n}


# ----------------------------------------------------------------------------- suavizamiento exponencial
def _ses_filtro(y, alfa):
    nivel, pred = y[0], np.empty(len(y))
    for t in range(len(y)):
        pred[t] = nivel
        nivel = alfa * y[t] + (1 - alfa) * nivel
    return pred, nivel


def _holt_filtro(y, alfa, beta):
    nivel, tend, pred = y[0], y[1] - y[0], np.empty(len(y))
    for t in range(len(y)):
        pred[t] = nivel + tend
        nuevo = alfa * y[t] + (1 - alfa) * (nivel + tend)
        tend = beta * (nuevo - nivel) + (1 - beta) * tend
        nivel = nuevo
    return pred, (nivel, tend)


def _hw_filtro(y, alfa, beta, gamma, m):
    nivel = np.mean(y[:m])
    tend = (np.mean(y[m:2 * m]) - np.mean(y[:m])) / m
    est = list(y[:m] - nivel)
    pred = np.empty(len(y))
    for t in range(len(y)):
        s = est[t]
        pred[t] = nivel + tend + s
        nuevo = alfa * (y[t] - s) + (1 - alfa) * (nivel + tend)
        tend = beta * (nuevo - nivel) + (1 - beta) * tend
        est.append(gamma * (y[t] - nuevo) + (1 - gamma) * s)
        nivel = nuevo
    return pred, (nivel, tend, np.array(est[-m:]))


class Suavizamiento:
    """tipo: 'simple' | 'holt' | 'holt-winters' (aditivo). Ajuste por SSE de errores a un paso."""

    def __init__(self, tipo: str, periodo: int = 52):
        self.tipo, self.m = tipo, periodo

    def ajustar(self, y):
        y = np.asarray(y, float)
        self.y = y
        k = {"simple": 1, "holt": 2, "holt-winters": 3}[self.tipo]
        inicio = 2 * self.m if self.tipo == "holt-winters" else 1

        def sse(p):
            pred, _ = self._filtro(y, p)
            e = y[inicio:] - pred[inicio:]
            return float(e @ e)

        mejor = None
        for x0 in ([0.3] * k, [0.6] * k, [0.1] * k):
            r = optimize.minimize(sse, x0, bounds=[(0.001, 0.999)] * k, method="L-BFGS-B")
            if mejor is None or r.fun < mejor.fun:
                mejor = r
        self.params = mejor.x
        self.pred_ajuste, self.estado = self._filtro(y, self.params)
        self.residuos = (y - self.pred_ajuste)[inicio:]
        n = len(self.residuos)
        self.aic = n * np.log(mejor.fun / n) + 2 * (k + (2 if self.tipo != "simple" else 1))
        return self

    def _filtro(self, y, p):
        if self.tipo == "simple":
            return _ses_filtro(y, p[0])
        if self.tipo == "holt":
            return _holt_filtro(y, p[0], p[1])
        return _hw_filtro(y, p[0], p[1], p[2], self.m)

    def pronosticar(self, h: int) -> np.ndarray:
        if self.tipo == "simple":
            return np.repeat(self.estado, h)
        if self.tipo == "holt":
            nivel, tend = self.estado
            return nivel + tend * np.arange(1, h + 1)
        nivel, tend, est = self.estado
        return np.array([nivel + tend * i + est[(i - 1) % self.m] for i in range(1, h + 1)])

    @property
    def nombre(self):
        return {"simple": "Suavizamiento exponencial simple", "holt": "Holt (tendencia)",
                "holt-winters": "Holt-Winters aditivo"}[self.tipo]


# ----------------------------------------------------------------------------- ARIMA
class ARIMA:
    """ARIMA(p, d, q) con media, estimado por suma de cuadrados condicional (CSS).

    Modelo sobre w = y diferenciada d veces:  (w_t − μ) = Σ φ_i (w_{t−i} − μ) + Σ θ_j e_{t−j} + e_t.
    Valores iniciales por Hannan-Rissanen (AR largo → residuos → regresión), que evita que el optimizador
    se quede atorado lejos de la solución.
    """

    def __init__(self, p: int, d: int, q: int):
        self.orden = (p, d, q)

    @staticmethod
    def _residuos(z, ar, ma):
        p, q = len(ar), len(ma)
        e = np.zeros(len(z))
        for t in range(len(z)):
            pred = 0.0
            for i in range(p):
                if t - 1 - i >= 0:
                    pred += ar[i] * z[t - 1 - i]
            for j in range(q):
                if t - 1 - j >= 0:
                    pred += ma[j] * e[t - 1 - j]
            e[t] = z[t] - pred
        return e

    def _inicio_hannan_rissanen(self, z, p, q):
        if p + q == 0:
            return np.zeros(0)
        m = min(max(10, 2 * (p + q)), len(z) // 4)
        X = np.column_stack([z[m - i:len(z) - i] for i in range(1, m + 1)])
        phi_largo, *_ = np.linalg.lstsq(X, z[m:], rcond=None)
        e = np.r_[np.zeros(m), z[m:] - X @ phi_largo]
        k = m + max(p, q)
        cols = [z[k - i:len(z) - i] for i in range(1, p + 1)] + [e[k - j:len(z) - j] for j in range(1, q + 1)]
        beta, *_ = np.linalg.lstsq(np.column_stack(cols), z[k:], rcond=None)
        return np.clip(beta, -0.95, 0.95)

    def ajustar(self, y):
        p, d, q = self.orden
        self.y = np.asarray(y, float)
        w = np.diff(self.y, n=d) if d else self.y.copy()
        self.w, self.mu = w, float(np.mean(w))
        z = w - self.mu
        inicio = max(p, q)

        def css(theta):
            e = self._residuos(z, theta[:p], theta[p:])
            return float(e[inicio:] @ e[inicio:])

        candidatos = [self._inicio_hannan_rissanen(z, p, q), np.zeros(p + q), np.full(p + q, 0.3)]
        mejor = None
        for x0 in candidatos:
            if p + q == 0:
                mejor = type("R", (), {"x": np.zeros(0), "fun": css(np.zeros(0))})
                break
            r = optimize.minimize(css, x0, bounds=[(-0.99, 0.99)] * (p + q), method="L-BFGS-B")
            if mejor is None or r.fun < mejor.fun:
                mejor = r
        self.ar, self.ma = mejor.x[:p], mejor.x[p:]
        self.theta = np.r_[self.mu, mejor.x]
        self.e = self._residuos(z, self.ar, self.ma)
        self.residuos = self.e[inicio:]
        n = len(self.residuos)
        self.sigma2 = mejor.fun / n
        self.aic = n * np.log(self.sigma2) + 2 * (p + q + 2)   # + media + varianza
        return self

    def pronosticar(self, h: int) -> np.ndarray:
        p, d, q = self.orden
        z, e = list(self.w - self.mu), list(self.e)
        futuro = []
        for _ in range(h):
            pred = sum(self.ar[i] * z[-1 - i] for i in range(p)) + sum(self.ma[j] * e[-1 - j] for j in range(q))
            z.append(pred)
            e.append(0.0)
            futuro.append(pred + self.mu)
        futuro = np.array(futuro)
        if d == 0:
            return futuro
        niveles = [self.y]
        for _ in range(d - 1):
            niveles.append(np.diff(niveles[-1]))
        for k in range(d, 0, -1):
            futuro = niveles[k - 1][-1] + np.cumsum(futuro)
        return futuro

    @property
    def nombre(self):
        return f"ARIMA{self.orden}"


def seleccionar_arima(y, p_max=3, d=1, q_max=3):
    """Malla de órdenes; gana el menor AIC (misma d para que los AIC sean comparables)."""
    tabla, mejor = [], None
    for p in range(p_max + 1):
        for q in range(q_max + 1):
            try:
                m = ARIMA(p, d, q).ajustar(y)
            except (np.linalg.LinAlgError, ValueError):
                continue
            tabla.append({"p": p, "d": d, "q": q, "AIC": round(m.aic, 2)})
            if mejor is None or m.aic < mejor.aic:
                mejor = m
    return mejor, pd.DataFrame(tabla).sort_values("AIC").reset_index(drop=True)


# ----------------------------------------------------------------------------- diagnóstico y error
def ljung_box(residuos, rezagos: int = 10, gl_modelo: int = 0) -> dict:
    """H0: los residuos no tienen autocorrelación (son ruido blanco)."""
    r = np.asarray(residuos, float)
    n = len(r)
    rho = acf(r, rezagos)[1:]
    Q = n * (n + 2) * np.sum(rho ** 2 / (n - np.arange(1, rezagos + 1)))
    gl = max(rezagos - gl_modelo, 1)
    p = float(stats.chi2.sf(Q, gl))
    return {"Q": round(float(Q), 2), "gl": gl, "p_valor": round(p, 4), "ruido_blanco": p > 0.05}


def metricas(real, pred) -> dict:
    real, pred = np.asarray(real, float), np.asarray(pred, float)
    e = real - pred
    return {"MAE": round(float(np.mean(np.abs(e))), 3), "RMSE": round(float(np.sqrt(np.mean(e ** 2))), 3),
            "MAPE": round(float(np.mean(np.abs(e) / np.abs(real)) * 100), 2)}
