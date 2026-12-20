"""Regelprobe (Experiment 5): die Regeldatei hat ihre Prüfsumme, die neuen Zellen sind neu, die Gegenfälle der ersten Fassung sind Pflichttests, die eingefrorenen Zählungen
stimmen mit einer frischen Rechnung überein. Die Zählungen sind Zählungen der Regel, nicht der Wahrheit; die Konstanten stammen aus derselben Modellfamilie (keine unabhängige Prüfung)."""

import sys
from pathlib import Path

import pytest

import mfv_constants as C
import mfv_evaluation as ev
import mfv_pruefsumme as P
import mfv_regel as R
import mfv_sir as S

ORT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ORT / "tools"))


def _tabellen():
    pytest.importorskip("scipy")
    import mfv_tabellen as T
    return T


# ---------------------------------------------------------------- Prüfsumme und Aufbau
def test_regeldatei_hat_ihre_pruefsumme_und_die_tabellen_wurden_mit_ihr_gerechnet():
    assert P.regel_pruefsumme() == P.gespeichert(), "mfv_regel.py wurde nach dem Festlegen der Prüfsumme geändert: das wäre „v2, nachträglich“ und gehört in README und Bauprotokoll"
    assert ev.eingefroren()["e5"]["regel_sha256"] == P.regel_pruefsumme()
    assert ev.analyse_regelprobe(0).sha_passt


# „v2, nachträglich“ (2026-12-20): Nach der unabhängigen Aussagenprüfung wurde NUR der Docstring von mfv_regel.py korrigiert (Raster R0 = 1,5 bis 5, N = 100 bis 3000 und Reserve
# 13,2 % bis 37,1 % statt Plan-Raster R0 bis 8, N bis 4000 und 13 bis 33 %). Der Regelcode ist unverändert: der AST-Hash ohne Docstring-Knoten ist vor und nach der Änderung gleich.
# Die Datei-Prüfsumme wurde deshalb neu gesetzt (`mfv_regel.sha256`, `mfv_eingefroren.json` e5.regel_sha256); der alte Wert steht hier, der AST-Hash hält den Regelcode fest.
SHA256_VOR_DOCSTRING_KORREKTUR = "e842a993a3d2b4deea38abba02efafda7d3119f4abfe3f106ef0463e0c26f936"
SHA256_NACH_DOCSTRING_KORREKTUR = "3dd552c9ea0fae8690139fa243e23ee0bc0a4e2a242bb38c8e195adbbfdf42b1"
# Hash über den Quelltext ohne die Zeilen der Docstrings (Zeilenbereiche aus dem Syntaxbaum; reiner Text, deshalb unabhängig von der Python-Version).
# Ein erster Entwurf pinnte `ast.dump` (Python 3.14: 684d31f7cdfc2d52dd0ae4ff530477aca864d445d515d3c82f3a98dbcb027fb5, vor und nach der Docstring-Korrektur laut Bearbeiter gleich);
# die Linux-CI (Python 3.12) liefert dafür einen anderen Text, die Prüfung scheiterte dort (CI-Lauf 50657415933). Der Vorher-Hash dieser Zeilenfassung ist nicht mehr zu bilden (die alte Datei gibt es nicht mehr):
# „Regelcode unverändert“ beruht für die Docstring-Korrektur selbst auf dem Befund der Bearbeitung (AST-Vergleich vor und nach), ab jetzt hält dieser Hash den Code fest.
QUELLTEXT_HASH_OHNE_DOCSTRINGS = "478da1b44e98f6b8abe3958c14fe38fc3caf00187a2594f16d7e63b75e621428"


