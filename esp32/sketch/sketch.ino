#include <WiFi.h>
#include <PubSubClient.h>

// Must be the same as MQTT_PREFIX in your .env file. Make it unique.
const char* TOPIC_PREFIX = "farm-fatin-7391";
const char* MQTT_HOST = "broker.hivemq.com";

const int SOIL_PIN = 34;  // potentiometer = simulated soil-moisture sensor
const int PUMP_PIN = 26;  // LED = simulated water pump

WiFiClient wifi;
PubSubClient mqtt(wifi);
String telemetryTopic, commandTopic;
unsigned long lastSend = 0;
bool pumpOn = false;

void sendReading() {
  int moisture = map(analogRead(SOIL_PIN), 0, 4095, 0, 100);
  char payload[64];
  snprintf(payload, sizeof(payload), "{\"moisture\":%d,\"pump\":%s}",
           moisture, pumpOn ? "true" : "false");
  mqtt.publish(telemetryTopic.c_str(), payload);
  Serial.println(payload);
  lastSend = millis();
}

void onCommand(char* topic, byte* data, unsigned int length) {
  String command;
  for (unsigned int i = 0; i < length; i++) command += (char)data[i];
  if (command != "ON" && command != "OFF") return;
  pumpOn = (command == "ON");
  digitalWrite(PUMP_PIN, pumpOn ? HIGH : LOW);
  sendReading();  // report the new pump state straight away
}

void connectMqtt() {
  while (!mqtt.connected()) {
    String id = "esp32-" + String((uint32_t)esp_random(), HEX);
    if (mqtt.connect(id.c_str())) {
      mqtt.subscribe(commandTopic.c_str());
      Serial.println("MQTT connected");
    } else {
      Serial.println("MQTT failed, retrying...");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_PIN, OUTPUT);
  telemetryTopic = String(TOPIC_PREFIX) + "/telemetry";
  commandTopic = String(TOPIC_PREFIX) + "/pump/set";

  WiFi.begin("Wokwi-GUEST", "", 6);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  Serial.println("WiFi connected");

  mqtt.setServer(MQTT_HOST, 1883);
  mqtt.setCallback(onCommand);
}

void loop() {
  if (!mqtt.connected()) connectMqtt();
  mqtt.loop();
  if (millis() - lastSend >= 5000) sendReading();
}
