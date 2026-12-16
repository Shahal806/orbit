"""Unit conversion using decimal coefficients and exact ratios where possible."""

from decimal import Decimal as D

from .maths import number

# Factors are strings so conversions never start with a binary float.
FACTORS = {
    "Length": {
        "m": "1",
        "km": "1000",
        "cm": ".01",
        "mm": ".001",
        "µm": ".000001",
        "mi": "1609.344",
        "yd": ".9144",
        "ft": ".3048",
        "in": ".0254",
        "nmi": "1852",
    },
    "Mass": {
        "kg": "1",
        "g": ".001",
        "mg": ".000001",
        "t": "1000",
        "lb": ".45359237",
        "oz": ".028349523125",
        "oz t": ".0311034768",
    },
    "Temperature": {"°C": "1", "°F": "1", "K": "1"},
    "Volume": {
        "L": "1",
        "mL": ".001",
        "m³": "1000",
        "US gal": "3.785411784",
        "UK gal": "4.54609",
        "US cup": ".2365882365",
        "US fl oz": ".0295735295625",
    },
    "Area": {
        "m²": "1",
        "ft²": ".09290304",
        "ha": "10000",
        "acre": "4046.8564224",
        "km²": "1000000",
        "mi²": "2589988.110336",
        "cm²": "0.0001",
    },
    "Speed": {"km/h": "1", "mph": "1.609344", "m/s": "3.6", "kn": "1.852"},
    "Duration": {
        "hours": "3600",
        "minutes": "60",
        "seconds": "1",
        "days": "86400",
        "weeks": "604800",
        "ms": "0.001",
    },
    "Energy": {"J": "1", "kJ": "1000", "Wh": "3600", "kWh": "3600000", "kcal": "4184"},
    "Power": {"W": "1", "kW": "1000", "MW": "1000000", "hp": "745.69987158227022"},
    "Pressure": {"Pa": "1", "bar": "100000", "kPa": "1000", "atm": "101325", "psi": "6894.757293168"},
    "Data": {
        "MB": "1000000",
        "MiB": "1048576",
        "bit": ".125",
        "B": "1",
        "kB": "1000",
        "KiB": "1024",
        "GB": "1000000000",
        "GiB": "1073741824",
        "TB": "1000000000000",
        "TiB": "1099511627776",
    },
}


def convert(kind: str, value, source: str, target: str) -> D:
    x = number(value)
    f = FACTORS[kind]
    if source not in f or target not in f:
        raise ValueError("Select two units in the same category.")
    if source == target:
        return x
    if kind == "Temperature":
        if source == "°F":
            x = (x - 32) * 5 / 9
        if source == "K":
            x -= D("273.15")
        if target == "°F":
            return x * 9 / 5 + 32
        if target == "K":
            return x + D("273.15")
        return x
    return x * D(f[source]) / D(f[target])
