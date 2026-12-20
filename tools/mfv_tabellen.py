"""Erzeugt `mfv_eingefroren.json` (alles, was zu teuer für einen Klick ist) und prüft es mit `--check`.

Aufruf (Python des Test-Venv, scipy nötig, nur Entwicklung):
    python tools/mfv_tabellen.py                 schreibt die Datei neu (alle Abschnitte)
    python tools/mfv_tabellen.py --nur e2 e3     rechnet und schreibt nur diese Abschnitte (die anderen bleiben)
    python tools/mfv_tabellen.py --check         rechnet alles neu und vergleicht mit der Datei (Zahlen auf 1e-9 relativ, Zählungen genau)
    python tools/mfv_tabellen.py --check --nur e3

Abschnitte:
* e2: N·|Fehler| bei N = 3000 und 10.000 (R0 = 1,5 / 2 / 3 / 5, I0 = 1 und 5) und die Maxima über das dichte Raster, aus der exakten Kette (Mittel im Ausbruch und Ausbleiben).
* e3: Experiment 3 mit 10.000 Läufen der Einzelnen (Zufalls-Seed 2026, N = 1000, R0 = 2, I0 = 1) gegen die exakte Kette.
* e5: die Regelprobe: Rückschau (24 + 12 Zellen, nach der Regel gebaut: beschreibend), große Raster an der Regelgrenze, NEUE Zellen (Vorhersage, nach der Regeldatei mit Prüfsumme festgelegt
  und erst nach dem Speichern der Prüfsumme gerechnet), Gegenfälle und der nötige Faktor der SIS-Faustregel.
Die exakte Kette rechnet hier mit scipy.signal.lfilter (schnell), die Demo selbst mit der Python-Schleife; der Test vergleicht beide.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mfv_constants as C  # noqa: E402
import mfv_ereignis as E  # noqa: E402
import mfv_gleichung as G  # noqa: E402
import mfv_pruefsumme as P  # noqa: E402
import mfv_regel as R  # noqa: E402
import mfv_sir as S  # noqa: E402

DATEI = ROOT / C.FROZEN_FILE
TAUS_RUECK = (0.03, 0.01, 0.003)
TAUS_GROSS = (0.1, 0.05, 0.03, 0.01, 0.003)
FAKTOREN_GROSS = (0.5, 0.8, 1.0, 1.05, 1.25, 2.0)
R0_GROSS = (1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0)
I0_GROSS = (1, 3, 5)
R0_SIS = (1.5, 1.6, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0, 5.0)
SIS_NMAX = 2000
# NEUE Zellen (Vorhersage): festgelegt vor dem Rechnen, andere Werte als jedes frühere Raster; Ausnahme SIS: R0 = 1,6 und 3,5 stehen schon im großen Raster R0_SIS
# (beim Festlegen übersehen, nach dem Rechnen nicht geändert; neu sind dort τ, die Faktoren und die Zellen N)
R0_NEU = (1.6, 2.2, 2.8, 3.5, 4.5, 6.0)
I0_NEU = (2, 4)
TAUS_NEU = (0.08, 0.02, 0.005)
FAKTOREN_NEU = (0.6, 0.9, 1.1, 1.5, 3.0)
R0_SIS_NEU = (1.6, 2.2, 3.5, 4.5)
TAUS_SIS_NEU = (0.08, 0.02, 0.005)
FAKTOREN_SIS_NEU = (0.6, 0.9, 1.1, 1.4, 3.0)


# ---------------------------------------------------------------- schnelle exakte Rechnung (nur hier, scipy)
def kette(n, r0, i0):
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


_CACHE_SIR = {}
_CACHE_SIS = {}


def fehler_sir(n, r0, i0):
    """(|Fehler des bedingten Mittels gegen die Gleichung mit i0 = I0/N|, |Fehler des Ausbleibens gegen (1/R0)^I0|), Ausbruch = Endgröße ≥ 10 % von N."""
    k = (n, r0, i0)
    if k not in _CACHE_SIR:
        p = kette(n, r0, i0)
        pa, m, _ = S.im_ausbruch(list(p), n, C.THETA)
        _CACHE_SIR[k] = (abs(m - G.endgroesse(r0, i0 / n)), abs((1.0 - pa) - r0 ** (-i0)))
    return _CACHE_SIR[k]


def sis_mittel(n, r0):
    """Quasistationärer Mittelwert über die symmetrisierte Tridiagonalmatrix (scipy.linalg.eigh_tridiagonal, größter Eigenwert)."""
    k = (n, r0)
    if k not in _CACHE_SIS:
        from scipy.linalg import eigh_tridiagonal
        i = np.arange(1, n + 1, dtype=float)
        b = r0 * i * (n - i) / n
        d = i
        w, v = eigh_tridiagonal(-(b + d), np.sqrt(b[:-1] * d[1:]), select="i", select_range=(n - 1, n - 1))
        logpi = np.concatenate(([0.0], np.cumsum(np.log(b[:-1]) - np.log(d[1:]))))     # Werkzeug nur für die Tabellen: die Demo selbst nimmt exact_log (mfv_sis.py)
        nu = np.abs(v[:, 0]) * np.exp(0.5 * (logpi - logpi.max()))
        nu /= nu.sum()
        _CACHE_SIS[k] = float(np.sum(nu * i) / n)
    return _CACHE_SIS[k]


def fehler_sis(n, r0):
    e = sis_mittel(n, r0)
    return abs(e - G.sis_gleichgewicht(r0)), abs(e - G.sis_erste_ordnung(n, r0))


# ---------------------------------------------------------------- Zählung
def zaehle(paare):
    """paare: Liste (Fehler, Urteil, Toleranz); „keine Aussage“ zählt nicht. Ergebnis: Paare, Treffer, Fehlalarm, Verpasst, „immer Gleichung“ falsch."""
    ber = fa = vp = ig = 0
    for err, urteil, tau in paare:
        if urteil == "keine Aussage":
            continue
        fehl = err > tau
        ber += 1
        fa += urteil == "genuegt" and fehl
        vp += urteil == "nicht" and not fehl
        ig += fehl
    return {"paare": int(ber), "treffer": int(ber - fa - vp), "fehlalarm": int(fa), "verpasst": int(vp), "immer_falsch": int(ig)}


def _runde(x, stellen=12):
    return float(f"{x:.{stellen}g}")


# ---------------------------------------------------------------- Abschnitte
def abschnitt_e2():
    zellen = []
    for r0 in C.R0_RASTER:
        for i0 in C.I0_RASTER:
            for n in C.N_RASTER_FROZEN:
                e1, e2 = fehler_sir(n, r0, i0)
                zellen.append({"r0": r0, "i0": i0, "n": n, "fehler_mittel": _runde(e1), "fehler_ausbleiben": _runde(e2), "n_mal_mittel": _runde(n * e1), "n_mal_ausbleiben": _runde(n * e2)})
    maxima = {}
    for r0 in (1.5, 1.75, 2.0, 3.0, 4.0, 5.0):
        me, mq = (0.0, None), (0.0, None)
        for i0 in range(1, 6):
            for n in (100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 3000):
                e1, e2 = fehler_sir(n, r0, i0)
                if n * e1 > me[0]:
                    me = (n * e1, (i0, n))
                if n * e2 > mq[0]:
                    mq = (n * e2, (i0, n))
        maxima[str(r0)] = {"mittel": _runde(me[0]), "mittel_bei": list(me[1]), "ausbleiben": _runde(mq[0]), "ausbleiben_bei": list(mq[1])}
    return {"zellen": zellen, "maxima": maxima,
            "bedingung": "exakte Kette, Ausbruch = Endgröße ≥ 10 % von N, Gleichung mit i0 = I0/N; Maxima über I0 = 1 … 5 und N = 100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 3000"}


def abschnitt_e3():
    n, r0, i0, laeufe, seed = 1000, 2.0, 1, 10000, C.DEFAULT_SEED
    final, nev = E.endgroessen(seed, n, r0, i0, laeufe)
    pa, m, se, unb, se_unb = E.auswertung(final, n)
    pa_ex, m_ex, sd_ex = S.im_ausbruch(list(kette(n, r0, i0)), n)
    unb_ex = S.unbedingtes_mittel(list(kette(n, r0, i0)), n)
    return {"n": n, "r0": r0, "i0": i0, "laeufe": laeufe, "seed": seed,
            "sim": {"p_ausbruch": _runde(pa), "mittel_ausbruch": _runde(m), "se_mittel": _runde(se), "unbedingt": _runde(unb), "se_unbedingt": _runde(se_unb),
                    "ereignisse_mittel": _runde(float(nev.mean()))},
            "exakt": {"p_ausbruch": _runde(pa_ex), "mittel_ausbruch": _runde(m_ex), "sd_ausbruch": _runde(sd_ex), "unbedingt": _runde(unb_ex)},
            "gleichung": _runde(G.endgroesse(r0, i0 / n))}


def _paare_sir(zellen, tabelle_end, tabelle_q, taus):
    """zellen: [(r0, i0, n)] -> Paare für R1 und R2 mit der gegebenen Konstantentabelle (None = angepasste Regel)."""
    r1, r2, liste1, liste2 = [], [], [], []
    for r0, i0, n in zellen:
        e1, e2 = fehler_sir(n, r0, i0)
        for tau in taus:
            u1 = R.regel_endgroesse(n, r0, i0, tau, c=tabelle_end)
            u2 = R.regel_ausbleiben(n, r0, i0, tau, c=tabelle_q)
            r1.append((e1, u1, tau))
            r2.append((e2, u2, tau))
            if u1 == "genuegt" and e1 > tau:
                liste1.append({"r0": r0, "i0": i0, "n": n, "tau": tau, "fehler": _runde(e1, 6)})
            if u2 == "genuegt" and e2 > tau:
                liste2.append({"r0": r0, "i0": i0, "n": n, "tau": tau, "fehler": _runde(e2, 6)})
    return r1, r2, liste1, liste2


def _grenzzellen(c_tab, r0s, i0s, taus, faktoren, nlo=100, nhi=4000):
    """Zellen (r0, i0, n, tau) mit N = round(fac·C/τ), nlo ≤ N ≤ nhi."""
    aus = []
    for r0 in r0s:
        for i0 in i0s:
            for tau in taus:
                for fac in faktoren:
                    n = int(round(fac * c_tab[R.zeile(c_tab, r0)] / tau))
                    if nlo <= n <= nhi:
                        aus.append((r0, i0, n, tau))
    return aus


def _zaehle_grenze(c_tab, art, r0s, i0s, taus, faktoren, c_regel):
    """Zählung für R1 (art 0) oder R2 (art 1) an der Regelgrenze der Tabelle c_tab; c_regel: Tabelle der Regel (None = angepasste Regel mit N ≥ 100)."""
    paare, fa = [], []
    for r0, i0, n, tau in _grenzzellen(c_tab, r0s, i0s, taus, faktoren):
        e = fehler_sir(n, r0, i0)[art]
        regel = R.regel_endgroesse if art == 0 else R.regel_ausbleiben
        u = regel(n, r0, i0, tau, c=c_regel)
        if u == "keine Aussage":
            continue
        paare.append((e, u, tau))
        if u == "genuegt" and e > tau:
            fa.append({"r0": r0, "i0": i0, "n": n, "tau": tau, "fehler": _runde(e, 6)})
    return zaehle(paare), fa


def _sis_zellen(r0s, taus, faktoren, f_basis, art, nlo=20, nhi=SIS_NMAX, um_regel=False):
    """Zellen (r0, tau, n) für die SIS-Zählung: art 0 = Gleichung, 1 = 1. Ordnung. `um_regel`: N = round(fac·f·N0), sonst N im Fenster [0,5; 2]·N0 (alle ganzen N)."""
    aus = []
    for r0 in r0s:
        for tau in taus:
            if art == 0:
                n0 = 1.0 / ((r0 - 1.0) * tau)
            else:
                n0 = math.sqrt(r0 * (r0 + 1.0) / ((r0 - 1.0) ** 3 * tau))
            if um_regel:
                for fac in faktoren:
                    n = int(round(fac * f_basis * n0))
                    if nlo <= n <= nhi:
                        aus.append((r0, tau, n))
            else:
                lo, hi = max(int(math.ceil(0.5 * n0)), nlo), int(2.0 * n0)
                if hi > nhi or hi < lo:
                    continue
                aus.extend((r0, tau, n) for n in range(lo, hi + 1))
    return aus


def _zaehle_sis(art, zellen, f, r0min, nmin):
    paare, fa = [], []
    for r0, tau, n in zellen:
        e = fehler_sis(n, r0)[art]
        u = R.regel_sis(n, r0, tau, f=f, r0min=r0min, nmin=nmin)[art]
        if u == "keine Aussage":
            continue
        paare.append((e, u, tau))
        if u == "genuegt" and e > tau:
            fa.append({"r0": r0, "tau": tau, "n": n, "fehler": _runde(e, 6)})
    return zaehle(paare), fa


def abschnitt_e5():
    t0 = time.time()
    aus = {"regel_sha256": P.regel_pruefsumme()}
    # ---- Rückschau (beschreibend: die Konstanten stammen aus derselben Modellfamilie)
    zellen24 = [(r0, i0, n) for r0 in (1.3, 1.75, 2.5, 4.0) for i0 in (1, 3, 10) for n in (250, 1000)]
    rueck = {}
    for name, (c_end, c_q) in (("angepasst", (None, None)), ("erste_fassung", (R.C_END_ALT, R.C_Q_ALT))):
        r1, r2, _, _ = _paare_sir(zellen24, c_end, c_q, TAUS_RUECK)
        rueck[f"r1_{name}"], rueck[f"r2_{name}"] = zaehle(r1), zaehle(r2)
    zellen12 = [(r0, n) for r0 in (1.25, 1.75, 2.5, 4.0) for n in (30, 100, 300)]
    for name, (f, r0min, nmin) in (("angepasst", (R.F_SIS, R.R0_MIN, R.N_SIS_MIN)), ("erste_fassung", (1.0, 1.0, 0))):
        for art, schl in ((0, "gleichung"), (1, "erste_ordnung")):
            paare = []
            for r0, n in zellen12:
                e = fehler_sis(n, r0)[art]
                for tau in TAUS_RUECK:
                    paare.append((e, R.regel_sis(n, r0, tau, f=f, r0min=r0min, nmin=nmin)[art], tau))
            rueck[f"sis_{schl}_{name}"] = zaehle(paare)
    aus["rueckschau"] = rueck
    print(f"  e5 Rückschau [{time.time() - t0:.0f} s]", flush=True)
    # ---- große Raster an der Regelgrenze (Zellen aus den Konstanten der ersten Fassung bzw. der angepassten Regel gebaut: beschreibend)
    gross = {}
    for art, schl in ((0, "r1"), (1, "r2")):
        for name, c_tab, c_regel in (("angepasst", R.C_END if art == 0 else R.C_Q, None), ("erste_fassung", R.C_END_ALT if art == 0 else R.C_Q_ALT, R.C_END_ALT if art == 0 else R.C_Q_ALT)):
            z, fa = _zaehle_grenze(c_tab, art, R0_GROSS, I0_GROSS, TAUS_GROSS, FAKTOREN_GROSS, c_regel)
            gross[f"{schl}_{name}"] = {**z, "fehlalarm_zellen": fa[:12]}
            print(f"  e5 {schl} {name}: {z} [{time.time() - t0:.0f} s]", flush=True)
    for art, schl in ((0, "sis_gleichung"), (1, "sis_erste_ordnung")):
        zellen = _sis_zellen(R0_SIS, (0.03, 0.01, 0.003), (), 1.0, art)
        for name, (f, r0min, nmin) in (("angepasst", (R.F_SIS, R.R0_MIN, R.N_SIS_MIN)), ("erste_fassung", (1.0, 1.0, 0))):
            z, fa = _zaehle_sis(art, zellen, f, r0min, nmin)
            gross[f"{schl}_{name}"] = {**z, "fehlalarm_zellen": fa[:12]}
            print(f"  e5 {schl} {name}: {z} [{time.time() - t0:.0f} s]", flush=True)
    aus["gross"] = gross
    # ---- NEUE Zellen (Vorhersage)
    neu = {}
    for art, schl, tab in ((0, "r1", R.C_END), (1, "r2", R.C_Q)):
        z, fa = _zaehle_grenze(tab, art, R0_NEU, I0_NEU, TAUS_NEU, FAKTOREN_NEU, None)
        neu[schl] = {**z, "fehlalarm_zellen": fa}
        print(f"  e5 neu {schl}: {z} [{time.time() - t0:.0f} s]", flush=True)
    for art, schl in ((0, "sis_gleichung"), (1, "sis_erste_ordnung")):
        zellen = _sis_zellen(R0_SIS_NEU, TAUS_SIS_NEU, FAKTOREN_SIS_NEU, R.F_SIS, art, um_regel=True)
        z, fa = _zaehle_sis(art, zellen, R.F_SIS, R.R0_MIN, R.N_SIS_MIN)
        neu[schl] = {**z, "fehlalarm_zellen": fa}
        print(f"  e5 neu {schl}: {z} [{time.time() - t0:.0f} s]", flush=True)
    aus["neu"] = neu
    # ---- Gegenfälle der ersten Fassung
    gegen = []
    for r0, i0, n, tau, art in ((2.0, 3, 100, 0.05, "R1"), (2.0, 2, 500, 0.005, "R2"), (2.0, 3, 875, 0.003, "R2")):
        e1, e2 = fehler_sir(n, r0, i0)
        err = e1 if art == "R1" else e2
        regel = R.regel_endgroesse if art == "R1" else R.regel_ausbleiben
        alt = regel(n, r0, i0, tau, c=R.C_END_ALT if art == "R1" else R.C_Q_ALT)
        gegen.append({"regel": art, "r0": r0, "i0": i0, "n": n, "tau": tau, "fehler": _runde(err, 6), "erste_fassung": alt, "angepasst": regel(n, r0, i0, tau)})
    for r0, tau, n, art in ((1.5, 0.03, 67, 0), (1.5, 0.01, 200, 0), (1.5, 0.003, 667, 0), (1.5, 0.003, 100, 1)):
        err = fehler_sis(n, r0)[art]
        alt = R.regel_sis(n, r0, tau, f=1.0, r0min=1.0, nmin=0)[art]
        gegen.append({"regel": "R7 Gleichung" if art == 0 else "R7 1. Ordnung", "r0": r0, "n": n, "tau": tau, "fehler": _runde(err, 6), "erste_fassung": alt,
                      "angepasst": R.regel_sis(n, r0, tau)[art]})
    aus["gegenfaelle"] = gegen
    # ---- nötiger Faktor der SIS-Faustregel (größtes N·(R0 − 1)·τ bzw. N/N0_Korrektur mit Fehler über τ, N ≥ 20)
    faktor = {}
    ns = np.arange(20, SIS_NMAX + 1)
    for art, schl in ((0, "gleichung"), (1, "erste_ordnung")):
        fmax = 0.0
        for r0 in R0_SIS:
            for tau in (0.03, 0.01, 0.003):
                n0 = 1.0 / ((r0 - 1.0) * tau) if art == 0 else math.sqrt(r0 * (r0 + 1.0) / ((r0 - 1.0) ** 3 * tau))
                if 2.0 * n0 > SIS_NMAX:
                    continue
                schlecht = [n for n in range(max(20, int(0.2 * n0)), min(SIS_NMAX, int(3 * n0)) + 1) if fehler_sis(n, r0)[art] > tau]
                if schlecht and schlecht[-1] > 20:
                    fmax = max(fmax, schlecht[-1] / n0)
        faktor[schl] = _runde(fmax)
    aus["faktor_noetig"] = faktor
    print(f"  e5 fertig [{time.time() - t0:.0f} s]", flush=True)
    return aus


ABSCHNITTE = {"e2": abschnitt_e2, "e3": abschnitt_e3, "e5": abschnitt_e5}


def gleich(a, b, pfad=""):
    """Vergleich verschachtelter Daten: Zahlen auf 1e-9 relativ, alles andere genau; Rückgabe der ersten Abweichung oder None."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return f"{pfad}: Schlüssel {sorted(set(a) ^ set(b))}"
        for k in a:
            r = gleich(a[k], b[k], f"{pfad}/{k}")
            if r:
                return r
        return None
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{pfad}: Länge {len(a)} gegen {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            r = gleich(x, y, f"{pfad}[{i}]")
            if r:
                return r
        return None
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b)):
            return None
        return f"{pfad}: {a} gegen {b}"
    return None if a == b else f"{pfad}: {a} gegen {b}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--nur", nargs="*", choices=sorted(ABSCHNITTE))
    args = ap.parse_args(argv)
    namen = args.nur or sorted(ABSCHNITTE)
    if args.check:
        daten = json.loads(DATEI.read_text(encoding="utf-8"))
        schlecht = 0
        for name in namen:
            t0 = time.time()
            neu = json.loads(json.dumps(ABSCHNITTE[name]()))
            r = gleich(daten.get(name), neu, name)
            print(f"{name}: {'gleich' if r is None else 'ABWEICHUNG ' + r} [{time.time() - t0:.0f} s]", flush=True)
            schlecht += r is not None
        return 1 if schlecht else 0
    daten = json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}
    for name in namen:
        t0 = time.time()
        daten[name] = json.loads(json.dumps(ABSCHNITTE[name]()))
        print(f"{name}: gerechnet [{time.time() - t0:.0f} s]", flush=True)
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
