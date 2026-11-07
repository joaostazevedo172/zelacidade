/*
 * ZelaCidade — Sensor de nível de água em bueiro (ESP32 + HC-SR04 + DHT22)
 * Simulação: https://wokwi.com (importar sketch.ino + diagram.json)
 *
 * O ultrassônico fica na tampa do bueiro apontado para baixo:
 *   nivel_cm = ALTURA_BUEIRO_CM - distancia_medida_cm
 * Publica JSON a cada 5 s (na simulação; em campo seria a cada 5 min) no tópico
 *   zelacidade/sensores/<SENSOR_ID>/nivel
 * LED vermelho acende e o buzzer toca localmente quando nivel >= 30 cm.
 *
 * Bibliotecas (Wokwi Library Manager / Arduino IDE): PubSubClient, DHT sensor library
 */
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

#define SENSOR_ID       "BUE-001"
#define BAIRRO          "Vila Esperanca"
#define LAT             -23.561
#define LNG             -46.655
#define ALTURA_BUEIRO_CM 100.0
#define NIVEL_CRITICO    30.0

#define PIN_TRIG 5
#define PIN_ECHO 18
#define PIN_DHT  15
#define PIN_LED  2
#define PIN_BUZZ 4
#define PIN_POT  34   // potenciômetro simula intensidade de chuva (pluviômetro)

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASS = "";
const char* MQTT_HOST = "broker.hivemq.com";   // broker público para teste; troque pelo seu
const int   MQTT_PORT = 1883;

WiFiClient wifi;
PubSubClient mqtt(wifi);
DHT dht(PIN_DHT, DHT22);
unsigned long ultimoEnvio = 0;

float medirDistanciaCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  long dur = pulseIn(PIN_ECHO, HIGH, 30000);
  if (dur == 0) return -1;            // sem eco: leitura inválida
  return dur * 0.0343 / 2.0;
}

void conectar() {
  while (WiFi.status() != WL_CONNECTED) { delay(250); Serial.print("."); }
  while (!mqtt.connected()) {
    String id = String("esp32-") + SENSOR_ID;
    if (mqtt.connect(id.c_str())) Serial.println("\nMQTT conectado");
    else { Serial.print("falha MQTT rc="); Serial.println(mqtt.state()); delay(2000); }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT); pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_LED, OUTPUT);  pinMode(PIN_BUZZ, OUTPUT);
  dht.begin();
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  conectar();
}

void loop() {
  if (!mqtt.connected()) conectar();
  mqtt.loop();
  if (millis() - ultimoEnvio < 5000) return;
  ultimoEnvio = millis();

  float dist = medirDistanciaCm();
  if (dist < 0) { Serial.println("leitura invalida descartada"); return; }
  float nivel = max(0.0f, (float)(ALTURA_BUEIRO_CM - dist));
  float chuva = analogRead(PIN_POT) / 4095.0 * 60.0;   // 0-60 mm/h
  float temp = dht.readTemperature();

  bool critico = nivel >= NIVEL_CRITICO;
  digitalWrite(PIN_LED, critico);
  if (critico) tone(PIN_BUZZ, 1000, 200);

  char payload[256];
  snprintf(payload, sizeof(payload),
    "{\"sensor_id\":\"%s\",\"timestamp\":\"%lu\",\"nivel_cm\":%.1f,\"chuva_mm_h\":%.1f,"
    "\"temperatura_c\":%.1f,\"lat\":%.3f,\"lng\":%.3f,\"bairro\":\"%s\"}",
    SENSOR_ID, millis() / 1000, nivel, chuva, isnan(temp) ? 0.0 : temp, LAT, LNG, BAIRRO);
  String topico = String("zelacidade/sensores/") + SENSOR_ID + "/nivel";
  mqtt.publish(topico.c_str(), payload);
  Serial.println(payload);
}