def _quelltext_hash_ohne_docstrings(pfad: Path) -> str:
    import ast
    import hashlib
    text = pfad.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
    baum = ast.parse(text)
    weg: set[int] = set()
    for knoten in ast.walk(baum):
        if isinstance(knoten, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            k = knoten.body
            if k and isinstance(k[0], ast.Expr) and isinstance(k[0].value, ast.Constant) and isinstance(k[0].value.value, str):
                weg.update(range(k[0].lineno, k[0].end_lineno + 1))
    zeilen = [z for i, z in enumerate(text.split("\n"), start=1) if i not in weg]
    return hashlib.sha256("\n".join(zeilen).encode("utf-8")).hexdigest()


def test_regelcode_ist_seit_der_vorhersage_unveraendert_nur_der_docstring_wurde_korrigiert():
    """Der Regelcode (Quelltext ohne Docstring-Zeilen) ist festgehalten; die Datei-Prüfsumme gehört zur korrigierten Fassung (v2, nur Kommentar)."""
    assert _quelltext_hash_ohne_docstrings(ORT / "mfv_regel.py") == QUELLTEXT_HASH_OHNE_DOCSTRINGS
    assert P.regel_pruefsumme() == SHA256_NACH_DOCSTRING_KORREKTUR == P.gespeichert()
    assert SHA256_VOR_DOCSTRING_KORREKTUR != SHA256_NACH_DOCSTRING_KORREKTUR


def test_regeldatei_hat_keine_fremden_importe_und_keinen_zufall():
    text = (ORT / "mfv_regel.py").read_text(encoding="utf-8")
    importe = {z.split()[1].split(".")[0] for z in text.splitlines() if z.startswith(("import ", "from "))}
    assert importe == {"math"}


def test_neue_zellen_sind_neu():
    """Die Werte der Vorhersage kommen in keinem früheren Raster vor (R0, I0, τ und Faktoren)."""
    T = _tabellen()
    assert not set(T.R0_NEU) & (set(T.R0_GROSS) | {1.3, 1.75, 2.5, 4.0})
    assert not set(T.I0_NEU) & (set(T.I0_GROSS) | {1, 3, 10})
    assert not set(T.TAUS_NEU) & (set(T.TAUS_GROSS) | set(T.TAUS_RUECK))
    assert not set(T.FAKTOREN_NEU) & set(T.FAKTOREN_GROSS)
    # SIS: zwei der vier R0 (1,6 und 3,5) kommen schon im großen Raster vor (Fehler beim Festlegen, nach dem Rechnen nicht mehr geändert): neu sind dort τ, die Faktoren und die Zellen N
    assert set(T.R0_SIS_NEU) & (set(T.R0_SIS) | {1.25, 1.75, 2.5, 4.0}) == {1.6, 3.5}
    assert not set(T.TAUS_SIS_NEU) & {0.03, 0.01, 0.003}
    assert not set(T.FAKTOREN_SIS_NEU) & {0.5, 0.8, 1.0, 1.05, 1.25, 2.0}


# ---------------------------------------------------------------- Pflichttest: Gegenfälle
GEGEN_SIR = ((2.0, 3, 100, 0.05, "R1", 0.05145), (2.0, 2, 500, 0.005, "R2", 0.00584), (2.0, 3, 875, 0.003, "R2", 0.00315))
GEGEN_SIS = ((1.5, 0.03, 67, "G", 0.03637), (1.5, 0.01, 200, "G", 0.01093), (1.5, 0.003, 667, "G", 0.00307), (1.5, 0.003, 100, "K", 0.00436))


@pytest.mark.parametrize("r0,i0,n,tau,art,fehler", GEGEN_SIR)
def test_gegenfall_der_ersten_fassung_ist_ein_fehlalarm_und_die_neue_regel_sagt_nicht(r0, i0, n, tau, art, fehler):
    pa, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, r0, i0), n)
    import mfv_gleichung as G
    ist = abs(m - G.endgroesse(r0, i0 / n)) if art == "R1" else abs((1 - pa) - r0 ** (-i0))
    assert ist == pytest.approx(fehler, abs=6e-6) and ist > tau
    regel = R.regel_endgroesse if art == "R1" else R.regel_ausbleiben
    alt = regel(n, r0, i0, tau, c=R.C_END_ALT if art == "R1" else R.C_Q_ALT)
    assert alt == "genuegt" and regel(n, r0, i0, tau) == "nicht"


