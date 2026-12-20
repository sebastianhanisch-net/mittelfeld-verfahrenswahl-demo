"""Kern: Handwerte (sichtbar von Hand gerechnet), Orakel (zweiter Rechenweg), Eigenschaften der Kerneinheiten.

Orakel-Wege: Brüche (Fraction) und lfilter gegen die Python-Schleife der exakten Kette; dichtes lineares System gegen die Rückwärtsrekursion der Dauer;
nicht symmetrisierte Eigenzerlegung gegen die symmetrisierte; Skalar-SplitMix64 gegen die Feldversion; Bisektion gegen Fixpunktiteration; Runge-Kutta der Paarnäherung gegen die Perkolationsformel."""

import math
from fractions import Fraction

import numpy as np
import pytest

import mfv_ereignis as E
import mfv_gleichung as G
import mfv_sir as S
import mfv_sis as SIS
from oracle_ref import (bisektion, bruch_verteilung, einzellauf, lfilter_verteilung, paar_ode, sis_dauer_linear, sis_qsd_dicht)


# ---------------------------------------------------------------- Handwerte
def test_handwert_sir_n2():
    """N = 2, I0 = 1, R0 = 2: auf der Ebene s = 1 ist p = 2·1/(2·1 + 2) = 1/2: Ansteckung (dann sind beide befallen, K = 2) oder Genesung (K = 1), je 1/2."""
    p = S.endgroesse_verteilung(2, 2.0, 1)
    assert p[1] == pytest.approx(0.5, abs=1e-15) and p[2] == pytest.approx(0.5, abs=1e-15) and p[0] == 0.0


def test_handwert_sir_n3():
    """N = 3, I0 = 1, R0 = 3. Ebene s = 2: p = 6/9 = 2/3, sofortige Genesung 1/3 -> K = 1. Ansteckung (2/3) -> s = 1, i = 2, p = 3/6 = 1/2: beide genesen zuerst (1/2)² = 1/4
    -> K = 2 mit 2/3·1/4 = 1/6. Sonst (3/4) steckt noch jemand an -> K = 3 mit 2/3·3/4 = 1/2."""
    p = S.endgroesse_verteilung(3, 3.0, 1)
    assert p[1] == pytest.approx(1 / 3, abs=1e-15) and p[2] == pytest.approx(1 / 6, abs=1e-15) and p[3] == pytest.approx(1 / 2, abs=1e-15)


def test_handwert_zustaende():
    """N = 3, I0 = 1: Ebenen s = 2, 1, 0 mit N − s = 1, 2, 3 Zuständen: zusammen 6."""
    assert S.zustaende(3, 1) == 6 and S.zustaende(10, 1) == 55 and S.zustaende(10, 3) == 52


def test_handwert_sis_dauer_n2():
    """N = 2, R0 = 2: b1 = 2·1·1/2 = 1, d1 = 1, d2 = 2. D2 = 1/2, D1 = (1 + 1·1/2)/1 = 3/2: E[T1] = 3/2, E[T2] = 3/2 + 1/2 = 2."""
    et = SIS.erwartete_dauer(2, 2.0)
    assert et[1] == pytest.approx(1.5, abs=1e-14) and et[2] == pytest.approx(2.0, abs=1e-14) and et[0] == 0.0


def test_handwert_gleichung():
    """R0 = 2: z = 1 − exp(−2z) hat die Wurzel 0,79681 (Wert der Standardliteratur zur Endgrößengleichung); mit i0 = 0,001 wird sie 0,7972."""
    assert G.endgroesse(2.0) == pytest.approx(0.79681, abs=6e-6)
    assert G.endgroesse(2.0, 0.001) == pytest.approx(0.7972, abs=6e-5)
    assert G.endgroesse(1.5) == pytest.approx(0.58281, abs=6e-6) and G.endgroesse(3.0) == pytest.approx(0.94048, abs=6e-6)


def test_handwert_anfangsanteil_gehoert_zur_gleichung():
    """R0 = 1,5, I0 = 5, N = 300: mit i0 = 5/300 ist die Wurzel um 0,01 bis 0,03 größer als ohne (die Konstanten der Regel hängen daran)."""
    dz = G.endgroesse(1.5, 5 / 300) - G.endgroesse(1.5)
    assert 0.01 < dz < 0.03


