"""SIS auf N Einzelnen (Geburts-Sterbe-Kette): erwartete Dauer bis zum Aussterben, quasistationäre Verteilung, Rechengrenze der Einzelnen.

Raten bei i Befallenen: Ansteckung b_i = R0·i·(N − i)/N, Genesung d_i = i (γ = 1). Der Zustand 0 ist absorbierend (das Aussterben).
* `erwartete_dauer`: E[T_i] bis zum Aussterben aus der Rückwärtsrekursion D_N = 1/N, D_i = (1 + b_i·D_{i+1})/i, E[T_i] = Σ_{j ≤ i} D_j (nur positive Terme, keine Subtraktion).
  Wächst exponentiell mit N; über etwa 10^308 wird der Wert `inf` (die Anzeige sagt dann „über 10^300“).
* `quasistationaer`: Verteilung des Zustands unter der Bedingung, dass noch kein Aussterben eintrat (größter Eigenwert der symmetrisierten Rate-Matrix, dicht, N ≤ 640 rund 0,1 s).
* Zähleinheit der Einzelnen: Lauf-Schritte. Ein Lauf bis zum Aussterben kostet E[T]·Λ Schritte (gleichmäßigte Kette, Λ = N·(R0 + 1)²/(4·R0)).
"""

import math

import numpy as np

from mfv_rng import exact_log

N_SCAN_MAX = 400          # n_max sucht N = 6 … 399
LAEUFE_STANDARD = 100     # Zahl der Läufe, mit der die Rechengrenze gerechnet wird


def erwartete_dauer(n: int, r0: float) -> list[float]:
    """E[T_i] für i = 0 … N (Index 0: 0)."""
    b = [r0 * i * (n - i) / n for i in range(n + 1)]
    d = [0.0] * (n + 2)
    d[n] = 1.0 / n
    for i in range(n - 1, 0, -1):
        d[i] = (1.0 + b[i] * d[i + 1]) / i
    et = [0.0] * (n + 1)
    acc = 0.0
    for i in range(1, n + 1):
        acc += d[i]
        et[i] = acc
    return et


def start_zustand(n: int, r0: float) -> int:
    """Start am gerundeten Gleichgewicht, mindestens 1."""
    return max(1, int(round(n * (1.0 - 1.0 / r0))))


def dauer_vom_gleichgewicht(n: int, r0: float) -> float:
    return erwartete_dauer(n, r0)[start_zustand(n, r0)]


def quasistationaer(n: int, r0: float):
    """(ν über i = 1 … N, Mittelwert E[x] = Σ ν_i·i/N) der quasistationären Verteilung."""
    i = np.arange(1, n + 1, dtype=float)
    b = r0 * i * (n - i) / n
    d = i
    diag = -(b + d)
    off = np.sqrt(b[:-1] * d[1:])
    s = np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)
    w, v = np.linalg.eigh(s)
    vec = v[:, int(np.argmax(w))]
    logpi = np.zeros(n)
    for k in range(1, n):
        logpi[k] = logpi[k - 1] + exact_log(float(b[k - 1])) - exact_log(float(d[k]))
    nu = np.abs(vec) * np.exp(0.5 * (logpi - logpi.max()))
    nu = nu / nu.sum()
    return nu, float(np.sum(nu * i) / n)


def lauf_schritte(n: int, r0: float) -> float:
    """Lauf-Schritte eines Laufs bis zum Aussterben (Start am gerundeten Gleichgewicht)."""
    return dauer_vom_gleichgewicht(n, r0) * n * (r0 + 1.0) ** 2 / (4.0 * r0)


def n_max(r0: float, budget: float, laeufe: int = LAEUFE_STANDARD) -> int:
    """Größtes N (aus 6 … 399), bei dem `laeufe` Läufe bis zum Aussterben höchstens `budget` Lauf-Schritte kosten (0, wenn schon N = 6 zu teuer ist)."""
    best = 0
    for n in range(6, N_SCAN_MAX):
        s = lauf_schritte(n, r0)
        if math.isfinite(s) and laeufe * s <= budget:
            best = n
    return best
