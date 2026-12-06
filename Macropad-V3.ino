// Macropad V3 - ESP32-S2 Mini, 10 Tasten (2 Reihen x 5)

const unsigned long DEBOUNCE_DELAY  = 50;
const unsigned long HOLD_DELAY      = 400;
const unsigned long REPEAT_INTERVAL = 100;
const unsigned long LONG_PRESS_TIME = 800;

struct ButtonConfig {
  uint8_t pin;
  const char* shortCode;
  const char* longCode;
  bool sendOnPress;
  bool autoRepeat;
};

// Pins laut Macropad V3.kicad_pcb. Reihenfolge wie auf dem Pad,
// von vorne gesehen, ESP32 rechts.
//
//  pin  kurz          lang      beim Druecken  Wiederholen
const ButtonConfig config[] = {
    // obere Reihe
    { 4, "SPOTIFY",      "BACKUP", false, false},  // SW10
    { 5, "AUDIO_TOGGLE", nullptr,  true,  false},  // SW9
    { 2, "MIC_TOGGLE",   nullptr,  true,  false},  // SW8
    { 3, "MUTE",         nullptr,  true,  false},  // SW7
    { 1, "SCREENSHOT",   "LOCK",   false, false},  // SW6

    // untere Reihe
    { 7, "PREV",         nullptr,  true,  false},  // SW5
    { 6, "PLAYPAUSE",    nullptr,  true,  false},  // SW4
    { 9, "NEXT",         nullptr,  true,  false},  // SW3
    { 8, "VOL_DOWN",     nullptr,  true,  true },  // SW2
    {11, "VOL_UP",       nullptr,  true,  true },  // SW1
};

const int NUM_BUTTONS = sizeof(config) / sizeof(config[0]);

struct ButtonState {
  bool lastReading = HIGH;
  bool stableState = HIGH;
  bool longPressDone = false;

  unsigned long debounceTime = 0;
  unsigned long pressTime = 0;
  unsigned long repeatTime = 0;
};

ButtonState state[NUM_BUTTONS];

void setup() {

  Serial.begin(9600);

  for (int i = 0; i < NUM_BUTTONS; i++) {
    pinMode(config[i].pin, INPUT_PULLUP);
  }

  Serial.println("Macropad V3 bereit");
}

void loop() {

  unsigned long now = millis();

  for (int i = 0; i < NUM_BUTTONS; i++) {

    bool reading = digitalRead(config[i].pin);

    if (reading != state[i].lastReading)
      state[i].debounceTime = now;

    if ((now - state[i].debounceTime) > DEBOUNCE_DELAY) {

      if (reading != state[i].stableState) {

        state[i].stableState = reading;

        if (reading == LOW) {

          state[i].pressTime = now;
          state[i].repeatTime = now;
          state[i].longPressDone = false;

          if (config[i].sendOnPress)
            Serial.println(config[i].shortCode);

        } else {

          if (!config[i].sendOnPress && !state[i].longPressDone)
            Serial.println(config[i].shortCode);

          state[i].longPressDone = false;
        }
      }
    }

    if (state[i].stableState == LOW) {

      if (config[i].longCode &&
          !state[i].longPressDone &&
          now - state[i].pressTime >= LONG_PRESS_TIME) {

        state[i].longPressDone = true;
        Serial.println(config[i].longCode);
      }

      if (config[i].autoRepeat &&
          now - state[i].pressTime >= HOLD_DELAY &&
          now - state[i].repeatTime >= REPEAT_INTERVAL) {

        Serial.println(config[i].shortCode);
        state[i].repeatTime = now;
      }
    }

    state[i].lastReading = reading;
  }
}