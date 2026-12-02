"""Ingesta de Open-Meteo Historical Weather API: clima diario de Tecomán, Colima, hacia la capa Bronce.

No requiere token. Los datos de reanálisis (ERA5) tienen unos días de retraso,
por eso la fecha final por defecto es hoy menos 5 días.

Uso:
    python -m src.ingest.open_meteo                      # desde fecha_inicio_historico hasta hace 5 días
    python -m src.ingest.open_meteo --inicio 2025-01-01 --fin 2025-01-31
"""
import argparse
import json
import time
from datetime import date, timedelta

from src.utils import RAIZ, cargar_config, guardar_bronce, obtener_logger, peticion_con_reintentos

logger = obtener_logger("open_meteo")
RETRASO_DIAS = 5
REINTENTOS_CUERPO = 3
PAUSA_CUERPO_SEG = 5


def extraer(inicio: date, fin: date):
    """Descarga el clima diario del periodo y lo guarda crudo en data/bronze/open_meteo/."""
    cfg_total = cargar_config()
    cfg = cfg_total["fuentes"]["open_meteo"]
    params = {
        "latitude": cfg["latitud"],
        "longitude": cfg["longitud"],
        "start_date": inicio.isoformat(),
        "end_date": fin.isoformat(),
        "daily": ",".join(cfg["variables_diarias"]),
        "timezone": cfg_total["proyecto"]["zona_horaria"],
    }

    logger.info(f"Consultando clima de {cfg['ubicacion']} del {inicio} al {fin}")
    # Open-Meteo a veces responde 200 con el cuerpo vacío o una página de error (saturación o mantenimiento):
    # eso también se reintenta con espera creciente, y nunca se guarda en Bronce una respuesta inválida (defecto D27).
    for intento in range(1, REINTENTOS_CUERPO + 1):
        resp = peticion_con_reintentos(cfg["url"], params=params, logger=logger)
        try:
            cuerpo = resp.json()
            if "daily" not in cuerpo or "time" not in cuerpo["daily"]:
                raise ValueError(f"Respuesta inesperada de Open-Meteo: {json.dumps(cuerpo)[:300]}")
            break
        except ValueError as e:
            logger.warning(f"Open-Meteo respondió sin datos válidos (intento {intento}/{REINTENTOS_CUERPO}): "
                           f"{str(e)[:120]} · inicio de la respuesta: {resp.text[:80]!r}")
            if intento == REINTENTOS_CUERPO:
                raise
            time.sleep(PAUSA_CUERPO_SEG * 2 ** (intento - 1))
    dias = len(cuerpo["daily"]["time"])

    archivo = guardar_bronce(
        fuente="open_meteo",
        contenido=resp.text,
        extension="json",
        metadatos={
            "url": resp.url,
            "ubicacion": cfg["ubicacion"],
            "latitud": cfg["latitud"],
            "longitud": cfg["longitud"],
            "periodo_inicio": inicio.isoformat(),
            "periodo_fin": fin.isoformat(),
            "registros": dias,
            "status_http": resp.status_code,
        },
    )
    logger.info(f"Guardados {dias} días en {archivo.relative_to(RAIZ)}")
    return archivo


def main():
    cfg = cargar_config()
    parser = argparse.ArgumentParser(description="Ingesta Open-Meteo → Bronce")
    parser.add_argument("--inicio", default=cfg["proyecto"]["fecha_inicio_historico"], help="AAAA-MM-DD")
    parser.add_argument("--fin", default=(date.today() - timedelta(days=RETRASO_DIAS)).isoformat(), help="AAAA-MM-DD")
    args = parser.parse_args()
    extraer(date.fromisoformat(args.inicio), date.fromisoformat(args.fin))


if __name__ == "__main__":
    main()