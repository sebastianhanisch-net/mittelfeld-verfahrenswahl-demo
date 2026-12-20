"""Die Einzelnen: exakte Simulation (Ereignisliste) des Markov-SIR aus `mfv_sir.py`, viele Läufe zugleich mit numpy.

Zufallsquelle: SplitMix64 zählerbasiert. Der k-te Aufruf von `SplitMix64(seed).random()` (k ab 1, siehe mfv_rng.py) ist `gleichverteilt(seed, k)`, bitgleich (auf Windows getestet, dieselben Tests laufen in der Linux-CI).
Lauf a bekommt die Zähler a·STRIDE + 1, a·STRIDE + 2, …: die Zufallszahlen eines Laufs hängen nicht davon ab, wie viele andere Läufe mitrechnen.
Der Ereignistyp wird ohne Logarithmus entschieden (u·(x + 1) < x mit x = R0·S/N): die Endgrößen sind bitgleich (auf Windows getestet, dieselben Tests laufen in der Linux-CI).
Zähleinheit: ein Ereignis (Ansteckung oder Genesung) je Schleifenschritt und Lauf.
"""

import numpy as np

MASK = (1 << 64) - 1
STRIDE = 1 << 22        # Zähler je Lauf (höchstens 2·N Ereignisse bei N ≤ 10^6)

_GOLD = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def _mix64(z):
    z = np.asarray(z, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = (z ^ (z >> np.uint64(30))) * _M1
        z = (z ^ (z >> np.uint64(27))) * _M2
        return z ^ (z >> np.uint64(31))


def gleichverteilt(seed: int, zaehler):
    """Gleichverteilt in [0, 1) mit 53 Bit; `zaehler` ganzzahlig ab 1."""
    c = np.asarray(zaehler, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = np.uint64(int(seed) & MASK) + c * _GOLD
    return (_mix64(z) >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def endgroessen(seed: int, n: int, r0: float, i0: int, laeufe: int):
    """`laeufe` Läufe zugleich; gibt (Endgröße je Lauf, Zahl der Ereignisse je Lauf) als ganzzahlige Felder."""
    final = np.zeros(laeufe, dtype=np.int64)
    nev = np.zeros(laeufe, dtype=np.int64)
    a = np.arange(laeufe, dtype=np.int64)
    s = np.full(laeufe, n - i0, dtype=np.int64)
    i = np.full(laeufe, i0, dtype=np.int64)
    k = 0
    while a.size:
        k += 1
        u = gleichverteilt(seed, a.astype(np.uint64) * np.uint64(STRIDE) + np.uint64(k))
        x = r0 * s / n
        inf = (u * (x + 1.0) < x).astype(np.int64)
        s = s - inf
        i = i + 2 * inf - 1
        fertig = i == 0
        if fertig.any():
            ad = a[fertig]
            final[ad] = (n - s)[fertig]
            nev[ad] = k
            keep = ~fertig
            a, s, i = a[keep], s[keep], i[keep]
    return final, nev


def auswertung(final, n: int, theta: float = 0.10):
    """(Anteil Ausbrüche, Mittel des Endanteils im Ausbruch, Standardfehler dieses Mittels, unbedingtes Mittel, Standardfehler des unbedingten Mittels)."""
    anteil = np.asarray(final, dtype=float) / n
    aus = anteil >= theta - 1e-12
    pa = float(aus.mean())
    unb = float(anteil.mean())
    se_unb = float(anteil.std(ddof=1) / np.sqrt(len(anteil))) if len(anteil) > 1 else float("nan")
    if aus.sum() >= 2:
        m = float(anteil[aus].mean())
        se = float(anteil[aus].std(ddof=1) / np.sqrt(aus.sum()))
    elif aus.sum() == 1:
        m, se = float(anteil[aus][0]), float("nan")
    else:
        m, se = float("nan"), float("nan")
    return pa, m, se, unb, se_unb
