#define ledRed 2
#define ledWhite 4

void setup() {
  Serial.begin(9600);
  // put your setup code here, to run once:
  pinMode(ledRed, OUTPUT);
  pinMode(ledWhite, OUTPUT);
}

void loop() {
  // digitalWrite(ledWhite, HIGH);
  // delay(100);
  // digitalWrite(ledWhite, LOW);
  // delay(100);
  if (Serial.available() > 0) {
    String msg = Serial.readString();

    if (msg == "IN") {
      for (int i = 0; i < 5; i++) {
        digitalWrite(ledWhite, HIGH);
        delay(100);
        digitalWrite(ledWhite, LOW);
        delay(100);
      }
    } else if (msg == "FULL") {
      for (int i = 0; i < 5; i++) {
        digitalWrite(ledRed, HIGH);
        delay(100);
        digitalWrite(ledRed, LOW);
        delay(100);
      }
    } else {
      for (int i = 0; i < 5; i++) {
        digitalWrite(ledWhite, HIGH);
        delay(100);
        digitalWrite(ledWhite, LOW);
        delay(100);
        digitalWrite(ledRed, HIGH);
        delay(100);
        digitalWrite(ledRed, LOW);
        delay(100);
      }
    }
  }
}
// put your main code here, to run repeatedly:
