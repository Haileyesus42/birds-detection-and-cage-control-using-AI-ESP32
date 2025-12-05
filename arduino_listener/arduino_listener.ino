// ARDUINO Bird Door Control - CLEAN SERIAL VERSION
const int LED_PIN = 4;
const int DOOR_PIN = 2;

void setup() {
  Serial.begin(115200);
  while (!Serial) {;}

  pinMode(LED_PIN, OUTPUT);
  pinMode(DOOR_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  digitalWrite(DOOR_PIN, LOW);

  delay(2000);

  Serial.println("\n===============================");
  Serial.println("   ARDUINO BIRD DOOR CONTROLLER   ");
  Serial.println("===============================");
  Serial.println("Status: READY");
  Serial.println("Waiting for command...");
  Serial.println("===============================\n");
}

void loop() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "OPEN_DOOR") {

      Serial.println("\n--------------------------------");
      Serial.println(" COMMAND RECEIVED: OPEN_DOOR");
      Serial.println("--------------------------------");
      Serial.println("Action: Opening Door...");
      
      // Turn ON
      digitalWrite(LED_PIN, HIGH);
      digitalWrite(DOOR_PIN, HIGH);

      Serial.println("[✓] Door Motor Activated");
      Serial.println("[✓] LED ON");
      Serial.println("... Door will stay open for 7 sec ...");

      delay(7000);

      // Turn OFF
      digitalWrite(LED_PIN, LOW);
      digitalWrite(DOOR_PIN, LOW);

      Serial.println("[✓] LED OFF");
      Serial.println("[✓] Door Motor Deactivated");
      Serial.println("Status: DOOR CLOSED");
      Serial.println("--------------------------------\n");
    }
  }
}