def test_handwert_ausbleiben_und_feste_dauer():
    """(1/R0)^I0: R0 = 2, I0 = 1: 1/2; I0 = 3: 1/8. Feste Dauer (Poisson): q = exp(2(q − 1)) hat die Wurzel 0,2032 (R0 = 2), 0,0595 bei R0 = 3."""
    assert G.ausbleiben_verzweigung(2.0, 1) == 0.5 and G.ausbleiben_verzweigung(2.0, 3) == 0.125
    assert G.ausbleiben_feste_dauer(2.0, 1) == pytest.approx(0.2032, abs=6e-5)
    assert G.ausbleiben_feste_dauer(3.0, 1) == pytest.approx(0.0595, abs=6e-5)
    assert G.ausbleiben_feste_dauer(2.0, 2) == pytest.approx(0.2032 ** 2, abs=1e-4)


def test_handwert_sis_naeherungen():
    """R0 = 2: x* = 1/2, c = −1/(R0 − 1) = −1, d = −R0(R0 + 1)/(R0 − 1)³ = −6. N = 100: 1. Ordnung 0,5 − 0,01 = 0,49, 2. Ordnung 0,49 − 6/10000 = 0,4894."""
    assert G.sis_gleichgewicht(2.0) == 0.5
    assert G.sis_erste_ordnung(100, 2.0) == pytest.approx(0.49, abs=1e-15)
    assert G.sis_zweite_ordnung(100, 2.0) == pytest.approx(0.4894, abs=1e-15)
    assert G.sis_gleichgewicht(0.8) == 0.0


def test_handwert_zufallsnetz_r0():
    """G(n,p), ⟨k⟩ = 8, β = 0,2: T = 0,2/1,2 = 1/6, R0 = 8/6 = 1,3333 (die Standardformel β·⟨k⟩ = 1,6 wäre falsch)."""
    assert G.uebertragung(0.2) == pytest.approx(1 / 6, abs=1e-15)
    assert G.r0_zufallsnetz(8, 0.2) == pytest.approx(4 / 3, abs=1e-15)
    z_gnp, z_std = G.endgroesse(G.r0_zufallsnetz(8, 0.2), 0.01), G.endgroesse(8 * 0.2, 0.01)
    assert z_gnp == pytest.approx(0.47329, abs=6e-6) and z_std == pytest.approx(0.65018, abs=6e-6)


def test_handwert_raeuber_beute_eigenwerte():
    """a = 1, κ = 2, c = 1, m = 0,5: x* = 0,5, y* = 0,75; Jacobi-Matrix [[−0,25, −0,5], [0,75, 0]]: Spur −0,25, Determinante 0,375: Eigenwerte −0,125 ± i·√(0,375 − 0,015625) = ±0,5995 i."""
    xs, ys, re, im, periode = G.raeuber_beute_satz1()
    assert xs == 0.5 and ys == 0.75
    assert re == pytest.approx(-0.125, abs=1e-12)
    assert im == pytest.approx(math.sqrt(0.375 - 0.015625), abs=1e-12) and im == pytest.approx(0.5995, abs=6e-5)
    assert periode == pytest.approx(10.48, abs=0.01)


# ---------------------------------------------------------------- Orakel: zweiter Rechenweg
@pytest.mark.parametrize("n,r0,i0", [(6, Fraction(3, 2), 1), (6, Fraction(2), 2), (7, Fraction(3), 1), (7, Fraction(5, 4), 3), (8, Fraction(2), 1)])
def test_orakel_bruchrechnung_gegen_ebenenweise_kette(n, r0, i0):
    bruch = bruch_verteilung(n, r0, i0)
    assert sum(bruch) == 1
    assert all(bruch[k] == 0 for k in range(i0))
    kette = S.endgroesse_verteilung(n, float(r0), i0)
    assert max(abs(kette[k] - float(bruch[k])) for k in range(n + 1)) < 1e-14


@pytest.mark.parametrize("n,r0,i0", [(60, 2.0, 1), (120, 1.5, 5), (200, 3.0, 2)])
def test_orakel_lfilter_gegen_python_schleife(n, r0, i0):
    pytest.importorskip("scipy")
    a = np.array(S.endgroesse_verteilung(n, r0, i0))
    b = lfilter_verteilung(n, r0, i0)
    assert np.abs(a - b).max() < 1e-13 and abs(a.sum() - 1.0) < 1e-12


def test_kette_ist_eine_verteilung():
    p = S.endgroesse_verteilung(300, 2.0, 3)
    assert min(p) >= 0.0 and sum(p) == pytest.approx(1.0, abs=1e-12) and all(p[k] == 0.0 for k in range(3))


