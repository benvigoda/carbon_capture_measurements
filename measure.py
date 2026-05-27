#!/usr/bin/env python3
"""
Carbon capture reaction monitor.
Reads temperature (thermistor via ADS1115 A0) and pH (analog sensor via ADS1115 A1)
once per minute and logs to a timestamped CSV file.

Wiring:
  ADS1115 VDD  -> Pi 3.3V
  ADS1115 GND  -> Pi GND
  ADS1115 SCL  -> Pi GPIO3 (pin 5)
  ADS1115 SDA  -> Pi GPIO2 (pin 3)
  ADS1115 ADDR -> Pi GND   (I2C address 0x48)

  A0: voltage divider -- 3.3V -> [10k precision resistor] -> A0 -> [10k NTC thermistor] -> GND
  A1: pH sensor analog output
"""

import time
import csv
import os
from datetime import datetime

import board
import busio
import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn

from thermistor import voltage_to_celsius, celsius_to_fahrenheit
from ph_sensor import voltage_to_ph

# --- Configuration ---
INTERVAL_SECONDS = 30   # measurement interval
V_SUPPLY = 3.3          # supply voltage to the voltage divider
DATA_DIR = "data"

# ADS1115 gain setting. GAIN_1 = +/-4.096V range, which covers 0-3.3V safely.
# See adafruit_ads1x15.ads1x15 for other options (2/3, 1, 2, 4, 8, 16)
ADC_GAIN = 1

# Averaging: take this many rapid samples and average them each measurement cycle.
# More samples = less noise. 50 samples takes ~0.5 seconds, negligible vs 60s interval.
NUM_SAMPLES = 50

# Set to False if pH sensor is not yet connected
PH_ENABLED = False

# Plausible temperature range for your experiment (Fahrenheit).
# Readings outside this range trigger a warning -- likely a wiring problem.
TEMP_MIN_F = 32.0
TEMP_MAX_F = 120.0


def setup_adc():
    i2c = busio.I2C(board.SCL, board.SDA)
    ads = ADS.ADS1115(i2c)
    ads.gain = ADC_GAIN
    ch_temp = AnalogIn(ads, ADS.P0)
    ch_ph   = AnalogIn(ads, ADS.P1) if PH_ENABLED else None
    return ch_temp, ch_ph


def read_sensors(ch_temp, ch_ph):
    temps_v = []
    ph_v    = []
    for _ in range(NUM_SAMPLES):
        temps_v.append(ch_temp.voltage)
        if ch_ph is not None:
            ph_v.append(ch_ph.voltage)
        time.sleep(0.01)
    v_temp = sum(temps_v) / NUM_SAMPLES
    temp_c = voltage_to_celsius(v_temp, V_SUPPLY)
    temp_f = celsius_to_fahrenheit(temp_c)
    if ch_ph is not None:
        v_ph = sum(ph_v) / NUM_SAMPLES
        ph   = voltage_to_ph(v_ph)
    else:
        v_ph = None
        ph   = None
    return temp_c, temp_f, ph, v_temp, v_ph


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    filename = os.path.join(DATA_DIR, f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

    ch_temp, ch_ph = setup_adc()

    print(f"Logging to: {filename}")
    print(f"Interval:   {INTERVAL_SECONDS}s  |  Samples: {NUM_SAMPLES}  |  pH: {'enabled' if PH_ENABLED else 'disabled'}")
    print(f"Press Ctrl+C to stop.\n")
    print(f"{'Time':<25} {'Elapsed(min)':>12} {'Temp(F)':>10} {'Temp(C)':>10} {'pH':>8}")
    print("-" * 70)

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "elapsed_min", "temp_f", "temp_c", "ph", "v_temp", "v_ph"])

        start = time.monotonic()
        next_reading = start
        try:
            while True:
                now = datetime.now().isoformat(timespec="seconds")
                elapsed_min = (time.monotonic() - start) / 60.0

                try:
                    temp_c, temp_f, ph, v_temp, v_ph = read_sensors(ch_temp, ch_ph)
                    if not (TEMP_MIN_F <= temp_f <= TEMP_MAX_F):
                        print(f"[WARN] Temperature {temp_f:.3f}°F is outside expected range "
                              f"({TEMP_MIN_F}–{TEMP_MAX_F}°F) -- check wiring")
                    ph_str  = f"{ph:.2f}"   if ph   is not None else ""
                    vph_str = f"{v_ph:.5f}" if v_ph is not None else ""
                    writer.writerow([now, f"{elapsed_min:.3f}", f"{temp_f:.3f}", f"{temp_c:.3f}",
                                     ph_str, f"{v_temp:.5f}", vph_str])
                    f.flush()
                    print(f"{now:<25} {elapsed_min:>12.2f} {temp_f:>10.3f} {temp_c:>10.3f} {ph_str:>8}")
                except ValueError as e:
                    print(f"[WARN] Sensor read error: {e}")

                next_reading += INTERVAL_SECONDS
                sleep_for = next_reading - time.monotonic()
                if sleep_for > 0:
                    time.sleep(sleep_for)

        except KeyboardInterrupt:
            print(f"\nStopped. Data saved to {filename}")


if __name__ == "__main__":
    main()
