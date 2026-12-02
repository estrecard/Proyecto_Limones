"""Pruebas de la E4: hallazgos reproducibles, tablero y puerta de calidad de la demo."""
import json

import numpy as np
import pandas as pd
import pytest

import src.observatorio.hallazgos as hall
import src.observatorio.tablero as tab
import src.utils as utils


@pytest.fixture
def oro_sintetico(tmp_path, monkeypatch):
    """Serie semanal con temporada conocida: oct-dic 20 % más barato."""
    def ruta_tmp(clave):
        p = tmp_path / clave
        p.mkdir(parents=True, exist_ok=True)
        return p
    for m in (utils, hall, tab):
        monkeypatch.setattr(m, "ruta", ruta_tmp)
    monkeypatch.setattr(tab, "RAIZ", tmp_path)
    rng = np.random.default_rng(0)
    semanas = pd.date_range("2023-01-02", periods=200, freq="W-MON")
    precio = 25 * np.where(semanas.month >= 10, 0.8, 1.0) + rng.normal(0, 0.8, len(semanas))
    nac = pd.DataFrame({"producto": "L5", "calibre": "#5", "semana": semanas, "precio_mediana": precio, "mercados": 10})
    nac.to_csv(ruta_tmp("gold") / "limon_semanal_nacional.csv", index=False)
    filas = []
    for i, (com, base) in enumerate([(100, 30), (300, 27), (800, 24), (1500, 21), (2000, 19)]):
        for s in semanas[:20]:
            filas.append({"destino": f"Estado{i}: Mercado {i}", "calibre": "#5", "semana": s, "precio": base,
                          "origen_valor": "observado", "distancia_tecoman_km": 100 * i, "comercios_5km": com,
                          "region": "Norte"})
    pd.DataFrame(filas).to_csv(ruta_tmp("gold") / "limon_semanal.csv", index=False)
    return tmp_path


def test_hallazgos_detectan_temporada_y_competencia(oro_sintetico):
    r = hall.calcular()
    pron, temp, merc = r["hallazgos"]
    assert [h["id"] for h in r["hallazgos"]] == ["H1", "H2", "H3"]
    assert -25 < temp["datos"]["diferencia_pct"] < -15                 # se programó -20 %
    assert temp["datos"]["ic95_pct"][1] < 0                            # el intervalo no incluye 0
    assert merc["datos"]["spearman_comercios"][0] == -1.0              # más comercios, menor precio
    p = pron["datos"]["pronostico"]
    assert len(p) == 4 and all(x["bajo80"] <= x["pronostico"] <= x["alto80"] for x in p)
    assert (oro_sintetico / "gold" / "hallazgos.json").exists()


def test_hallazgos_son_reproducibles(oro_sintetico):
    a = hall.calcular()["hallazgos"][1]["datos"]["ic95_pct"]
    b = hall.calcular()["hallazgos"][1]["datos"]["ic95_pct"]
    assert a == b                                                      # semilla fija en el bootstrap


def test_tablero_responde_las_tres_preguntas(oro_sintetico):
    hall.calcular()
    logs = oro_sintetico / "logs"
    logs.mkdir()
    (logs / "ejecuciones.jsonl").write_text(json.dumps({"fecha_ejecucion": "2026-12-01T08:00:00", "modo": "incremental",
                                                        "estado": "ok", "errores": []}) + "\n", encoding="utf-8")
    pagina = open(tab.generar(), encoding="utf-8").read()
    for texto in ["¿De dónde salen los datos?", "¿Cómo sabemos que es cierto?", "¿Por qué confiar en el sistema?",
                  "Qué tan seguros estamos", "<svg"]:
        assert texto in pagina
