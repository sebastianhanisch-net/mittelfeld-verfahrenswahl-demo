"""Zahlen im deutschen Format (Dezimalkomma, Tausenderpunkt) für App, PDF und Texte."""

import math


def zahl(x: float, stellen: int = 3) -> str:
    """Feste Nachkommastellen mit Dezimalkomma; nan und inf als Wort."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "nicht definiert"
    if math.isinf(x):
        return "über 10^300" if x > 0 else "−∞"
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def gerundet(x: float, stellen: int = 3) -> str:
    """Wie `zahl`, aber mit gültigen Stellen (g-Format) und Dezimalkomma."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "nicht definiert"
    if math.isinf(x):
        return "über 10^300" if x > 0 else "−∞"
    return f"{x:.{stellen}g}".replace(".", ",").replace("-", "−")


def ganz(x: float) -> str:
    """Ganze Zahl mit Tausenderpunkt; große Werte in Zehnerpotenz."""
    if isinstance(x, float) and math.isinf(x):
        return "über 10^300"
    x = float(x)
    if abs(x) >= 1e10:
        mant, ex = f"{x:.2e}".split("e")
        sup = str(int(ex)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
        return f"{mant.replace('.', ',')}·10{sup}"
    return f"{int(round(x)):,}".replace(",", ".")


def prozent(x: float, stellen: int = 2) -> str:
    return zahl(100.0 * x, stellen) + " %"
