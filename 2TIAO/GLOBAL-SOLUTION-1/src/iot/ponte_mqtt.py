"""
Ponte MQTT -> IA -> API REST.

Assina  zelacidade/sensores/+/nivel, roda o detector (autoencoder + neurônio LIF) por sensor,
publica o resultado em zelacidade/alertas/<sensor_id> (consumido pelo dashboard Node-RED)
e envia a leitura analisada para a API (POST /api/sensores/leitura). Se houver alerta, a API
abre automaticamente uma solicitação de "Alagamento / bueiro" com prioridade elevada.

Uso: python -m src.iot.ponte_mqtt --broker localhost --api http://localhost:8000
"""
from __future__ import annotations

import argparse
import json

import httpx
import paho.mqtt.client as mqtt

from .anomalia import DetectorSensor

DETECTORES: dict[str, DetectorSensor] = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="localhost")
    ap.add_argument("--porta", type=int, default=1883)
    ap.add_argument("--api", default="http://localhost:8000")
    a = ap.parse_args()
    api = httpx.Client(base_url=a.api, timeout=10)

    def on_connect(cli, userdata, flags, rc, props=None):
        print("conectado ao broker, rc =", rc)
        cli.subscribe("zelacidade/sensores/+/nivel", qos=1)

    def on_message(cli, userdata, msg):
        try:
            d = json.loads(msg.payload)
        except json.JSONDecodeError:
            print("payload inválido descartado:", msg.payload[:80])
            return
        det = DETECTORES.setdefault(d["sensor_id"], DetectorSensor())
        r = det.processar(float(d["nivel_cm"]))
        d.update(r)
        cli.publish(f"zelacidade/alertas/{d['sensor_id']}", json.dumps(d), qos=1)
        resp = api.post("/api/sensores/leitura", json={k: d[k] for k in (
            "sensor_id", "timestamp", "nivel_cm", "chuva_mm_h", "temperatura_c", "lat", "lng", "bairro",
            "anomalia_score", "spike", "alerta")}).json()
        marca = " <<< ALERTA" if r["alerta"] else (" * spike" if r["spike"] else "")
        extra = f"  -> solicitação {resp['solicitacao_criada']}" if resp.get("solicitacao_criada") else ""
        print(f"{d['sensor_id']} {d['timestamp']} nivel={d['nivel_cm']:5.1f} score={r['anomalia_score']:6.2f}{marca}{extra}", flush=True)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ponte-zelacidade")
    cli.on_connect = on_connect
    cli.on_message = on_message
    cli.connect(a.broker, a.porta, 60)
    cli.loop_forever()


if __name__ == "__main__":
    main()
