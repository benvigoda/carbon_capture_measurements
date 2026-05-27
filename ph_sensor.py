# pH sensor calibration using two-point linear fit.
#
# How to calibrate:
#   1. Place pH probe in pH 7.0 buffer solution, wait 2 min, record voltage -> set PH7_VOLTAGE
#   2. Place pH probe in pH 4.0 buffer solution, wait 2 min, record voltage -> set PH4_VOLTAGE
#   3. Update the two constants below and re-run.
#
# Typical values for DFRobot / PH4502C style modules:
#   pH 7 ~ 2.52V,  pH 4 ~ 3.05V  (varies by module -- YOU MUST CALIBRATE)

PH7_VOLTAGE = 2.52   # voltage when probe is in pH 7.0 buffer
PH4_VOLTAGE = 3.05   # voltage when probe is in pH 4.0 buffer


def voltage_to_ph(v):
    """Convert analog pH probe voltage to pH using two-point linear calibration."""
    slope = (7.0 - 4.0) / (PH7_VOLTAGE - PH4_VOLTAGE)
    return 7.0 + slope * (PH7_VOLTAGE - v)
