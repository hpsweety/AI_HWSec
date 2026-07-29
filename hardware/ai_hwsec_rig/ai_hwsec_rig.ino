#include <SoftwareSerial.h>

// Pins Configuration
const int LED_GREEN = 8;
const int LED_YELLOW = 9;
const int LED_RED = 10;
const int BUZZER = 11;

const int RF_ANALOG_SENSOR_PIN = A0; // Antenna / RF Detector Input

// Software Serial for HC-12 (Tx=2, Rx=3)
SoftwareSerial hc12(2, 3);

void setup() {
  Serial.begin(115200); // High-speed Serial to Python PC Backend
  hc12.begin(9600);

  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_YELLOW, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  // Initial Boot LED Sweep
  digitalWrite(LED_GREEN, HIGH);
  delay(200);
  digitalWrite(LED_YELLOW, HIGH);
  delay(200);
  digitalWrite(LED_RED, HIGH);
  delay(300);
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_YELLOW, LOW);
  digitalWrite(LED_RED, LOW);

  // Ready State
  digitalWrite(LED_GREEN, HIGH);
}

void loop() {
  // Read analog RF signal power level
  int rf_raw = analogRead(RF_ANALOG_SENSOR_PIN);
  
  // Check if HC-12 receives covert wireless transmissions
  bool hc12_active = false;
  if (hc12.available()) {
    hc12_active = true;
    while (hc12.available()) {
      hc12.read(); // Flush buffer
    }
  }

  // Determine if anomaly / threat detected
  bool is_threat = (rf_raw > 650) || hc12_active;

  if (is_threat) {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, HIGH);
    tone(BUZZER, 2400, 150); // Alarm Siren
  } else {
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, LOW);
    noTone(BUZZER);
  }

  // Send JSON Payload to Python Backend via Serial USB
  Serial.print("{\"rf_raw\":");
  Serial.print(rf_raw);
  Serial.print(",\"hc12_active\":");
  Serial.print(hc12_active ? "true" : "false");
  Serial.print(",\"threat_alert\":");
  Serial.print(is_threat ? "true" : "false");
  Serial.println("}");

  delay(500); // 2Hz Update rate
}
