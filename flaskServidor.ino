#include <WiFi.h>
#include <WebServer.h>
#include <DHT.h>

// Configuración WiFi
const char* ssid = "motog24";
const char* password = "shiwi2099";

// Configuración DHT11
#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

WebServer server(80);

void setup() {
  Serial.begin(115200);
  dht.begin();
  
  WiFi.begin(ssid, password);
  Serial.print("Conectando");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConectado!");
  Serial.println(WiFi.localIP());
  
  server.on("/datos", handleDatos);
  server.begin();
}

void loop() {
  server.handleClient();
}

void handleDatos() {
  delay(2000);
  
  float h = dht.readHumidity();
  float t = dht.readTemperature();
  
  String json = "{";
  json += "\"temperatura\":" + String(t) + ",";
  json += "\"humedad\":" + String(h);
  json += "}";
  
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "application/json", json);
}