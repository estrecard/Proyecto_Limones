"""El diccionario de datos de Oro se genera de los archivos reales y no deja columnas sin descripción."""
import pandas as pd

import src.publicacion.diccionario as dic
import src.utils as utils


def test_diccionario_describe_todas_las_columnas(tmp_path, monkeypatch):
    def ruta_tmp(clave):
        p = tmp_path / clave
        p.mkdir(parents=True, exist_ok=True)
        return p
    monkeypatch.setattr(utils, "ruta", ruta_tmp)
    monkeypatch.setattr(dic, "ruta", ruta_tmp)
    monkeypatch.setattr(dic, "RAIZ", tmp_path)
    (tmp_path / "docs").mkdir()
    pd.DataFrame({"destino": ["Colima: Centros de distribución de Colima"], "calibre": ["#5"], "semana": ["2026-11-30"],
                  "precio": [20.5], "precio_z": [0.1], "origen_valor": ["observado"]}).to_csv(
        ruta_tmp("gold") / "limon_semanal.csv", index=False)
    texto = open(dic.generar(), encoding="utf-8").read()
    assert "⚠ sin descripción" not in texto
    assert "`precio_z`" in texto and "Z-score" in texto


def test_columna_nueva_sin_descripcion_se_marca():
    assert dic.descripcion("columna_inventada") == "⚠ sin descripción"
