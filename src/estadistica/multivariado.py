"""E3 · Análisis Estadístico: perfiles multivariados de los mercados del limón de Colima.

Unidad de análisis: cada central de abasto (16 con serie suficiente). Variables (7 numéricas):
  precio_mediano ($/kg) · volatilidad_cv (%) · amplitud_estacional (%) · pct_calibre5 (%)
  log_distancia_km · log_comercios_5km · log_poblacion
Contenido: matrices de covarianzas y correlaciones, normalidad multivariada (Mardia) con Q-Q de Mahalanobis,
PCA sobre datos estandarizados y MANOVA por región (Wilks y Pillai) comparado con ANOVA separados.

Salida: data/gold/multivariado_e3.json (el tablero dibuja el mapa de componentes).
Uso:   python -m src.estadistica.multivariado
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats

from src.utils import obtener_logger, ruta

logger = obtener_logger("multivariado_e3")
VARIABLES = ["precio_mediano", "volatilidad_cv", "amplitud_estacional", "pct_calibre5",
             "log_distancia_km", "log_comercios_5km", "log_poblacion"]
RESPUESTAS_MANOVA = ["precio_mediano", "volatilidad_cv", "amplitud_estacional"]
GRUPOS = {"Norte": "Norte y Noroeste", "Noroeste": "Norte y Noroeste", "Centro-Norte": "Centro-Norte",
          "Occidente": "Occidente y Golfo", "Golfo-Sureste": "Occidente y Golfo"}
MIN_SEMANAS = 100
K_CLUSTERES = 3      # silueta parecida de k=2 a 5 (0.23–0.29); k=3 es el más interpretable (ver notebook E3)


def matriz_mercados() -> pd.DataFrame:
    t = pd.read_csv(ruta("gold") / "limon_semanal.csv", parse_dates=["semana"], encoding="utf-8-sig")
    o = t[t["origen_valor"] == "observado"]
    g = o.groupby("destino")
    m = pd.DataFrame({
        "precio_mediano": g["precio"].median(),
        "volatilidad_cv": g["precio"].std() / g["precio"].mean() * 100,
        "semanas": g["semana"].nunique(),
        "pct_calibre5": g["calibre"].apply(lambda c: (c == "#5").mean() * 100),
        "region": g["region"].first(),
    })
    mes = o.groupby(["destino", o["semana"].dt.month])["precio"].median().unstack()
    m["amplitud_estacional"] = (mes.max(axis=1) - mes.min(axis=1)) / m["precio_mediano"] * 100
    geo = pd.read_csv(ruta("gold") / "mercados_geo.csv", encoding="utf-8-sig").set_index("destino")
    m = m.join(geo[["distancia_tecoman_km", "comercios_5km", "poblacion"]])
    m["log_distancia_km"] = np.log(m["distancia_tecoman_km"])
    m["log_comercios_5km"] = np.log(m["comercios_5km"])
    m["log_poblacion"] = np.log(m["poblacion"])
    m["grupo"] = m["region"].map(GRUPOS)
    m["mercado"] = [d.split(":")[1].strip() for d in m.index]
    return m[m["semanas"] >= MIN_SEMANAS].dropna(subset=VARIABLES)


CIUDADES = {"Aguascalientes": "Aguascalientes", "La Paz": "La Paz", "Abasto de Chihuahua": "Chihuahua",
            "Juárez": "Cd. Juárez", "Torreón": "Torreón", "Colima": "Colima", "Gómez Palacio": "Gómez Palacio",
            "Felipe Ángeles": "Guadalajara (F. Ángeles)", "Abasto de Guadalajara": "Guadalajara (Abasto)",
            "San Nicolás": "Monterrey (Estrella)", "San Luis Potosí": "San Luis Potosí", "Obregón": "Cd. Obregón",
            "Hermosillo": "Hermosillo", "Villahermosa": "Villahermosa", "Malibrán": "Veracruz (Malibrán)",
            "Zacatecas": "Zacatecas"}


def ciudad_corta(mercado: str) -> str:
    return next((v for k, v in CIUDADES.items() if k in mercado), mercado[:22])


# ----------------------------------------------------------------------------- normalidad multivariada
def mahalanobis2(X: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(axis=0)
    S = np.cov(X, rowvar=False, bias=True)
    return np.einsum("ij,jk,ik->i", Xc, np.linalg.pinv(S), Xc)


def mardia(X: np.ndarray) -> dict:
    """Asimetría (b1p) y curtosis (b2p) multivariadas de Mardia (1970). H0: normalidad multivariada."""
    n, p = X.shape
    Xc = X - X.mean(axis=0)
    S = np.cov(X, rowvar=False, bias=True)
    D = Xc @ np.linalg.pinv(S) @ Xc.T
    b1 = (D ** 3).sum() / n ** 2
    b2 = (np.diag(D) ** 2).sum() / n
    gl = p * (p + 1) * (p + 2) / 6
    est_asim = n * b1 / 6
    p_asim = stats.chi2.sf(est_asim, gl)
    z_curt = (b2 - p * (p + 2)) / np.sqrt(8 * p * (p + 2) / n)
    p_curt = 2 * stats.norm.sf(abs(z_curt))
    return {"n": n, "p": p, "asimetria_b1p": round(float(b1), 3), "chi2_asimetria": round(float(est_asim), 2),
            "gl_asimetria": int(gl), "p_asimetria": round(float(p_asim), 4),
            "curtosis_b2p": round(float(b2), 3), "esperada_curtosis": p * (p + 2), "z_curtosis": round(float(z_curt), 3),
            "p_curtosis": round(float(p_curt), 4),
            "normal_multivariada": bool(p_asim > 0.05 and p_curt > 0.05)}


# ----------------------------------------------------------------------------- PCA
def pca(X: np.ndarray) -> dict:
    Z = (X - X.mean(axis=0)) / X.std(axis=0, ddof=1)
    R = np.cov(Z, rowvar=False)
    valores, vectores = np.linalg.eigh(R)
    orden = np.argsort(valores)[::-1]
    valores, vectores = valores[orden], vectores[:, orden]
    # signo: que la variable con mayor carga absoluta sea positiva (lectura estable entre corridas)
    for j in range(vectores.shape[1]):
        if vectores[np.argmax(np.abs(vectores[:, j])), j] < 0:
            vectores[:, j] *= -1
    puntajes = Z @ vectores
    cargas = vectores * np.sqrt(valores)          # correlación variable-componente
    return {"autovalores": valores, "vectores": vectores, "cargas": cargas, "puntajes": puntajes,
            "varianza": valores / valores.sum(), "Z": Z}


# ----------------------------------------------------------------------------- MANOVA
def manova(Y: np.ndarray, grupos: np.ndarray) -> dict:
    """MANOVA de un factor: matrices H (entre grupos) y E (dentro). Wilks (F de Rao) y Pillai (F aproximada)."""
    N, p = Y.shape
    niveles = pd.unique(grupos)
    g = len(niveles)
    media = Y.mean(axis=0)
    H = np.zeros((p, p))
    E = np.zeros((p, p))
    for nivel in niveles:
        Yi = Y[grupos == nivel]
        d = (Yi.mean(axis=0) - media)[:, None]
        H += len(Yi) * d @ d.T
        Ei = Yi - Yi.mean(axis=0)
        E += Ei.T @ Ei
    q = g - 1
    wilks = np.linalg.det(E) / np.linalg.det(E + H)
    t = np.sqrt((p ** 2 * q ** 2 - 4) / (p ** 2 + q ** 2 - 5)) if p ** 2 + q ** 2 - 5 > 0 else 1.0
    df1 = p * q
    w = N - 1 - (p + q + 1) / 2
    df2 = w * t - (p * q - 2) / 2
    F_w = (1 - wilks ** (1 / t)) / wilks ** (1 / t) * df2 / df1
    autov = np.linalg.eigvals(np.linalg.solve(E + H, H)).real
    pillai = float(np.sum(autov))
    s = min(p, q)
    m_ = (abs(p - q) - 1) / 2
    n_ = (N - g - p - 1) / 2
    F_p = (2 * n_ + s + 1) / (2 * m_ + s + 1) * pillai / (s - pillai)
    gl1_p, gl2_p = s * (2 * m_ + s + 1), s * (2 * n_ + s + 1)
    return {"N": N, "grupos": g, "respuestas": p,
            "wilks": {"lambda": round(float(wilks), 4), "F": round(float(F_w), 3), "gl1": round(df1, 1),
                      "gl2": round(float(df2), 1), "p_valor": round(float(stats.f.sf(F_w, df1, df2)), 4)},
            "pillai": {"traza": round(pillai, 4), "F": round(float(F_p), 3), "gl1": round(gl1_p, 1),
                       "gl2": round(gl2_p, 1), "p_valor": round(float(stats.f.sf(F_p, gl1_p, gl2_p)), 4)}}


def anovas_separados(df: pd.DataFrame, respuestas, grupo="grupo") -> pd.DataFrame:
    filas = []
    for r in respuestas:
        muestras = [g[r].values for _, g in df.groupby(grupo)]
        F, p = stats.f_oneway(*muestras)
        filas.append({"variable": r, "F": round(float(F), 3), "p_valor": round(float(p), 4)})
    return pd.DataFrame(filas)


# ----------------------------------------------------------------------------- clústeres
def silueta(Z: np.ndarray, etiquetas: np.ndarray) -> float:
    """Coeficiente de silueta promedio (distancia euclidiana)."""
    from scipy.spatial.distance import squareform, pdist
    D = squareform(pdist(Z))
    valores = []
    for i, e in enumerate(etiquetas):
        mismo = (etiquetas == e) & (np.arange(len(etiquetas)) != i)
        if not mismo.any():
            valores.append(0.0)
            continue
        a = D[i, mismo].mean()
        b = min(D[i, etiquetas == o].mean() for o in set(etiquetas) if o != e)
        valores.append((b - a) / max(a, b))
    return float(np.mean(valores))


def clusteres(Z: np.ndarray, k: int, semillas: int = 30) -> dict:
    """Jerárquico (Ward) y k-means (k-means++, mejor de varias semillas) sobre los datos estandarizados."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.cluster.vq import kmeans2
    L = linkage(Z, "ward")
    ward = fcluster(L, k, "maxclust")
    mejor = None
    for s in range(semillas):
        centros, etq = kmeans2(Z, k, seed=s, minit="++")
        sse = sum(((Z[etq == j] - centros[j]) ** 2).sum() for j in range(k))
        if mejor is None or sse < mejor[0]:
            mejor = (sse, etq)
    # renumerar k-means para que use las mismas etiquetas que Ward (por mayoría)
    km = mejor[1]
    mapa = {j: pd.Series(ward[km == j]).mode()[0] for j in set(km)}
    km = np.array([mapa[j] for j in km])
    return {"linkage": L, "ward": ward, "kmeans": km, "sse_kmeans": float(mejor[0]),
            "coinciden": float((ward == km).mean()), "silueta": silueta(Z, ward)}


