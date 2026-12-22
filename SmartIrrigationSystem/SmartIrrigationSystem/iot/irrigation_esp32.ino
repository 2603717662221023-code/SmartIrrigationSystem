#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// Update these values for your own Wi-Fi and computer.
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* SERVER_URL = "http://192.168.1.5:5000";

#define SOIL_PIN 34
#define DHT_PIN 4
#define RELAY_PIN 26
#define DHT_TYPE DHT22

DHT dht(DHT_PIN, DHT_TYPE);

// Calibrate these using your own sensor's raw ADC readings.
const int DRY_RAW = 3000;
const int WET_RAW = 1200;

// Verify relay active level from its datasheet/module markings.
const int RELAY_ON = LOW;
const int RELAY_OFF = HIGH;

unsigned long lastSend = 0;
const unsigned long SEND_INTERVAL = 5000;

void setPump(bool on) {
  digitalWrite(RELAY_PIN, on ? RELAY_ON : RELAY_OFF);
}

void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT);
  setPump(false); // Fail-safe startup state
  dht.begin();

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWi-Fi connected. ESP32 IP: " + WiFi.localIP().toString());
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    setPump(false);
    WiFi.reconnect();
    delay(1000);
    return;
  }

  if (millis() - lastSend < SEND_INTERVAL) return;
  lastSend = millis();

  int raw = analogRead(SOIL_PIN);
  int moisture = map(raw, DRY_RAW, WET_RAW, 0, 100);
  moisture = constrain(moisture, 0, 100);

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("DHT read failed; keeping pump OFF.");
    setPump(false);
    return;
  }

  Serial.printf("Soil: %d%% | Temp: %.1f C | Humidity: %.1f%%\n",
                moisture, temperature, humidity);

  HTTPClient http;
  http.begin(String(SERVER_URL) + "/api/sensor-data");
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<200> payload;
  payload["moisture"] = moisture;
  payload["temperature"] = temperature;
  payload["humidity"] = humidity;
  String body;
  serializeJson(payload, body);

  int postCode = http.POST(body);
  if (postCode > 0) {
    Serial.println("Sensor API: " + http.getString());
  } else {
    Serial.printf("Sensor POST failed: %d\n", postCode);
    setPump(false);
    http.end();
    return;
  }
  http.end();

  // Poll backend for AUTO or MANUAL pump command.
  HTTPClient control;
  control.begin(String(SERVER_URL) + "/api/control");
  int getCode = control.GET();

  if (getCode == HTTP_CODE_OK) {
    StaticJsonDocument<200> response;
    DeserializationError err = deserializeJson(response, control.getString());
    if (!err) {
      const char* status = response["pump_status"] | "OFF";
      bool shouldRun = (String(status) == "ON");
      setPump(shouldRun);
      Serial.println(shouldRun ? "Pump command: ON" : "Pump command: OFF");
    } else {
      setPump(false);
      Serial.println("Invalid control response; pump OFF.");
    }
  } else {
    setPump(false);
    Serial.printf("Control GET failed: %d; pump OFF.\n", getCode);
  }
  control.end();
}
