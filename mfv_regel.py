"""Die Zahlenregeln des Wegweisers: wann genügt die Gleichung, wann braucht es die Einzelnen? (Mittel im Ausbruch, Ausbleiben, SIS im stabilen Zustand.)

Diese Datei ist die Regel selbst und wird unverändert gegen eine Prüfsumme gehalten (`mfv_regel.sha256`, Test `test_regelprobe.py`): die Zahlen unten sind festgelegt, BEVOR die
neuen Zellen der Regelprobe gerechnet wurden. Jede spätere Änderung dieser Datei heißt „v2, nachträglich“ und gehört in die README und das Bauprotokoll.
Ohne Streamlit, ohne Zufall, ohne Bibliothek außer `math`. Alle Toleranzen τ sind absolut (Fehler des Mittelwerts als Anteil von N, bzw. der Wahrscheinlichkeit).

Bedeutung: `N·τ ≥ C(R0)` heißt N ≥ C(R0)/τ. Der Fehler der Gleichung fällt bei den gemessenen Zellen wie 1/N (N·|Fehler| bleibt unter C); C ist die aufgerundete Obergrenze
der gemessenen N·|Fehler| über das Raster R0 = 1,5 bis 5, I0 = 1 bis 5, N = 100 bis 3000 (zehn N), mit 13,2 % bis 37,1 % Reserve (Docstring am 2026-12-20 nach der
Aussagenprüfung korrigiert: vorher stand das Plan-Raster R0 bis 8, N bis 4000 und 13 bis 33 %; Regelcode unverändert). Eine R0 zwischen zwei Zeilen bekommt die Zeile der nächstkleineren.
"""

import math

# ---- Mittel der Endgröße im Ausbruch (R1) und Ausbleiben des Ausbruchs (R2): gut durchmischt, exponentielle Dauer, Gleichung mit i0 = I0/N ---------------
C_END = {1.5: 14.0, 2.0: 6.0, 3.0: 1.2, 5.0: 0.2}      # N·|Fehler des bedingten Mittels|
C_Q = {1.5: 15.0, 2.0: 3.5, 3.0: 1.0, 5.0: 0.4}        # N·|P(Ausbleiben) − (1/R0)^I0|
R0_MIN = 1.5      # darunter kein fester Faktor: keine Aussage
I0_MAX = 5        # mehr Anfangsbefallene sind nicht gemessen: keine Aussage
N_MIN = 100       # darunter wächst N·|Fehler| weiter: keine Aussage
THETA = 0.10      # Ausbruch = Endgröße ≥ 10 % von N; andere Definitionen gehören nicht zur Regel

# ---- Konstanten der ersten Fassung (nur noch Gegenfälle: sie sagten dort „genügt“, und die Gleichung lag trotzdem daneben) ------------------------------------
C_END_ALT = {1.5: 13.0, 2.0: 5.0, 3.0: 1.0, 5.0: 0.2}
C_Q_ALT = {1.5: 13.0, 2.0: 2.5, 3.0: 1.0, 5.0: 0.4}

# ---- SIS im stabilen Zustand (R7): quasistationärer Mittelwert, bedingt auf Nicht-Aussterben ---------------------------------------------------------------
F_SIS = 1.5       # Faustregel-Faktor: N ≥ F/((R0 − 1)·τ) bzw. N ≥ F·√(R0(R0 + 1)/((R0 − 1)³·τ))
N_SIS_MIN = 20    # darunter und unter R0 = 1,5 keine Aussage


def zeile(tabelle: dict, r0: float) -> float:
    """Die Zeile der Tabelle für R0: die nächstkleinere Stützstelle (R0 ≥ 1,5 vorausgesetzt)."""
    ks = [k for k in sorted(tabelle) if k <= r0 + 1e-9]
    return ks[-1]


def regel_endgroesse(n: int, r0: float, i0: int, tau: float, c: dict | None = None) -> str:
    """R1: „genuegt“, „nicht“ oder „keine Aussage“ für das Mittel der Endgröße im Ausbruch. `c` = die erste Fassung (ohne Untergrenze N_MIN) für den Gegenfall-Test."""
    if r0 < R0_MIN or i0 > I0_MAX or (c is None and n < N_MIN):
        return "keine Aussage"
    tabelle = c or C_END
    return "genuegt" if n * tau >= tabelle[zeile(tabelle, r0)] - 1e-9 else "nicht"


def regel_ausbleiben(n: int, r0: float, i0: int, tau: float, c: dict | None = None) -> str:
    """R2: dasselbe für die Wahrscheinlichkeit, dass der Ausbruch ausbleibt, gegen (1/R0)^I0."""
    if r0 < R0_MIN or i0 > I0_MAX or (c is None and n < N_MIN):
        return "keine Aussage"
    tabelle = c or C_Q
    return "genuegt" if n * tau >= tabelle[zeile(tabelle, r0)] - 1e-9 else "nicht"


def regel_sis(n: int, r0: float, tau: float, f: float = F_SIS, r0min: float = R0_MIN, nmin: int = N_SIS_MIN) -> tuple[str, str]:
    """R7: (Urteil Gleichung, Urteil 1. Ordnung) für den quasistationären Mittelwert; f = 1, r0min = 1, nmin = 0 ist die erste Fassung (Gegenfälle)."""
    if r0 < r0min or n < nmin:
        return "keine Aussage", "keine Aussage"
    gl = n >= f / ((r0 - 1.0) * tau) - 1e-9
    k1 = n >= f * math.sqrt(r0 * (r0 + 1.0) / ((r0 - 1.0) ** 3 * tau)) - 1e-9
    return ("genuegt" if gl else "nicht"), ("genuegt" if k1 else "nicht")


def n_noetig_endgroesse(r0: float, tau: float) -> float:
    return C_END[zeile(C_END, max(r0, R0_MIN))] / tau


def n_noetig_ausbleiben(r0: float, tau: float) -> float:
    return C_Q[zeile(C_Q, max(r0, R0_MIN))] / tau


def n_noetig_sis_gleichung(r0: float, tau: float, f: float = F_SIS) -> float:
    return f / ((r0 - 1.0) * tau)


def n_noetig_sis_erste_ordnung(r0: float, tau: float, f: float = F_SIS) -> float:
    return f * math.sqrt(r0 * (r0 + 1.0) / ((r0 - 1.0) ** 3 * tau))
