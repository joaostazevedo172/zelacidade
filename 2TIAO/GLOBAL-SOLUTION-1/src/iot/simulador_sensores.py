"""
Simulador de ESP32 (DADOS SIMULADOS): reproduz data/sensores_demo.csv publicando no broker MQTT,
no mesmo formato JSON que o firmware em esp32_wokwi/sketch.ino publica.

Tópico: zelacidade/sensores/<sensor_id>/nivel
Uso:    python -m src.iot.simulador_sensores --broker localhost --velocidade 600
        (--velocidade 600 = 1 leitura de 5 min a cada 0,5 s)
        --a-partir "2026-10-03T15:00" pula direto para um evento de chuva (bom para o vídeo)
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="localhost")
    ap.add_argument("--porta", type=int, default=1883)
    ap.add_argument("--velocidade", type=float, default=600, help="fator de aceleração do tempo")
    ap.add_argument("--a-partir", default=None)
    ap.add_argument("--max", type=int, default=0, help="nº máximo de leituras por sensor (0 = todas)")
    a = ap.parse_args()

    df = pd.read_csv(ROOT / "data" / "sensores_demo.csv")
    if a.a_partir:
        df = df[df["timestamp"] >= a.a_partir]
    passos = sorted(df["timestamp"].unique())
    if a.max:
        passos = passos[: a.max]

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="simulador-esp32")
    cli.connect(a.broker, a.porta, 60)
    cli.loop_start()
    pausa = 300 / a.velocidade
    for ts in passos:
        for _, r in df[df["timestamp"] == ts].iterrows():
            payload = {"sensor_id": r.sensor_id, "timestamp": r.timestamp, "nivel_cm": r.nivel_cm,
                       "chuva_mm_h": r.chuva_mm_h, "temperatura_c": r.temperatura_c,
                       "lat": r.lat, "lng": r.lng, "bairro": r.bairro, "simulado": True}
            cli.publish(f"zelacidade/sensores/{r.sensor_id}/nivel", json.dumps(payload), qos=1)
        print(f"{ts}  publicadas {len(df[df['timestamp'] == ts])} leituras", flush=True)
        time.sleep(pausa)
    time.sleep(1)
    cli.loop_stop()
    cli.disconnect()


if __name__ == "__main__":
    main()