def nombre_cluster(perfil: pd.Series) -> str:
    """perfil = medias estandarizadas del clúster por variable."""
    if perfil["volatilidad_cv"] > 0.8 and perfil["log_comercios_5km"] > 0.5:
        return "Grandes y volátiles"
    if perfil["log_distancia_km"] > 0.4:
        return "Lejanos y mejor pagados"
    return "Estables y baratos"


def nombre_componente(cargas: pd.Series, umbral: float = 0.5) -> str:
    """Nombre de negocio a partir de las cargas fuertes (|carga| >= umbral), con su signo.
    Las reglas van de la más específica a la más general; el notebook E3 las revisa contra la tabla de cargas."""
    fuertes = {v: c for v, c in cargas.items() if abs(c) >= umbral}
    pos = {v for v, c in fuertes.items() if c > 0}
    neg = {v for v, c in fuertes.items() if c < 0}
    tamano = {"log_comercios_5km", "log_poblacion"} & pos
    if {"volatilidad_cv", "amplitud_estacional"} <= pos and tamano:
        return "Mercado grande y volátil"
    if {"volatilidad_cv", "amplitud_estacional"} <= pos:
        return "Inestabilidad del precio"
    if "log_distancia_km" in pos:
        return "Lejanía de Tecomán"
    if "precio_mediano" in pos and cargas.get("log_comercios_5km", 0) <= -0.4:   # margen: la carga ronda −0.5 según los datos de la semana
        return "Precio alto con poca competencia"
    if "precio_mediano" in pos:
        return "Nivel de precio"
    if tamano:
        return "Tamaño de la plaza"
    top = cargas.abs().sort_values(ascending=False).index[:2]
    return " y ".join(t.replace("log_", "") for t in top)


