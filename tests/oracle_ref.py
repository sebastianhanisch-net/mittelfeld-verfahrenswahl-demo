"""Zweite Rechenwege für die Orakel-Tests: sie benutzen keine Zeile aus den Kernmodulen der Demo.

* `bruch_verteilung`: Endgrößenverteilung des Markov-SIR in exakten Brüchen über die Rekursion auf (s, i) (statt ebenenweise mit Gleitkomma).
* `lfilter_verteilung`: dieselbe Verteilung ebenenweise mit scipy.signal.lfilter (statt der Python-Schleife); nur mit scipy.
* `sis_dauer_linear`: erwartete Dauer bis zum Aussterben aus dem dichten linearen Gleichungssystem (statt der Rückwärtsrekursion).
* `sis_qsd_dicht`: quasistationäre Verteilung aus dem größten Eigenwert der NICHT symmetrisierten Rate-Matrix (statt der symmetrisierten Form).
* `einzellauf`: ein einzelner Lauf der Ereignisliste mit dem Skalar-Generator SplitMix64 (statt der Feldversion).
"""

import math
from fractions import Fraction
from functools import lru_cache

import numpy as np

from mfv_rng import SplitMix64


@lru_cache(maxsize=None)
def _rek(s, i, n, r0):
    """Verteilung der Zahl der noch Anzusteckenden ab dem Zustand (s Anfällige, i Befallene) als Tupel über k = 0 … n."""
    if i == 0:
        return (Fraction(1),) + (Fraction(0),) * n
    p = r0 * s / (r0 * s + n) if s > 0 else Fraction(0)
    res = [Fraction(0)] * (n + 1)
    if s > 0:
        a = _rek(s - 1, i + 1, n, r0)
        for k in range(n):
            res[k + 1] += p * a[k]
    b = _rek(s, i - 1, n, r0)
    for k in range(n + 1):
        res[k] += (1 - p) * b[k]
    return tuple(res)


def bruch_verteilung(n, r0, i0):
    """P[K] als Brüche (r0 muss ein Fraction sein)."""
    r = _rek(n - i0, i0, n, r0)
    return [r[k - i0] if k >= i0 else Fraction(0) for k in range(n + 1)]


def lfilter_verteilung(n, r0, i0):
    from scipy.signal import lfilter
    p_end = np.zeros(n + 1)
    m_prev = None
    s0 = n - i0
    for s in range(s0, -1, -1):
        a = np.zeros(n + 2)
        if s == s0:
            a[i0] += 1.0
        else:
            sp = s + 1
            p_prev = (r0 * sp / n) / (r0 * sp / n + 1.0)
            a[1:] += p_prev * m_prev[:-1]
        q = 1.0 - (r0 * s / n) / (r0 * s / n + 1.0)
        yr = lfilter([1.0], [1.0, -q], a[::-1])
        m = yr[::-1].copy()
        p_end[n - s] += q * m[1]
        m[0] = 0.0
        m_prev = m
    return p_end


def sis_matrix(n, r0):
    q = np.zeros((n, n))
    for i in range(1, n + 1):
        b = r0 * i * (n - i) / n
        d = float(i)
        q[i - 1, i - 1] = -(b + d)
        if i < n:
            q[i - 1, i] = b
        if i >= 2:
            q[i - 1, i - 2] = d
    return q


def sis_dauer_linear(n, r0):
    """E[T_i], i = 1 … N, aus (−Q)·τ = 1."""
    return np.linalg.solve(-sis_matrix(n, r0), np.ones(n))


def sis_qsd_dicht(n, r0):
    w, v = np.linalg.eig(sis_matrix(n, r0).T)
    k = int(np.argmax(w.real))
    nu = np.abs(v[:, k].real)
    return nu / nu.sum(), -float(w[k].real)


def einzellauf(seed, lauf, n, r0, i0, stride):
    """Ein Lauf mit dem Skalar-Generator: der Zähler k des Laufs a ist der (a·stride + k)-te Aufruf (Zustand = seed + (a·stride)·Goldkonstante)."""
    g = SplitMix64((seed + lauf * stride * 0x9E3779B97F4A7C15) & ((1 << 64) - 1))
    s, i, ereignisse = n - i0, i0, 0
    while i > 0:
        u = g.random()
        ereignisse += 1
        x = r0 * s / n
        if u * (x + 1.0) < x:
            s -= 1
            i += 1
        else:
            i -= 1
    return n - s, ereignisse


def paar_ode(k, beta, rho, dt=0.005, t_end=120.0):
    """Paarnäherung auf dem zufällig regulären Netz (Runge-Kutta 4. Ordnung): Endgröße 1 − S."""
    c = (k - 1.0) / k
    state = (1.0 - rho, rho, k * (1.0 - rho) ** 2, k * (1.0 - rho) * rho)

    def f(S, I, pSS, pSI):
        return (-beta * pSI, beta * pSI - I, -2.0 * beta * c * pSS * pSI / S, beta * c * (pSS - pSI) * pSI / S - (beta + 1.0) * pSI)

    for _ in range(int(t_end / dt)):
        a = f(*state)
        b = f(*(x + 0.5 * dt * y for x, y in zip(state, a)))
        cc = f(*(x + 0.5 * dt * y for x, y in zip(state, b)))
        d = f(*(x + dt * y for x, y in zip(state, cc)))
        state = tuple(x + dt * (u + 2 * v + 2 * w + z) / 6.0 for x, u, v, w, z in zip(state, a, b, cc, d))
    return 1.0 - state[0]


def bisektion(r0, i0=0.0):
    """Endgröße durch Bisektion (statt Fixpunktiteration)."""
    def f(z):
        return z - (1.0 - (1.0 - i0) * math.exp(-r0 * z))
    lo, hi = 1e-12, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
