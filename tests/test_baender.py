"""Die Zahlen der Schwester-Demos (mfv_bands.json): jedes Zitat steht wörtlich in deren README (übersprungen, wenn der Ordner nicht da ist),
und die Zahlen, die diese Demo selbst nachrechnen kann, stimmen mit denen der Schwester-Demos überein (Abgleich der Voraussetzungen)."""

import json
from pathlib import Path

import pytest

import mfv_gleichung as G
import mfv_sir as S
import mfv_sis as SIS
import mfv_wegweiser as W

ORT = Path(__file__).resolve().parent.parent
BAENDER = W.BAENDER


def test_jedes_band_hat_demo_bedingung_wert_und_zitat():
    for key, b in BAENDER.items():
        assert set(b) == {"demo", "bedingung", "wert", "zitat"} and all(b.values()), key
    roh = json.loads((ORT / "mfv_bands.json").read_text(encoding="utf-8"))
    assert "_hinweis" in roh and len(BAENDER) == len(roh) - 1


@pytest.mark.parametrize("key", sorted(BAENDER))
def test_zitat_steht_wörtlich_in_der_readme_der_schwester_demo(key):
    b = BAENDER[key]
    readme = ORT.parent / b["demo"] / "README.md"
    if not readme.exists():
        pytest.skip(f"{b['demo']} nicht ausgecheckt")
    assert b["zitat"] in readme.read_text(encoding="utf-8"), (key, b["demo"])


def test_jedes_band_wird_vom_wegweiser_gebraucht():
    quelltext = (ORT / "mfv_wegweiser.py").read_text(encoding="utf-8")
    for key in BAENDER:
        assert f"'{key}'" in quelltext or f'"{key}"' in quelltext, f"Band {key} wird nirgends benutzt"


# ---------------------------------------------------------------- Abgleich mit eigener Rechnung (gleiche Voraussetzungen)
def test_stueck1_fehler_n100_und_n1000_in_prozent_der_gleichung():
    """mittelfeld-sir-demo: R0 = 2, I0 = 1, θ = 10 %: N = 100: −5,96 %, N = 1.000: −0,22 % der Gleichung (Gleichung mit i0 = I0/N)."""
    for n, soll in ((100, -5.96), (1000, -0.22)):
        pa, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, 2.0, 1), n)
        z = G.endgroesse(2.0, 1.0 / n)
        assert round(100.0 * (m - z) / z, 2) == soll, n


def test_stueck2_ausbleiben_n10000_gegen_eingefrorene_tabelle():
    """ausbruch-bleibt-aus-demo: N = 10.000, I0 = 1: exakt 66,73 / 50,02 / 33,34 % bei R0 = 1,5 / 2 / 3 (Grenzwert 1/R0): der Betrag der Abweichung stimmt mit der eingefrorenen Tabelle."""
    import mfv_evaluation as ev
    zellen = ev.eingefroren()["e2"]["zellen"]
    for r0, soll in ((1.5, 0.6673), (2.0, 0.5002), (3.0, 0.3334)):
        z = [c for c in zellen if c["r0"] == r0 and c["i0"] == 1 and c["n"] == 10000][0]
        assert abs(z["fehler_ausbleiben"] - abs(soll - 1.0 / r0)) < 6e-5, r0


def test_stueck2_i0_5_n1000_r0_1_5():
    """exakt 14,41 % Ausbleiben gegen den Grenzwert 13,17 % (N = 1000, I0 = 5, R0 = 1,5)."""
    pa, _, _ = S.im_ausbruch(S.endgroesse_verteilung(1000, 1.5, 5), 1000)
    assert round(100 * (1 - pa), 2) == 14.41 and round(100 * 1.5 ** -5, 2) == 13.17


def test_stueck5_rechengrenze_gleiche_zahlen():
    """quasizyklen-aussterben-demo: 100 Läufe bis zum Aussterben, R0 = 2: größtes N 31 / 45 / 59 bei 1,6·10⁶ / 3·10⁷ / 4,8·10⁸ Lauf-Schritten; bei 1,6·10⁶ für R0 = 1,2 / 1,5 / 2 / 3 / 5: 160 / 63 / 31 / 16 / 10."""
    assert [SIS.n_max(2.0, b) for b in (1.6e6, 3e7, 4.8e8)] == [31, 45, 59]
    assert [SIS.n_max(r0, 1.6e6) for r0 in (1.2, 1.5, 2.0, 3.0, 5.0)] == [160, 63, 31, 16, 10]


def test_stueck5_eigenwerte_der_gleichung():
    _, _, re, im, periode = G.raeuber_beute_satz1()
    assert (round(re, 3), round(im, 4), round(periode, 2)) == (-0.125, 0.5995, 10.48)


@pytest.mark.parametrize("r0,n0", [(1.5, 139), (2.0, 48), (3.0, 19), (5.0, 9), (10.0, 2)])
def test_stueck6_genuegt_dauerhaft_ab_n(r0, n0):
    """korrektur-endliches-n-demo: Lücke ≤ 5 % von x* (relativ!) dauerhaft ab N = 139 / 48 / 19 / 9 / 2: unter n0 − 1 nicht, ab n0 bis 300 (Stichprobe der Schrittweite 7 und die ersten zehn N) schon."""
    xs = G.sis_gleichgewicht(r0)

    def luecke(n):
        return abs(SIS.quasistationaer(n, r0)[1] - xs) / xs

    if n0 > 2:
        assert luecke(n0 - 1) > 0.05
    for n in sorted(set(list(range(n0, n0 + 10)) + list(range(n0, 301, 7)) + [300])):
        assert luecke(n) <= 0.05 + 1e-12, (r0, n)