def analizar() -> dict:
    m = matriz_mercados()
    X = m[VARIABLES].to_numpy(float)
    mar = mardia(X)
    d2 = mahalanobis2(X)
    res = pca(X)
    cargas = pd.DataFrame(res["cargas"], index=VARIABLES, columns=[f"CP{i + 1}" for i in range(len(VARIABLES))])
    nombres = {c: nombre_componente(cargas[c]) for c in ["CP1", "CP2", "CP3"]}
    Y = m[RESPUESTAS_MANOVA].to_numpy(float)
    man = manova(Y, m["grupo"].to_numpy())
    sep = anovas_separados(m, RESPUESTAS_MANOVA)
    cl = clusteres(res["Z"], K_CLUSTERES)
    perfiles = pd.DataFrame(res["Z"], columns=VARIABLES).groupby(cl["ward"]).mean()
    nombres_cl = {int(c): nombre_cluster(perfiles.loc[c]) for c in perfiles.index}
    puntos = [{"mercado": r["mercado"], "ciudad": ciudad_corta(r["mercado"]), "destino": i, "grupo": r["grupo"], "CP1": round(float(res["puntajes"][k, 0]), 3),
               "CP2": round(float(res["puntajes"][k, 1]), 3), "precio": round(float(r["precio_mediano"]), 2),
               "cluster": nombres_cl[int(cl["ward"][k])]}
              for k, (i, r) in enumerate(m.iterrows())]
    resultado = {
        "generado": datetime.now().isoformat(timespec="seconds"), "n_mercados": len(m), "variables": VARIABLES,
        "mardia": mar, "varianza_explicada": [round(float(v), 4) for v in res["varianza"]],
        "autovalores": [round(float(v), 3) for v in res["autovalores"]],
        "cargas": cargas.round(3).to_dict(), "nombres": nombres, "puntos": puntos,
        "manova": man, "anovas_separados": sep.to_dict("records"),
        "grupos": m["grupo"].value_counts().to_dict(),
        "clusteres": {"k": K_CLUSTERES, "silueta": round(cl["silueta"], 3), "ward_kmeans_coinciden": cl["coinciden"],
                      "tamanos": pd.Series([nombres_cl[int(c)] for c in cl["ward"]]).value_counts().to_dict()},
    }
    (ruta("gold") / "multivariado_e3.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False),
                                                       encoding="utf-8")
    logger.info(f"Multivariado E3: CP1+CP2 explican {100 * sum(res['varianza'][:2]):.0f} % · "
                f"MANOVA Wilks p = {man['wilks']['p_valor']}, Pillai p = {man['pillai']['p_valor']}")
    return resultado


if __name__ == "__main__":
    analizar()