@pytest.mark.parametrize("n,r0,i0,pout,zout,fehler", [
    (300, 2.0, 1, 0.49338, 0.790367, -7.583e-3),
    (1000, 2.0, 1, 0.49793, 0.795375, -1.779e-3),
    (1000, 1.5, 5, 0.85585, 0.579226, -9.077e-3),
    (1000, 1.1, 1, 0.09344, 0.235431, +5.096e-2),
])
def test_orakel_kette_gegen_feste_werte(n, r0, i0, pout, zout, fehler):
    """Hier nur Rechenwege-Vergleich, deshalb Stufe „nachgerechnet“, kein Beleg für die Aussage."""
    pa, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, r0, i0), n, 0.10)
    assert pa == pytest.approx(pout, abs=2e-5) and m == pytest.approx(zout, abs=2e-5)
    assert m - G.endgroesse(r0, i0 / n) == pytest.approx(fehler, abs=2e-5)


def test_orakel_endgroesse_bisektion_gegen_fixpunkt():
    for r0 in (1.1, 1.5, 2.0, 3.0, 5.0, 10.0):
        for i0 in (0.0, 0.001, 0.05):
            assert G.endgroesse(r0, i0) == pytest.approx(bisektion(r0, i0), abs=1e-9)


def test_orakel_sis_dauer_gegen_lineares_system():
    for n, r0 in [(20, 1.5), (20, 2.0), (40, 2.0), (40, 3.0)]:
        et = SIS.erwartete_dauer(n, r0)
        lin = sis_dauer_linear(n, r0)
        assert max(abs(lin[i - 1] / et[i] - 1.0) for i in range(1, n + 1)) < 1e-8


def test_orakel_qsd_gegen_nicht_symmetrisierte_zerlegung():
    for n, r0 in [(20, 1.5), (40, 2.0), (80, 3.0)]:
        nu, mittel = SIS.quasistationaer(n, r0)
        nu2, _lam = sis_qsd_dicht(n, r0)
        assert nu.sum() == pytest.approx(1.0, abs=1e-12) and nu.min() >= 0.0
        assert np.abs(nu - nu2).max() < 1e-8
        assert mittel == pytest.approx(float(np.sum(nu2 * np.arange(1, n + 1)) / n), abs=1e-9)


def test_orakel_perkolationsformel_gegen_gleichung_und_paarnaeherung():
    """G(n,p): Poisson-Perkolation ist die Endgrößengleichung mit R0 = ⟨k⟩·T; auf dem regulären Netz stimmt das Runge-Kutta der Paarnäherung mit der Perkolationsformel überein."""
    for c, t in [(8.0, 0.1), (8.0, 0.2), (4.0, 0.3)]:
        assert G.perkolation_poisson(c, t, 0.01) == pytest.approx(G.endgroesse(c * t, 0.01), abs=1e-9)
    beta = 0.3
    assert paar_ode(4, beta, 0.01) == pytest.approx(G.perkolation_regulaer(4, G.uebertragung(beta), 0.01), abs=2e-6)


def test_werte_der_perkolation_gegen_feste_werte():
    """Perkolationsformel k = 4 und die Standardgleichung auf G(n,p): sie liegt um mehr als 0,17 daneben."""
    for k, beta, ziel in [(4, 0.3, 0.03829), (4, 0.6, 0.44142), (4, 1.0, 0.85808), (8, 0.2, 0.38790)]:
        assert G.perkolation_regulaer(k, G.uebertragung(beta), 0.01) == pytest.approx(ziel, abs=6e-6)
    assert G.endgroesse(8 * 0.2, 0.01) - G.perkolation_poisson(8.0, G.uebertragung(0.2), 0.01) > 0.17


def test_orakel_einzelne_bitgleich_dem_skalargenerator():
    """Die Feldversion (viele Läufe zugleich) gibt Lauf für Lauf dieselben Endgrößen und Ereigniszahlen wie ein Einzellauf mit dem Skalar-SplitMix64."""
    for seed in (0, 2026):
        final, nev = E.endgroessen(seed, 60, 2.0, 2, 40)
        ref = [einzellauf(seed, a, 60, 2.0, 2, E.STRIDE) for a in range(40)]
        assert final.tolist() == [r[0] for r in ref] and nev.tolist() == [r[1] for r in ref]


def test_lauf_haengt_nicht_von_der_laeufezahl_ab():
    a, _ = E.endgroessen(7, 80, 2.0, 1, 10)
    b, _ = E.endgroessen(7, 80, 2.0, 1, 50)
    assert a.tolist() == b[:10].tolist()


