import math

# --- Thermistor constants ---
# Update BETA from your thermistor's datasheet (common range: 3380-4050)
R_NOMINAL = 10000    # resistance at T_NOMINAL (Ohms)
T_NOMINAL = 25.0     # nominal temperature (Celsius)
BETA      = 3950     # Beta coefficient -- VERIFY with your datasheet
R_SERIES  = 10000    # your precision reference resistor (measure actual value with multimeter for best accuracy)


def voltage_to_celsius(v_out, v_supply=3.3):
    """Convert thermistor voltage divider output to Celsius using Beta equation."""
    if v_out <= 0 or v_out >= v_supply:
        raise ValueError(f"v_out={v_out} out of range (0, {v_supply})")
    r_thermistor = R_SERIES * (v_supply / v_out - 1)
    temp_k = 1.0 / (
        (1.0 / (T_NOMINAL + 273.15)) +
        (1.0 / BETA) * math.log(r_thermistor / R_NOMINAL)
    )
    return temp_k - 273.15


def celsius_to_fahrenheit(c):
    return c * 9.0 / 5.0 + 32.0
