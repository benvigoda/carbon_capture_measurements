/*
 * Carbon Capture Reaction Monitor
 * Adafruit Metro (Arduino-compatible) + ADS1115 16-bit ADC
 *
 * Reads temperature from a 10k NTC thermistor (Adafruit 372) via ADS1115,
 * averages 50 samples per reading, and outputs CSV lines over USB Serial.
 * Run serial_logger.py on your Mac to save the data to a .csv file.
 *
 * Required library (install via Arduino Library Manager):
 *   Adafruit ADS1X15  (search "ADS1X15" by Adafruit)
 *
 * Wiring:
 *   ADS1115 VDD  -> Metro 3.3V
 *   ADS1115 GND  -> Metro GND
 *   ADS1115 SCL  -> Metro SCL pin
 *   ADS1115 SDA  -> Metro SDA pin
 *   ADS1115 ADDR -> Metro GND  (I2C address 0x48)
 *
 *   A0: voltage divider -- 3.3V -> [10k 0.1% resistor] -> A0 -> [10k NTC thermistor] -> GND
 */

#include <Wire.h>
#include <Adafruit_ADS1X15.h>

// --- Configuration ---
#define INTERVAL_MS     30000   // measurement interval in milliseconds (30 seconds)
#define NUM_SAMPLES     50      // samples to average per reading
#define SAMPLE_DELAY_MS 10      // delay between samples (ms)
#define V_SUPPLY        3.3f    // supply voltage to voltage divider

// Thermistor constants (Adafruit 372, 3950 NTC)
#define R_NOMINAL   10000.0f    // resistance at T_NOMINAL (Ohms)
#define T_NOMINAL   25.0f       // nominal temperature (Celsius)
#define BETA        3950.0f     // Beta coefficient
#define R_SERIES    10000.0f    // precision reference resistor (Ohms)

// Plausible temperature range -- prints warning if outside this
#define TEMP_MIN_F  32.0f
#define TEMP_MAX_F  120.0f

// ADS1115 gain: GAIN_ONE = +/-4.096V range, LSB = 0.125mV
// Covers 0-3.3V safely. Do not increase gain or 3.3V readings will clip.
#define ADC_GAIN    GAIN_ONE

Adafruit_ADS1115 ads;
unsigned long nextReading = 0;
unsigned long startMs     = 0;

// Convert ADS1115 raw count to voltage
float countToVoltage(int16_t raw) {
    // GAIN_ONE: 0.125 mV per LSB
    return raw * 0.0001250f;
}

// Convert thermistor voltage divider output to Celsius (Beta equation)
float voltageToCelsius(float v_out) {
    if (v_out <= 0.0f || v_out >= V_SUPPLY) return NAN;
    float r_therm = R_SERIES * (V_SUPPLY / v_out - 1.0f);
    float temp_k  = 1.0f / (
        (1.0f / (T_NOMINAL + 273.15f)) +
        (1.0f / BETA) * log(r_therm / R_NOMINAL)
    );
    return temp_k - 273.15f;
}

float celsiusToFahrenheit(float c) {
    return c * 9.0f / 5.0f + 32.0f;
}

void setup() {
    Serial.begin(115200);
    while (!Serial) {}   // wait for USB serial on Metro M0/M4

    if (!ads.begin()) {
        Serial.println("ERROR: ADS1115 not found. Check wiring and I2C address.");
        while (1) {}
    }
    ads.setGain(ADC_GAIN);

    // Print CSV header
    Serial.println("timestamp_ms,elapsed_min,temp_f,temp_c,v_temp");
    Serial.println("# Starting measurement. Interval: " + String(INTERVAL_MS / 1000) +
                   "s, Samples: " + String(NUM_SAMPLES));

    startMs     = millis();
    nextReading = startMs;
}

void loop() {
    unsigned long now = millis();

    if (now < nextReading) return;   // not time yet
    nextReading += INTERVAL_MS;

    // Take NUM_SAMPLES readings and average
    float v_sum = 0.0f;
    for (int i = 0; i < NUM_SAMPLES; i++) {
        int16_t raw = ads.readADC_SingleEnded(0);  // channel A0
        v_sum += countToVoltage(raw);
        delay(SAMPLE_DELAY_MS);
    }
    float v_temp  = v_sum / NUM_SAMPLES;
    float temp_c  = voltageToCelsius(v_temp);
    float temp_f  = celsiusToFahrenheit(temp_c);
    float elapsed = (now - startMs) / 60000.0f;

    if (isnan(temp_c)) {
        Serial.println("WARN: Invalid temperature reading -- check thermistor wiring");
        return;
    }

    if (temp_f < TEMP_MIN_F || temp_f > TEMP_MAX_F) {
        Serial.println("WARN: Temperature " + String(temp_f, 3) +
                       "F outside expected range (" +
                       String(TEMP_MIN_F) + "-" + String(TEMP_MAX_F) + "F)");
    }

    // Output CSV line: timestamp_ms, elapsed_min, temp_f, temp_c, v_temp
    Serial.print(now);         Serial.print(",");
    Serial.print(elapsed, 3);  Serial.print(",");
    Serial.print(temp_f, 3);   Serial.print(",");
    Serial.print(temp_c, 3);   Serial.print(",");
    Serial.println(v_temp, 5);
}