def test_einzelne_gegen_exakte_kette_innerhalb_von_vier_standardfehlern():
    """4000 Läufe (Zufalls-Seed 2026) bei N = 100, R0 = 2, I0 = 1: Anteil Ausbleiben und Mittel im Ausbruch gegen die exakte Kette."""
    final, _ = E.endgroessen(2026, 100, 2.0, 1, 4000)
    pa, m, se, _unb, _se = E.auswertung(final, 100)
    pa_ex, m_ex, _sd = S.im_ausbruch(S.endgroesse_verteilung(100, 2.0, 1), 100)
    se_p = math.sqrt(pa_ex * (1 - pa_ex) / 4000)
    assert abs(pa - pa_ex) < 4 * se_p
    assert abs(m - m_ex) < 4 * se


# ---------------------------------------------------------------- Eigenschaften
def test_dauer_waechst_mit_n_und_ist_positiv_und_endlich_bei_kleinem_n():
    prev = 0.0
    for n in range(10, 80, 5):
        t = SIS.dauer_vom_gleichgewicht(n, 2.0)
        assert t > prev and math.isfinite(t)
        prev = t


def test_dauer_ueberlauf_gibt_inf_statt_fehler():
    t = SIS.dauer_vom_gleichgewicht(640, 10.0)
    assert t == float("inf") or t > 1e300


def test_n_max_waechst_mit_dem_budget_und_faellt_mit_r0():
    for r0 in (1.5, 2.0, 3.0):
        werte = [SIS.n_max(r0, b) for b in (1.6e6, 3e7, 4.8e8, 2.82e9)]
        assert werte == sorted(werte) and werte[0] < werte[-1]
    assert SIS.n_max(1.5, 3e7) > SIS.n_max(2.0, 3e7) > SIS.n_max(3.0, 3e7)
    assert SIS.n_max(2.0, 1.0) == 0


def test_n_max_gegen_die_werte_der_regel_tabelle():
    """Budget 3·10⁷, 4,8·10⁸, 2,82·10⁹ Lauf-Schritte, 100 Läufe, R0 = 1,5 / 2 / 3: die Tabelle der README (aus dieser Rechnung, nicht aus den Schwesterdemos)."""
    for budget, soll in [(3e7, (102, 45, 23)), (4.8e8, (139, 59, 29)), (2.82e9, (163, 68, 33))]:
        assert tuple(SIS.n_max(r0, budget) for r0 in (1.5, 2.0, 3.0)) == soll


def test_lauf_schritte_je_lauf():
    """R0 = 2, N = 68: 2,518·10⁷ Lauf-Schritte je Lauf (Λ = N·(R0 + 1)²/(4·R0), E[T] am gerundeten Gleichgewicht)."""
    assert SIS.lauf_schritte(68, 2.0) / 2.518e7 == pytest.approx(1.0, abs=2e-3)


def test_sis_mittelwert_liegt_unter_der_gleichung_ab_n20_r0_15():
    for r0 in (1.5, 2.0, 3.0, 4.0):
        for n in (20, 30, 60, 100):
            assert SIS.quasistationaer(n, r0)[1] < G.sis_gleichgewicht(r0)
    assert SIS.quasistationaer(3, 2.0)[1] > 0.5     # bei kleinem N kehrt sich das Vorzeichen um


def test_sis_n_quadrat_fehler_der_ersten_ordnung():
    """N = 640: N²·(E − 1. Ordnung) liegt nahe dem zweiten Glied −R0(R0 + 1)/(R0 − 1)³ (6 %)."""
    for r0 in (1.5, 2.0, 3.0):
        e = SIS.quasistationaer(640, r0)[1]
        d = -r0 * (r0 + 1.0) / (r0 - 1.0) ** 3
        assert abs(640 ** 2 * (e - G.sis_erste_ordnung(640, r0)) / d - 1.0) < 0.06


def test_unbedingt_gegen_bedingt():
    """Ausbleiben 0,5021 gegen 0 der Gleichung (Fehler 0,50) und der unbedingte Fehler 0,40: zwei verschiedene Größen (R0 = 2, I0 = 1, N = 1000)."""
    p = S.endgroesse_verteilung(1000, 2.0, 1)
    pa, m, sd = S.im_ausbruch(p, 1000)
    unb = S.unbedingtes_mittel(p, 1000)
    assert 1.0 - pa == pytest.approx(0.5021, abs=6e-5)
    assert unb - G.endgroesse(2.0, 0.001) == pytest.approx(-0.4001, abs=2e-3)
    assert 1.0 - pa > abs(unb - G.endgroesse(2.0, 0.001)) + 0.09
    assert sd == pytest.approx(0.02938, abs=1e-4)
