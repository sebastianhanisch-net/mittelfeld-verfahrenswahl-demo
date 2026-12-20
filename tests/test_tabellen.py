"""Eingefrorene Tabellen (mfv_eingefroren.json): Aufbau, Stichprobe gegen frische Rechnung, Experiment 3 mit 10.000 Läufen gegen den Neulauf (bitgleich, Zufalls-Seed 2026).
Der volle Abgleich (`python tools/mfv_tabellen.py --check`) braucht rund eine Minute und läuft nicht in der Suite; sein Ergebnis steht im Bauprotokoll."""

import sys
from pathlib import Path

import pytest

import mfv_constants as C
import mfv_evaluation as ev
import mfv_sir as S

ORT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ORT / "tools"))


def test_aufbau_der_datei():
    d = ev.eingefroren()
    assert set(d) == {"e2", "e3", "e5"}
    assert len(d["e2"]["zellen"]) == len(C.R0_RASTER) * len(C.I0_RASTER) * len(C.N_RASTER_FROZEN) == 16
    assert {(z["r0"], z["i0"], z["n"]) for z in d["e2"]["zellen"]} == {(r, i, n) for r in C.R0_RASTER for i in C.I0_RASTER for n in C.N_RASTER_FROZEN}
    for z in d["e2"]["zellen"]:
        assert z["n_mal_mittel"] == pytest.approx(z["n"] * z["fehler_mittel"], rel=1e-9) and z["n_mal_ausbleiben"] == pytest.approx(z["n"] * z["fehler_ausbleiben"], rel=1e-9)


def test_fehler_faellt_wie_eins_durch_n_zwischen_3000_und_10000():
    """N·|Fehler| ist bei N = 3000 und N = 10.000 fast gleich (Abweichung höchstens 15 %): der Fehler fällt wie 1/N."""
    zellen = ev.eingefroren()["e2"]["zellen"]
    for r0 in C.R0_RASTER:
        for i0 in C.I0_RASTER:
            a = [z for z in zellen if z["r0"] == r0 and z["i0"] == i0 and z["n"] == 3000][0]
            b = [z for z in zellen if z["r0"] == r0 and z["i0"] == i0 and z["n"] == 10000][0]
            assert abs(a["n_mal_mittel"] / b["n_mal_mittel"] - 1.0) < 0.15 and abs(a["n_mal_ausbleiben"] / b["n_mal_ausbleiben"] - 1.0) < 0.15, (r0, i0)


def test_stichprobe_n3000_gegen_frische_rechnung():
    pytest.importorskip("scipy")
    import mfv_tabellen as T
    z = [c for c in ev.eingefroren()["e2"]["zellen"] if (c["r0"], c["i0"], c["n"]) == (2.0, 1, 3000)][0]
    e1, e2 = T.fehler_sir(3000, 2.0, 1)
    assert z["fehler_mittel"] == pytest.approx(e1, rel=1e-9) and z["fehler_ausbleiben"] == pytest.approx(e2, rel=1e-9)
    # und dieselbe Zelle in der Python-Schleife der Demo (N = 3000 ist dort nicht live, die Schleife schafft es trotzdem): Abgleich der Rechenwege bei N = 600
    import numpy as np
    assert np.abs(np.array(S.endgroesse_verteilung(600, 2.0, 1)) - T.kette(600, 2.0, 1)).max() < 1e-13


def test_experiment_3_mit_10000_laeufen_bitgleich_neu_gerechnet():
    import mfv_ereignis as E
    g = ev.eingefroren()["e3"]
    final, nev = E.endgroessen(g["seed"], g["n"], g["r0"], g["i0"], g["laeufe"])
    pa, m, se, unb, se_unb = E.auswertung(final, g["n"])
    assert (g["n"], g["r0"], g["i0"], g["laeufe"], g["seed"]) == (1000, 2.0, 1, 10000, 2026)
    assert g["sim"]["p_ausbruch"] == pytest.approx(pa, rel=1e-9) and g["sim"]["mittel_ausbruch"] == pytest.approx(m, rel=1e-9)
    assert g["sim"]["se_mittel"] == pytest.approx(se, rel=1e-9) and g["sim"]["unbedingt"] == pytest.approx(unb, rel=1e-9)
    assert g["sim"]["ereignisse_mittel"] == pytest.approx(float(nev.mean()), rel=1e-9)


def test_experiment_3_gegen_die_exakte_kette_innerhalb_von_vier_standardfehlern():
    g = ev.eingefroren()["e3"]
    assert abs(g["sim"]["mittel_ausbruch"] - g["exakt"]["mittel_ausbruch"]) < 4 * g["sim"]["se_mittel"]
    assert abs(g["sim"]["unbedingt"] - g["exakt"]["unbedingt"]) < 4 * g["sim"]["se_unbedingt"]
    import math
    assert abs(g["sim"]["p_ausbruch"] - g["exakt"]["p_ausbruch"]) < 4 * math.sqrt(g["exakt"]["p_ausbruch"] * (1 - g["exakt"]["p_ausbruch"]) / g["laeufe"])


def test_generator_vergleich_erkennt_abweichungen():
    import mfv_tabellen as T
    assert T.gleich({"a": [1.0, 2], "b": {"c": "x"}}, {"a": [1.0 + 1e-12, 2], "b": {"c": "x"}}) is None
    assert T.gleich({"a": 1.0}, {"a": 1.1}) is not None and T.gleich({"a": [1]}, {"a": [1, 2]}) is not None and T.gleich({"a": 1}, {"b": 1}) is not None
    assert T.gleich({"a": "x"}, {"a": "y"}) is not None
