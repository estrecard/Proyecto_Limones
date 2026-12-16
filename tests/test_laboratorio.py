"""Catálogo de pruebas de hipótesis e interfaz del laboratorio estadístico (docs/laboratorio.html)."""
import json

import pytest

from src.estadistica import pruebas as PR
from src.observatorio import laboratorio as LAB

E1 = {"ganador": "ARIMA(3, 0, 2)",
      "adf_entrenamiento": {"estadistico": -4.5, "p_valor": 0.0002, "rezagos": 3},
      "adf_diferencia": {"estadistico": -6.2, "p_valor": 0.0},
      "ljung_box": {"Q": 4.8, "gl": 5, "p_valor": 0.44},
      "levene_varianza": {"estadistico": 0.01, "p_valor": 0.94},
      "shapiro_residuos": {"estadistico": 0.99, "p_valor": 0.30}}
E3 = {"mardia": {"chi2_asimetria": 71.8, "gl_asimetria": 84, "p_asimetria": 0.82, "z_curtosis": -1.6, "p_curtosis": 0.10},
      "manova": {"wilks": {"lambda": 0.56, "F": 1.23, "gl1": 6, "gl2": 22, "p_valor": 0.33},
                 "pillai": {"traza": 0.47, "F": 1.24, "gl1": 6, "gl2": 24, "p_valor": 0.32}},
      "anovas_separados": [{"variable": "precio_mediano", "F": 2.5, "p_valor": 0.12}]}


def test_decision_con_alfa_005():
    p = PR._prueba("E1", "x", "?", "H0", "t", 0.049, "rechaza", "no rechaza", "nb")
    assert p["decision"] == "Se rechaza H₀" and p["lectura"] == "rechaza"
    p = PR._prueba("E1", "x", "?", "H0", "t", 0.051, "rechaza", "no rechaza", "nb")
    assert p["decision"] == "No se rechaza H₀" and p["lectura"] == "no rechaza"


def test_pruebas_e1_interpreta_cada_prueba():
    ps = {p["prueba"]: p for p in PR.pruebas_e1(E1)}
    adf = ps["Dickey-Fuller aumentada (nivel)"]
    assert adf["decision"] == "Se rechaza H₀" and "d = 0" in adf["lectura"]     # estacionaria
    lb = ps["Ljung-Box sobre residuos de ARIMA(3, 0, 2)"]
    assert lb["decision"] == "No se rechaza H₀" and "ruido blanco" in lb["lectura"].lower()   # lo deseado
    assert len(PR.pruebas_e1(E1)) == 5


def test_pruebas_e3_manova_y_anovas_separados():
    ps = PR.pruebas_e3(E3)
    assert [p["prueba"] for p in ps][:4] == ["Mardia — asimetría multivariada", "Mardia — curtosis multivariada",
                                            "MANOVA — Lambda de Wilks", "MANOVA — Traza de Pillai"]
    assert all(p["decision"] == "No se rechaza H₀" for p in ps)
    assert "no explica" in ps[2]["lectura"]


def test_formato_p():
    assert PR.formato_p(0.0001) == "< 0.001"
    assert PR.formato_p(0.04567) == "0.0457"


def test_plantilla_del_laboratorio_tiene_las_cuatro_pestanas():
    for panel in ['data-p="e1"', 'data-p="e2"', 'data-p="e3"', 'data-p="pr"']:
        assert panel in LAB.PLANTILLA
    assert "__DATOS__" in LAB.PLANTILLA and "/*CSS*/" in LAB.PLANTILLA
    assert "http://" not in LAB.PLANTILLA.replace("http://www.w3.org/2000/svg", "")   # sin recursos externos


def test_laboratorio_se_genera_con_datos_incrustados(tmp_path, monkeypatch):
    gold = tmp_path / "gold"
    gold.mkdir()
    (tmp_path / "docs").mkdir()
    (gold / "pronostico_e1.json").write_text(json.dumps({**E1, "frase_cliente": "hola"}), encoding="utf-8")
    (gold / "pruebas_estadisticas.json").write_text(json.dumps({"pruebas": PR.pruebas_e1(E1)}), encoding="utf-8")
    monkeypatch.setattr(LAB, "ruta", lambda clave: tmp_path / clave)
    monkeypatch.setattr(LAB, "RAIZ", tmp_path)
    monkeypatch.setattr(LAB, "CARPETA_E2", tmp_path / "no_existe")
    html = open(LAB.generar(), encoding="utf-8").read()
    datos = json.loads(html.split('type="application/json">')[1].split("</script>")[0].replace("<\\/", "</"))
    assert datos["e1"]["ganador"] == "ARIMA(3, 0, 2)"
    assert datos["e2"] is None and datos["e3"] is None          # sin datos: la página no se rompe
    assert len(datos["pruebas"]) == 5


@pytest.mark.parametrize("texto", ["</script><script>alert(1)</script>"])
def test_datos_no_pueden_cerrar_el_script(tmp_path, monkeypatch, texto):
    gold = tmp_path / "gold"
    gold.mkdir()
    (tmp_path / "docs").mkdir()
    (gold / "pronostico_e1.json").write_text(json.dumps({**E1, "frase_cliente": texto}), encoding="utf-8")
    monkeypatch.setattr(LAB, "ruta", lambda clave: tmp_path / clave)
    monkeypatch.setattr(LAB, "RAIZ", tmp_path)
    monkeypatch.setattr(LAB, "CARPETA_E2", tmp_path / "no_existe")
    html = open(LAB.generar(), encoding="utf-8").read()
    assert html.count("</script>") == 2                          # solo los dos cierres propios de la página
