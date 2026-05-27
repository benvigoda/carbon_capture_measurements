#!/usr/bin/env python3
"""
Serial logger for Arduino carbon capture monitor.
Reads CSV lines from the Arduino over USB serial and saves to a timestamped .csv file.

Usage:
    python3 serial_logger.py             # auto-detects Arduino port
    python3 serial_logger.py /dev/cu.usbmodem1234   # specify port manually

Install dependency:
    pip3 install pyserial
"""

import sys
import csv
import os
import glob
import time
from datetime import datetime
import serial

BAUD_RATE = 115200
DATA_DIR  = "data"


def find_arduino_port():
    """Auto-detect the Arduino's USB serial port on macOS."""
    candidates = glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/cu.usbserial*")
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    print("Multiple serial ports found:")
    for i, p in enumerate(candidates):
        print(f"  [{i}] {p}")
    idx = int(input("Select port number: "))
    return candidates[idx]


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else find_arduino_port()
    if not port:
        print("ERROR: No Arduino serial port found. Plug in the Metro and try again.")
        print("       Or run:  python3 serial_logger.py /dev/cu.usbmodemXXXX")
        sys.exit(1)

    os.makedirs(DATA_DIR, exist_ok=True)
    filename = os.path.join(DATA_DIR, f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

    print(f"Connecting to {port} at {BAUD_RATE} baud...")
    try:
        ser = serial.Serial(port, BAUD_RATE, timeout=2)
    except serial.SerialException as e:
        print(f"ERROR: Could not open port: {e}")
        sys.exit(1)

    time.sleep(2)  # let Arduino reset after serial connect
    ser.reset_input_buffer()

    print(f"Logging to: {filename}")
    print("Press Ctrl+C to stop.\n")

    with open(filename, "w", newline="") as f:
        writer = None
        try:
            while True:
                line = ser.readline().decode("utf-8", errors="replace").strip()
                if not line:
                    continue

                # Pass through warnings and comments to console
                if line.startswith("WARN") or line.startswith("#") or line.startswith("ERROR"):
                    print(f"[Arduino] {line}")
                    continue

                # First non-comment line is the CSV header
                if writer is None:
                    if line.startswith("timestamp"):
                        headers = line.split(",") + ["wall_time"]
                        writer = csv.writer(f)
                        writer.writerow(headers)
                        print(",".join(headers))
                    continue

                # Data line -- append wall clock time and write
                wall_time = datetime.now().isoformat(timespec="seconds")
                row = line.split(",") + [wall_time]
                writer.writerow(row)
                f.flush()
                print(line + f",{wall_time}")

        except KeyboardInterrupt:
            print(f"\nStopped. Data saved to {filename}")
        finally:
            ser.close()


if __name__ == "__main__":
    main()
