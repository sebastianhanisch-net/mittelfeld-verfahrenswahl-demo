"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12)."""

import math

import pytest

import mfv_ereignis as E
import mfv_evaluation as ev
import mfv_gleichung as G
import mfv_sir as S
import mfv_sis as SIS
import mfv_wegweiser as W


def test_kette_alle_anfangs_angesteckt():
    """I0 = N: es gibt keinen Anfälligen mehr, die Endgröße ist N mit Wahrscheinlichkeit 1."""
    p = S.endgroesse_verteilung(5, 2.0, 5)
    assert p[5] == pytest.approx(1.0, abs=1e-15) and sum(p) == pytest.approx(1.0, abs=1e-15)
    assert S.zustaende(5, 5) == 5


def test_kette_i0_gleich_n_minus_1_und_kleines_n():
    for n in (2, 3, 4):
        p = S.endgroesse_verteilung(n, 1.5, n - 1)
        assert sum(p) == pytest.approx(1.0, abs=1e-14) and all(x >= 0.0 for x in p)


def test_im_ausbruch_ohne_ausbruch_gibt_nan_statt_fehler():
    p = [0.0] * 11
    p[1] = 1.0
    pa, m, sd = S.im_ausbruch(p, 10, 0.5)
    assert pa == 0.0 and math.isnan(m) and math.isnan(sd)


def test_gleichung_bei_r0_unter_eins_hat_die_triviale_wurzel():
    """R0 ≤ 1 und i0 = 0: die Iteration konvergiert gegen 0 (kein Ausbruch)."""
    assert G.endgroesse(0.8) == pytest.approx(0.0, abs=1e-3)
    assert G.endgroesse(1.0, 0.0) < 0.01


def test_gleichung_mit_i0_gleich_eins_ist_eins():
    assert G.endgroesse(2.0, 1.0) == pytest.approx(1.0, abs=1e-12)


def test_ausbleiben_nie_ueber_eins():
    assert G.ausbleiben_verzweigung(0.5, 3) == 1.0 and G.ausbleiben_verzweigung(1.0, 1) == 1.0
    assert 0.0 < G.ausbleiben_feste_dauer(1.5, 1) < 1.0


def test_sis_n_gleich_zwei_und_kleinster_regler_wert():
    nu, mittel = SIS.quasistationaer(2, 2.0)
    assert nu.sum() == pytest.approx(1.0, abs=1e-12) and 0.5 < mittel <= 1.0
    nu, mittel = SIS.quasistationaer(20, 1.1)
    assert nu.sum() == pytest.approx(1.0, abs=1e-12) and 0.0 < mittel < 1.0


def test_sis_grosse_dauer_gibt_inf_und_text_statt_fehler():
    s = ev.analyse_sis(640, 10.0, 1_600_000)
    art, text = ev.verdict_sis(s)
    assert art == "warning" and "über 10^300" in text and s.n_max < 640


def test_sis_n_max_bei_nahem_eins_und_hohem_budget_bleibt_im_suchbereich():
    nm = SIS.n_max(1.1, 2_820_000_000)
    assert 6 <= nm < SIS.N_SCAN_MAX


def test_einzelne_ohne_ausbruch_und_mit_einem_lauf():
    final, nev = E.endgroessen(1, 100, 0.5, 1, 1)
    pa, m, se, unb, se_unb = E.auswertung(final, 100)
    assert final.shape == (1,) and nev[0] >= 1 and (pa in (0.0, 1.0)) and math.isnan(se_unb)
    final, _ = E.endgroessen(2, 100, 0.2, 1, 50)          # R0 weit unter 1: kein Ausbruch (mindestens 10 Angesteckte hintereinander, Wahrscheinlichkeit unter 10^-6 je Lauf)
    pa, m, se, _unb, _se = E.auswertung(final, 100)
    assert pa == 0.0 and math.isnan(m)


def test_einzelne_mit_i0_gleich_n_enden_mit_n():
    final, nev = E.endgroessen(3, 10, 2.0, 10, 5)
    assert final.tolist() == [10] * 5 and (nev >= 10).all()


def test_wegweiser_an_den_reglergrenzen():
    for n in (20, 100, 100000):
        for r0 in (1.1, 10.0):
            for i0 in (1, 10):
                for frage in range(9):
                    for struktur in range(5):
                        for dauer in range(3):
                            e = W.empfehlung(W.Antworten(frage=frage, struktur=struktur, dauer=dauer, r0=r0, i0=i0, n=n, grad=30, tau=0.003, budget=2.82e9))
                            assert e.regel in W.ALLE_REGELN and e.urteil and len(e.kosten) == 3


def test_wegweiser_mit_i0_ueber_n_stuerzt_nicht_ab():
    e = W.empfehlung(W.Antworten(frage=0, i0=10, n=20, r0=10.0))
    assert e.regel == "R1" and e.urteil == "keine Aussage"
    e = W.empfehlung(W.Antworten(frage=7, i0=10, n=20))
    assert e.regel == "R10"


def test_wie_gross_bei_r0_ausserhalb_des_eingefrorenen_rasters_nennt_die_luecke():
    r = ev.analyse_wie_gross(1.1, 1, 0.01)
    assert r.fehlend == (3000, 10000) and r.c_end is None
    r = ev.analyse_wie_gross(2.0, 1, 0.01)
    assert r.fehlend == () and [z.n for z in r.zeilen][-2:] == [3000, 10000]


def test_fuenf_fragen_bei_kleinstem_und_groesstem_n3():
    for n3, l in ((100, 50), (1000, 500)):
        r = ev.analyse_fuenf_fragen(n3, 2.0, 5, l, 7)
        assert r.pa_exakt > 0 and len(r.verteilung) == n3 + 1 and len(r.final) == l
        art, text = ev.verdict_fuenf_fragen(r, 0.01)
        assert art in ("success", "warning") and text
