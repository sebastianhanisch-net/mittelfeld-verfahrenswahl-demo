"""Exakte Kette des zeitstetigen Markov-SIR: Verteilung der Endgröße (eingebettete Kette, Ebene für Ebene).

Modell: gut durchmischt, N Einzelne, Infektionsrate R0·I·S/N, Genesungsrate I (γ = 1), exponentielle Dauer. Auf der Ebene s (Anfällige) ist die nächste Änderung
mit p = R0·s/(R0·s + N) eine Ansteckung, sonst eine Genesung. Zähleinheit der Kette: ein Zustand (s, i), `zustaende(N, I0)`.
Reine Python-Schleife (kein scipy): N = 1000 rund eine Sekunde, wächst mit N²; größere N liegen eingefroren vor (mfv_eingefroren.json).
"""

import math


def endgroesse_verteilung(n: int, r0: float, i0: int) -> list[float]:
    """P[K] = Wahrscheinlichkeit, dass insgesamt K Einzelne (einschließlich der I0 Anfangsbefallenen) befallen werden, K = 0 … N."""
    verteilung = [0.0] * (n + 1)
    f = [0.0] * (n + 3)           # f[i]: Wahrscheinlichkeit, die Ebene s mit i Befallenen zu betreten
    f[i0] = 1.0
    for s in range(n - i0, -1, -1):
        p = r0 * s / (r0 * s + n)
        q = 1.0 - p
        imax = n - s
        pw = 1.0
        ende = 0.0
        for i in range(1, imax + 1):
            pw *= q
            ende += f[i] * pw
        verteilung[n - s] += ende
        if s == 0:
            break
        g = [0.0] * (n + 3)
        h = 0.0
        for j in range(imax + 1, 1, -1):
            h = f[j - 1] + q * h
            g[j] = p * h
        f = g
    return verteilung


def zustaende(n: int, i0: int) -> int:
    """Zahl der durchlaufenen Zustände (s, i) der Kette: Σ über die Ebenen s = N − I0 … 0 von (N − s) (Zähleinheit der exakten Kette)."""
    return sum(n - s for s in range(n - i0 + 1))


def im_ausbruch(verteilung: list[float], n: int, theta: float = 0.10) -> tuple[float, float, float]:
    """(P(Ausbruch), Mittel des Endanteils K/N im Ausbruch, Standardabweichung), Ausbruch = Endgröße K ≥ θ·N (bedingt)."""
    lo = math.ceil(theta * n - 1e-9)
    pa = sum(verteilung[lo:])
    if pa <= 0.0:
        return 0.0, float("nan"), float("nan")
    m = sum(verteilung[k] * k / n for k in range(lo, n + 1)) / pa
    v = sum(verteilung[k] * (k / n - m) ** 2 for k in range(lo, n + 1)) / pa
    return pa, m, math.sqrt(v)


def unbedingtes_mittel(verteilung: list[float], n: int) -> float:
    """Mittel des Endanteils über alle Läufe (auch die ausbleibenden)."""
    return sum(verteilung[k] * k / n for k in range(n + 1))
