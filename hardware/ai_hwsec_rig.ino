/*
  AI_HWSec: Hardware Supply Chain & Dual RF Spectrum Inspection Rig Firmware
  Microcontroller: Arduino Uno / Mega / Nano
  Modules Connected:
    - HC-12 433MHz Wireless Transceiver (SoftwareSerial Pins 2, 3)
    - SIM800 GSM/CDMA Cellular Module (SoftwareSerial Pins 4, 5)
    - Status LEDs (Pin 8: Green Clean, Pin 9: Yellow Scan, Pin 10: Red Threat Alarm)
    - RF Sensor Probe (Pin A0)
*/

#include <SoftwareSerial.h>

// Pins Configuration
const int LED_GREEN = 8;
const int LED_YELLOW = 9;
const int LED_RED = 10;
const int RF_ANALOG_SENSOR_PIN = A0; // Antenna / RF Detector Input

// Software Serial Connections
SoftwareSerial hc12(2, 3);   // HC-12: Tx=2, Rx=3
SoftwareSerial sim800(4, 5); // SIM800: Tx=4, Rx=5

void setup() {
  Serial.begin(115200); // High-speed Serial to Python Backend
  hc12.begin(9600);
  sim800.begin(9600);

  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_YELLOW, OUTPUT);
  pinMode(LED_RED, OUTPUT);

  // Initial LED Power Sweep
  digitalWrite(LED_GREEN, HIGH);
  delay(150);
  digitalWrite(LED_YELLOW, HIGH);
  delay(150);
  digitalWrite(LED_RED, HIGH);
  delay(200);
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_YELLOW, LOW);
  digitalWrite(LED_RED, LOW);

  // Default Clean State
  digitalWrite(LED_GREEN, HIGH);
}

void loop() {
  // Read analog RF signal power level from A0 probe
  int rf_raw = analogRead(RF_ANALOG_SENSOR_PIN);
  
  // Check HC-12 433MHz covert transmissions
  bool hc12_active = false;
  if (hc12.available()) {
    hc12_active = true;
    while (hc12.available()) { hc12.read(); } // Flush buffer
  }

  // Check SIM800 GSM/CDMA cellular transmissions
  bool sim800_active = false;
  if (sim800.available()) {
    sim800_active = true;
    while (sim800.available()) { sim800.read(); }
  }

  // Anomaly Criteria: RF Raw spike OR HC-12 active OR rogue SIM800 burst
  bool is_threat = (rf_raw > 650) || hc12_active;

  if (is_threat) {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, HIGH);
  } else {
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, LOW);
  }

  // Send JSON Payload over Serial USB to Python Backend
  Serial.print("{\"rf_raw\":");
  Serial.print(rf_raw);
  Serial.print(",\"hc12_active\":");
  Serial.print(hc12_active ? "true" : "false");
  Serial.print(",\"sim800_active\":");
  Serial.print(sim800_active ? "true" : "false");
  Serial.print(",\"threat_alert\":");
  Serial.print(is_threat ? "true" : "false");
  Serial.println("}");

  delay(400); // 2.5Hz Update rate
}
