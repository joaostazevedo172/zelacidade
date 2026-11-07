"""
Busca de dados externos: previsão de chuva via API REST pública Open-Meteo (sem chave).
Usada para elevar a prioridade de bueiros entupidos quando há chuva forte prevista.
Se a API estiver indisponível (sem internet), retorna fallback identificado como tal.
"""
from __future__ import annotations

import time

import httpx

_CACHE: dict[tuple, tuple[float, dict]] = {}
URL = "https://api.open-meteo.com/v1/forecast"


def chuva_prevista(lat: float, lng: float, horas: int = 24) -> dict:
    chave = (round(lat, 2), round(lng, 2))
    agora = time.time()
    if chave in _CACHE and agora - _CACHE[chave][0] < 1800:
        return _CACHE[chave][1]
    try:
        r = httpx.get(URL, params={"latitude": lat, "longitude": lng, "hourly": "precipitation",
                                   "forecast_days": 2, "timezone": "America/Sao_Paulo"}, timeout=4)
        r.raise_for_status()
        prec = r.json()["hourly"]["precipitation"][:horas]
        res = {"fonte": "open-meteo", "chuva_total_mm": round(sum(prec), 1), "max_mm_h": max(prec)}
    except Exception as e:  # sem internet / API fora
        res = {"fonte": "fallback-offline", "chuva_total_mm": 0.0, "max_mm_h": 0.0, "erro": type(e).__name__}
    _CACHE[chave] = (agora, res)
    return res
