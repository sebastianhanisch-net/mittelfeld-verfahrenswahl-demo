"""Die Gleichungen für den Mittelwert („Mittelfeld“): Endgröße, Ausbleiben, SIS-Gleichgewicht mit 1/N-Korrektur, Netze, Räuber-Beute.

Alles ohne Zufall und ohne Bibliothek außer `math` und `numpy`. Konvention (gilt in der ganzen Demo): zeitstetig, Genesungsrate 1, Ansteckungsrate β je Kante,
T = β/(β + 1) die Übertragungswahrscheinlichkeit je Kante; im gut durchmischten Verbund R0 = β·⟨k⟩, auf einem Zufallsnetz G(n,p) R0 = ⟨k⟩·T.
"""

import math

import numpy as np


def endgroesse(r0: float, i0_anteil: float = 0.0, iterationen: bool = False):
    """Endgröße z (Anteil, einschließlich der anfangs Befallenen) aus z = 1 − (1 − i0)·exp(−R0·z), positive Wurzel, durch Fixpunktiteration.

    `i0_anteil` = I0/N gehört zur Gleichung: ohne ihn ändern sich Wurzel und die Konstanten der Regel (R0 = 1,5, I0 = 5, N = 300: N·|Fehler| 6,75 gegen 12,06).
    Mit `iterationen=True` kommt (z, Zahl der Iterationen) zurück (Kostenzähler der Gleichung)."""
    z = 1.0
    zaehler = 0
    for _ in range(200000):
        zn = 1.0 - (1.0 - i0_anteil) * math.exp(-r0 * z)
        zaehler += 1
        if abs(zn - z) < 1e-15:
            z = zn
            break
        z = zn
    return (z, zaehler) if iterationen else z


def ausbleiben_verzweigung(r0: float, i0: int) -> float:
    """Wahrscheinlichkeit, dass der Ausbruch ausbleibt, bei exponentieller Dauer und großem N: (1/R0)^I0 (Verzweigungsnäherung)."""
    return min(1.0, r0 ** (-i0))


def ausbleiben_feste_dauer(r0: float, i0: int) -> float:
    """Dasselbe bei fester Dauer: Poisson-Nachkommen, q = exp(R0·(q − 1)), Ausbleiben q^I0."""
    q = 0.0
    for _ in range(200000):
        qn = math.exp(r0 * (q - 1.0))
        if abs(qn - q) < 1e-15:
            q = qn
            break
        q = qn
    return q ** i0


def sis_gleichgewicht(r0: float) -> float:
    """x* = 1 − 1/R0 (0 für R0 ≤ 1)."""
    return max(0.0, 1.0 - 1.0 / r0)


def sis_erste_ordnung(n: int, r0: float) -> float:
    """x* + c/N mit c = −1/(R0 − 1)."""
    return sis_gleichgewicht(r0) - 1.0 / ((r0 - 1.0) * n)


def sis_zweite_ordnung(n: int, r0: float) -> float:
    """x* + c/N + d/N² mit d = −R0(R0 + 1)/(R0 − 1)³."""
    return sis_erste_ordnung(n, r0) - r0 * (r0 + 1.0) / (r0 - 1.0) ** 3 / n ** 2


def uebertragung(beta: float) -> float:
    """T = β/(β + γ) mit γ = 1."""
    return beta / (beta + 1.0)


def r0_zufallsnetz(grad: float, beta: float) -> float:
    """G(n,p): R0 = ⟨k⟩·T (nicht die Standardgleichung β·⟨k⟩)."""
    return grad * uebertragung(beta)


def perkolation_poisson(c: float, t: float, rho: float) -> float:
    """Endgröße auf G(n,p) (Poisson-Grad c) bei Übertragungswahrscheinlichkeit t und Anfangsanteil rho (Fixpunkt der Perkolationsformel)."""
    v = 1.0
    for _ in range(500000):
        vn = 1.0 - t + t * (1.0 - rho) * math.exp(c * (v - 1.0))
        if abs(vn - v) < 1e-16:
            v = vn
            break
        v = vn
    return 1.0 - (1.0 - rho) * math.exp(c * (v - 1.0))


def perkolation_regulaer(k: int, t: float, rho: float) -> float:
    """Dasselbe auf dem zufällig regulären Netz vom Grad k."""
    v = 1.0
    for _ in range(500000):
        vn = 1.0 - t + t * (1.0 - rho) * v ** (k - 1)
        if abs(vn - v) < 1e-16:
            v = vn
            break
        v = vn
    return 1.0 - (1.0 - rho) * v ** k


def raeuber_beute_satz1(a: float = 1.0, kap: float = 2.0, c: float = 1.0, m: float = 0.5):
    """Gleichgewicht, Eigenwerte und Periode der gedämpften Schwingung der Räuber-Beute-Gleichung (Satz 1 der Quasizyklen-Demo: a = 1, κ = 2, c = 1, m = 0,5).

    Rückgabe (x*, y*, Realteil, Imaginärteil, Periode 2π/Imaginärteil)."""
    xs = m / c
    ys = a * (1.0 - xs / kap) / c
    jac = np.array([[a - 2 * a * xs / kap - c * ys, -c * xs], [c * ys, c * xs - m]])
    ew = np.linalg.eigvals(jac)
    ew = ew[np.argmax(ew.imag)]
    return xs, ys, float(ew.real), float(ew.imag), 2.0 * math.pi / float(ew.imag)