@pytest.mark.parametrize("r0,tau,n,art,fehler", GEGEN_SIS)
def test_gegenfall_sis_erste_fassung_fehlalarm_neue_regel_nicht(r0, tau, n, art, fehler):
    import mfv_gleichung as G
    import mfv_sis as SIS
    e = SIS.quasistationaer(n, r0)[1]
    ist = abs(e - G.sis_gleichgewicht(r0)) if art == "G" else abs(e - G.sis_erste_ordnung(n, r0))
    assert ist == pytest.approx(fehler, abs=6e-6) and ist > tau
    k = 0 if art == "G" else 1
    assert R.regel_sis(n, r0, tau, f=1.0, r0min=1.0, nmin=0)[k] == "genuegt" and R.regel_sis(n, r0, tau)[k] == "nicht"


def test_gegenfaelle_im_eingefrorenen_abschnitt():
    g = ev.eingefroren()["e5"]["gegenfaelle"]
    assert len(g) == 7
    assert all(x["erste_fassung"] == "genuegt" and x["angepasst"] == "nicht" and x["fehler"] > x["tau"] for x in g)


# ---------------------------------------------------------------- Zählungen: Form, Erwartung, frische Rechnung
ERWARTET_RUECK = {
    "r1_angepasst": (36, 25, 0, 11, 7), "r2_angepasst": (36, 25, 0, 11, 7), "r1_erste_fassung": (36, 25, 0, 11, 7), "r2_erste_fassung": (36, 29, 0, 7, 7),
    "sis_gleichung_angepasst": (27, 25, 0, 2, 12), "sis_erste_ordnung_angepasst": (27, 26, 0, 1, 2), "sis_gleichung_erste_fassung": (36, 33, 0, 3, 17),
    "sis_erste_ordnung_erste_fassung": (36, 33, 1, 2, 6),
}
ERWARTET_GROSS = {
    "r1_angepasst": (351, 269, 0, 82, 20), "r2_angepasst": (327, 236, 0, 91, 11), "r1_erste_fassung": (345, 265, 1, 79, 30), "r2_erste_fassung": (315, 216, 1, 98, 17),
    "sis_gleichung_angepasst": (6193, 4316, 0, 1877, 2221), "sis_gleichung_erste_fassung": (6193, 6008, 185, 0, 2221),
    "sis_erste_ordnung_angepasst": (950, 625, 0, 325, 267), "sis_erste_ordnung_erste_fassung": (950, 815, 72, 63, 267),
}


def _tupel(z):
    return (z["paare"], z["treffer"], z["fehlalarm"], z["verpasst"], z["immer_falsch"])


def test_eingefrorene_zaehlungen_sind_in_sich_stimmig():
    e5 = ev.eingefroren()["e5"]
    for gruppe in ("rueckschau", "gross", "neu"):
        for name, z in e5[gruppe].items():
            assert z["paare"] == z["treffer"] + z["fehlalarm"] + z["verpasst"], (gruppe, name)
            assert z["immer_falsch"] <= z["paare"]
    assert {k: _tupel(v) for k, v in e5["rueckschau"].items()} == ERWARTET_RUECK
    assert {k: _tupel(v) for k, v in e5["gross"].items()} == ERWARTET_GROSS


def test_die_fehlalarmspalte_der_ersten_fassung_ist_nicht_leer_und_die_der_angepassten_regel_auf_den_rastern_leer():
    e5 = ev.eingefroren()["e5"]
    for schl in ("r1", "r2", "sis_gleichung", "sis_erste_ordnung"):
        assert e5["gross"][f"{schl}_erste_fassung"]["fehlalarm"] >= 1
        assert e5["gross"][f"{schl}_angepasst"]["fehlalarm"] == 0
        assert e5["gross"][f"{schl}_angepasst"]["fehlalarm_zellen"] == []


def test_zwei_ehrliche_lesarten_stehen_in_den_zahlen():
    """Die Regel hat weniger Treffer als „immer Gleichung“ auf den neuen Zellen (Reserve), und die Zählung der verpassten Zellen ist nicht klein."""
    neu = ev.eingefroren()["e5"]["neu"]
    for schl, z in neu.items():
        assert z["treffer"] < z["paare"] - z["immer_falsch"], schl
        assert z["verpasst"] > 0, schl


def test_rueckschau_frisch_gerechnet_gleich_eingefroren():
    T = _tabellen()
    daten = ev.eingefroren()["e5"]["rueckschau"]
    zellen24 = [(r0, i0, n) for r0 in (1.3, 1.75, 2.5, 4.0) for i0 in (1, 3, 10) for n in (250, 1000)]
    for name, (c_end, c_q) in (("angepasst", (None, None)), ("erste_fassung", (R.C_END_ALT, R.C_Q_ALT))):
        r1, r2, _, _ = T._paare_sir(zellen24, c_end, c_q, T.TAUS_RUECK)
        assert T.zaehle(r1) == daten[f"r1_{name}"] and T.zaehle(r2) == daten[f"r2_{name}"]


def test_neue_zellen_frisch_gerechnet_gleich_eingefroren():
    T = _tabellen()
    neu = ev.eingefroren()["e5"]["neu"]
    for art, schl, tab in ((0, "r1", R.C_END), (1, "r2", R.C_Q)):
        z, fa = T._zaehle_grenze(tab, art, T.R0_NEU, T.I0_NEU, T.TAUS_NEU, T.FAKTOREN_NEU, None)
        assert {**z, "fehlalarm_zellen": fa} == neu[schl]
    for art, schl in ((0, "sis_gleichung"), (1, "sis_erste_ordnung")):
        zellen = T._sis_zellen(T.R0_SIS_NEU, T.TAUS_SIS_NEU, T.FAKTOREN_SIS_NEU, R.F_SIS, art, um_regel=True)
        z, fa = T._zaehle_sis(art, zellen, R.F_SIS, R.R0_MIN, R.N_SIS_MIN)
        assert {**z, "fehlalarm_zellen": fa} == neu[schl]


def test_schnelle_kette_gleich_python_schleife():
    T = _tabellen()
    import numpy as np
    for n, r0, i0 in ((120, 2.0, 1), (200, 1.5, 5), (150, 3.0, 2)):
        assert np.abs(np.array(S.endgroesse_verteilung(n, r0, i0)) - T.kette(n, r0, i0)).max() < 1e-13


def test_schnelle_sis_gleich_dichter_zerlegung():
    T = _tabellen()
    import mfv_sis as SIS
    for n, r0 in ((30, 1.5), (100, 2.0), (300, 4.0)):
        assert T.sis_mittel(n, r0) == pytest.approx(SIS.quasistationaer(n, r0)[1], abs=1e-9)


def test_einzelne_zellen_der_grossen_raster_frisch_gerechnet():
    """Stichprobe der großen Raster: N·|Fehler| der Maxima (R0 = 1,5: 12,06 bei I0 = 5, N = 300; R0 = 2: 5,15 bei I0 = 3, N = 100)."""
    T = _tabellen()
    maxima = ev.eingefroren()["e2"]["maxima"]
    e1, _ = T.fehler_sir(300, 1.5, 5)
    assert round(300 * e1, 2) == 12.06 and maxima["1.5"]["mittel"] == pytest.approx(300 * e1, abs=1e-9) and maxima["1.5"]["mittel_bei"] == [5, 300]
    e1, _ = T.fehler_sir(100, 2.0, 3)
    assert round(100 * e1, 2) == 5.15 and maxima["2.0"]["mittel_bei"] == [3, 100]
    for r0, c in R.C_END.items():
        assert maxima[str(r0)]["mittel"] <= c and maxima[str(r0)]["ausbleiben"] <= R.C_Q[r0]
