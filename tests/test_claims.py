"""Jede Zahl der README (Abschnitte Befunde, Ehrliche Grenzen, Abgrenzung) wird hier nachgerechnet, mit ihrer Bedingung; Zahlen der Schwester-Demos stehen wörtlich in mfv_bands.json.

Zwei Wächter am Ende: (1) jede Befund-Zahl steht im Text der README, (2) jede Zahl im Text der README ist eine geprüfte Zahl, eine Bedingung (Eingabewert) oder eine Zahl der Schwester-Demos.
Zahlen, die nur im Abschnitt „Verifikation“, in der Dateistruktur oder im Fuß stehen, zählen nicht (Testzahl: `tools/readme_test_counts.py`)."""

import json
import math
import re
import sys
from pathlib import Path

import pytest

import mfv_evaluation as ev
import mfv_gleichung as G
import mfv_regel as R
import mfv_sir as S
import mfv_sis as SIS

ORT = Path(__file__).resolve().parent.parent
README = (ORT / "README.md").read_text(encoding="utf-8")
sys.path.insert(0, str(ORT / "tools"))


def de(x, stellen):
    return f"{x:.{stellen}f}".replace(".", ",")


def vorz(x, stellen):
    return ("+" if x >= 0 else "−") + de(abs(x), stellen)


def im_text(*teile):
    for t in teile:
        assert t in README, f"nicht in der README: {t!r}"


def _e2():
    return ev.eingefroren()["e2"]["maxima"]


MITTEL_MAX = {"1.5": 12.06, "1.75": 7.58, "2.0": 5.15, "3.0": 0.98, "4.0": 0.33, "5.0": 0.15}
AUSBL_MAX = {"1.5": 13.25, "1.75": 5.32, "2.0": 2.92, "3.0": 0.81, "4.0": 0.46, "5.0": 0.32}


def test_maxima_der_fehler():
    """Exakte Kette, Ausbruch = Endgröße ≥ 10 % von N, Gleichung mit i0 = I0/N, I0 = 1 … 5, N = 100 … 3000 (zehn Werte)."""
    e2 = ev.eingefroren()["e2"]
    assert "N = 100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 3000" in e2["bedingung"] and "I0 = 1 … 5" in e2["bedingung"]
    for r0, soll in MITTEL_MAX.items():
        assert round(_e2()[r0]["mittel"], 2) == soll, r0
    for r0, soll in AUSBL_MAX.items():
        assert round(_e2()[r0]["ausbleiben"], 2) == soll, r0
    im_text("Auf diesem Raster höchstens 12,06 bei R0 = 1,5, 7,58 bei 1,75, 5,15 bei 2, 0,98 bei 3, 0,33 bei 4 und 0,15 bei 5",
            "Auf diesem Raster höchstens 13,25 bei R0 = 1,5, 5,32 bei 1,75, 2,92 bei 2, 0,81 bei 3, 0,46 bei 4 und 0,32 bei 5")


def test_zwischen_den_raster_n_liegen_einzelne_werte_hoeher():
    """Aussagenprüfung 2026-12-20: „höchstens“ gilt nur auf den zehn Raster-N; bei R0 = 1,75, I0 = 3, N = 110 (Python-Kette der Demo) liegt N·|Fehler| über dem Raster-Maximum 7,58."""
    _, m, _ = S.im_ausbruch(S.endgroesse_verteilung(110, 1.75, 3), 110)
    wert = 110 * abs(m - G.endgroesse(1.75, 3 / 110))
    assert de(wert, 2) == "7,60" and wert > _e2()["1.75"]["mittel"]
    im_text("Zwischen den Raster-N liegen einzelne Werte etwas höher, zum Beispiel 7,60 bei R0 = 1,75, I0 = 3, N = 110")


def test_maxima_der_beiden_kleinen_zellen_frisch_gerechnet():
    """R0 = 1,5: 12,06 bei I0 = 5, N = 300; R0 = 2: 5,15 bei I0 = 3, N = 100 (Python-Kette der Demo, nicht die scipy-Tabelle)."""
    for r0, i0, n, soll in ((1.5, 5, 300, 12.06), (2.0, 3, 100, 5.15)):
        _, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, r0, i0), n)
        assert round(n * abs(m - G.endgroesse(r0, i0 / n)), 2) == soll
        assert _e2()[str(r0)]["mittel_bei"] == [i0, n]


def test_schwellen_ueber_den_maxima():
    assert R.C_END == {1.5: 14.0, 2.0: 6.0, 3.0: 1.2, 5.0: 0.2} and R.C_Q == {1.5: 15.0, 2.0: 3.5, 3.0: 1.0, 5.0: 0.4}
    reserve = {"mittel": {}, "ausbleiben": {}}
    for schl, tab in (("mittel", R.C_END), ("ausbleiben", R.C_Q)):
        zeilen = {}
        for r0, d in _e2().items():
            zeilen[R.zeile(tab, float(r0))] = max(zeilen.get(R.zeile(tab, float(r0)), 0.0), d[schl])
        assert set(zeilen) == set(tab)
        for k, mx in zeilen.items():
            assert tab[k] > mx
            reserve[schl][k] = 100.0 * (tab[k] / mx - 1.0)
    m = [round(reserve["mittel"][k], 1) for k in sorted(R.C_END)]
    a = [round(reserve["ausbleiben"][k], 1) for k in sorted(R.C_Q)]
    assert m == [16.1, 16.6, 22.6, 37.1] and a == [13.2, 19.9, 23.2, 24.8]
    assert round(min(m + a)) == 13 and round(max(m + a)) == 37
    im_text("Mittel: 14 / 6 / 1,2 / 0,2 für R0 ≥ 1,5 / 2 / 3 / 5; Ausbleiben: 15 / 3,5 / 1 / 0,4",
            "13,2 % bis 37,1 %", "Mittel: 16,1 / 16,6 / 22,6 / 37,1 %; Ausbleiben: 13,2 / 19,9 / 23,2 / 24,8 %")
    assert "13 bis 37 % Reserve" in (ORT / "app.py").read_text(encoding="utf-8")


def test_ohne_anfangsanteil():
    """R0 = 1,5, I0 = 5, N = 300: mit i0 = I0/N 12,06, ohne i0 (Anteil 0) 6,75."""
    _, m, _ = S.im_ausbruch(S.endgroesse_verteilung(300, 1.5, 5), 300)
    assert round(300 * abs(m - G.endgroesse(1.5, 5 / 300)), 2) == 12.06 and round(300 * abs(m - G.endgroesse(1.5, 0.0)), 2) == 6.75
    im_text("6,75 statt 12,06")


def test_eine_gleichung_vier_fragen():
    """R0 = 2, I0 = 1, N = 1000; die Rechnung der exakten Kette hängt nicht von Läufen und Zufalls-Seed ab."""
    f = ev.analyse_fuenf_fragen(1000, 2.0, 1, 50, 2026)
    assert de(f.gleichung, 4) == "0,7972" and de(f.mittel_exakt, 4) == "0,7954" and vorz(f.mittel_exakt - f.gleichung, 4) == "−0,0018"
    assert de(1 - f.pa_exakt, 4) == "0,5021" and de(f.unbedingt_exakt, 4) == "0,3971" and de(f.sd_exakt, 4) == "0,0294"
    im_text("Gleichung 0,7972 für das Mittel; exakt im Ausbruch 0,7954 (Fehler −0,0018); Ausbleiben exakt 0,5021, die Gleichung sagt 0; unbedingtes Mittel exakt 0,3971; Streuung im Ausbruch 0,0294")


def test_einzelne_10000_laeufe():
    """Eingefroren, Zufalls-Seed 2026, N = 1000, R0 = 2, I0 = 1; `tests/test_tabellen.py` rechnet die Läufe bitgleich neu."""
    g = ev.eingefroren()["e3"]
    assert (g["laeufe"], g["seed"], g["n"], g["r0"], g["i0"]) == (10000, 2026, 1000, 2.0, 1)
    s = g["sim"]
    assert de(s["mittel_ausbruch"], 4) == "0,7956" and de(s["se_mittel"], 4) == "0,0004" and de(1 - s["p_ausbruch"], 4) == "0,5010"
    assert de(s["unbedingt"], 4) == "0,3981" and de(s["se_unbedingt"], 4) == "0,0040"
    im_text("10.000 Läufe, Zufalls-Seed 2026: Mittel im Ausbruch 0,7956 ± 0,0004, Ausbleiben 0,5010, unbedingtes Mittel 0,3981 ± 0,0040; ± ist der Standardfehler, und es ist ein einziger Zufalls-Seed")


def test_kleines_r0():
    pytest.importorskip("scipy")
    import mfv_tabellen as T
    n, r0 = 1000, 1.3
    _, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, r0, 1), n)
    assert vorz(m - G.endgroesse(r0, 1 / n), 4) == "−0,0121"
    fehler = {}
    for n in (100, 1000, 3000):
        _, m, _ = S.im_ausbruch(T.kette(n, 1.2, 1), n)
        fehler[n] = m - G.endgroesse(1.2, 1 / n)
    assert [vorz(fehler[n], 4) for n in (100, 1000, 3000)] == ["+0,0026", "+0,0003", "−0,0025"]
    im_text("Bei R0 = 1,3, N = 1000, I0 = 1 liegt der Fehler bei −0,0121; bei R0 = 1,2 ist er +0,0026 (N = 100) und +0,0003 (N = 1000), bei N = 3000 aber −0,0025")


def test_theta():
    """R0 = 1,5, N = 1000, I0 = 1: Mittel im Ausbruch mit θ = 2 % gegen θ = 10 %."""
    verteilung = S.endgroesse_verteilung(1000, 1.5, 1)
    _, m2, _ = S.im_ausbruch(verteilung, 1000, 0.02)
    _, m10, _ = S.im_ausbruch(verteilung, 1000, 0.10)
    assert de(abs(m2 - m10), 3) == "0,027" and abs(m2 - m10) > 2 * 0.01
    im_text("θ = 2 % statt 10 % das Mittel im Ausbruch um 0,027, mehr als das Doppelte von τ = 0,01")


def test_rechengrenze():
    """100 Läufe bis zum Aussterben im Budget (Lauf-Schritte = E[T]·N·(R0 + 1)²/(4·R0) je Lauf), exakte Dauer."""
    budgets = (1.6e6, 3e7, 4.8e8, 2.82e9)
    soll = {1.5: (63, 102, 139, 163), 2.0: (31, 45, 59, 68), 3.0: (16, 23, 29, 33)}
    for r0, werte in soll.items():
        assert tuple(SIS.n_max(r0, b) for b in budgets) == werte
    im_text("63 / 31 / 16 für R0 = 1,5 / 2 / 3; bei 3·10⁷: 102 / 45 / 23; bei 4,8·10⁸: 139 / 59 / 29; bei 2,82·10⁹: 163 / 68 / 33")
    # Das Kostenmaß ist die Zahl der Schritte der gleichmäßigten Kette mit der Höchstrate Λ = N(R0 + 1)²/(4·R0), nicht die Ereigniszahl einer Gillespie-Simulation (Aussagenprüfung 2026-12-20).
    for n, r0 in ((31, 2.0), (63, 1.5)):
        assert SIS.lauf_schritte(n, r0) == pytest.approx(SIS.dauer_vom_gleichgewicht(n, r0) * n * (r0 + 1.0) ** 2 / (4.0 * r0))
    im_text("Höchstrate Λ = N(R0 + 1)²/(4·R0)", "die Grenzen gelten also für dieses Kostenmaß")


def test_sis_zustand_und_dauer():
    s = ev.analyse_sis(60, 2.0, 1_600_000)
    assert f"{s.dauer / 1e4:.2f}".replace(".", ",") == "7,55" and de(s.mittel, 4) == "0,4811" and s.xs == 0.5
    assert SIS.start_zustand(60, 2.0) == 30 and s.dauer == SIS.erwartete_dauer(60, 2.0)[30]   # Start am gerundeten Gleichgewicht I = 30
    im_text("ab I = 30 (dem gerundeten Gleichgewicht) im Mittel 7,55·10⁴ Genesungsdauern bis zum Aussterben", "0,4811 liegt unter x* = 0,5")


def test_sis_faktor():
    """Eingefroren (Raster R0 × τ, N = 20 … 2000, nur Zellen mit 2·N0 ≤ 2000); Neurechnung durch `tools/mfv_tabellen.py --check`."""
    f = ev.eingefroren()["e5"]["faktor_noetig"]
    assert (de(f["gleichung"], 2), de(f["erste_ordnung"], 2)) == ("1,23", "1,20") and max(f.values()) < R.F_SIS
    im_text("1,23-fachen (Gleichung) bzw. 1,20-fachen (erste Ordnung)", "R0 = 1,5 bis 5 (zehn Werte) × τ = 0,03 / 0,01 / 0,003 mit N von 20 bis 2000")


def test_regelprobe_neue_zellen():
    neu = ev.eingefroren()["e5"]["neu"]
    z = lambda k: (neu[k]["paare"], neu[k]["treffer"], neu[k]["fehlalarm"], neu[k]["verpasst"], neu[k]["immer_falsch"])  # noqa: E731
    assert z("r1") == (100, 65, 0, 35, 1) and z("r2") == (98, 62, 0, 36, 0) and z("sis_gleichung") == (44, 36, 0, 8, 6) and z("sis_erste_ordnung") == (30, 25, 0, 5, 2)
    im_text("Mittel: 100 Paare, 65 Treffer, 0 Fehlalarme, 35 verpasst; Ausbleiben: 98 Paare, 62 Treffer, 0 Fehlalarme, 36 verpasst; SIS-Gleichung: 44 Paare, 36 Treffer, 0 Fehlalarme, 8 verpasst; "
            "SIS erste Ordnung: 30 Paare, 25 Treffer, 0 Fehlalarme, 5 verpasst",
            "in 35 von 100 Paaren (Mittel)", "(65 gegen 99 richtige Paare beim Mittel)")
    assert neu["r1"]["paare"] - neu["r1"]["immer_falsch"] == 99 and neu["r1"]["treffer"] == 65


def test_rueckschau_und_grosse_raster_zahlen():
    e5 = ev.eingefroren()["e5"]
    assert e5["rueckschau"]["r1_angepasst"]["paare"] == 36 and e5["rueckschau"]["r2_angepasst"]["paare"] == 36
    assert e5["rueckschau"]["sis_gleichung_angepasst"]["paare"] == 27 and e5["rueckschau"]["sis_erste_ordnung_angepasst"]["paare"] == 27
    g, a = e5["gross"]["r1_angepasst"], e5["gross"]["r1_erste_fassung"]
    assert (g["paare"], g["treffer"], g["fehlalarm"], g["verpasst"]) == (351, 269, 0, 82) and (a["paare"], a["fehlalarm"]) == (345, 1)
    im_text("(36 Paare für R1 und R2, 27 für die angepassten SIS-Regeln)", "351 Paare für das Mittel mit 269 Treffern, 0 Fehlalarmen, 82 verpassten gegen 345 Paare mit 1 Fehlalarm der ersten Fassung")


def test_gegenfaelle():
    g = ev.eingefroren()["e5"]["gegenfaelle"]
    assert len(g) == 7 and all(x["erste_fassung"] == "genuegt" and x["angepasst"] == "nicht" and x["fehler"] > x["tau"] for x in g)
    erster = g[0]
    assert (erster["r0"], erster["i0"], erster["n"], erster["tau"], de(erster["fehler"], 4)) == (2.0, 3, 100, 0.05, "0,0515")
    # Die sieben Gegenfälle sind die als Pflichttests festgehaltenen Zellen, nicht die Gesamtzahl der Fehlalarme der ersten Fassung (große Raster: 1, 1, 185 und 72, siehe Zählungen).
    e5 = ev.eingefroren()["e5"]["gross"]
    assert [e5[k]["fehlalarm"] for k in ("r1_erste_fassung", "r2_erste_fassung", "sis_gleichung_erste_fassung", "sis_erste_ordnung_erste_fassung")] == [1, 1, 185, 72]
    im_text("in mehreren Zellen „genügt“", "sieben davon sind als Pflichttests festgehalten", "R0 = 2, I0 = 3, N = 100, τ = 0,05 mit Fehler 0,0515")


def test_abgrenzung_bedingungen_der_schwester_zahlen_stehen_in_mfv_bands():
    """Aussagenprüfung 2026-12-20: Bedingungen, die in der README-Zelle stehen, kommen aus `mfv_bands.json`."""
    roh = json.loads((ORT / "mfv_bands.json").read_text(encoding="utf-8"))
    assert "40 Ausbruchsläufe, Zufalls-Seed 2026" in roh["s1_gipfel"]["bedingung"] and "I0 = 1" in roh["s1_gipfel"]["wert"]
    assert "vier Zellen mit Formelwert unter 0,45" in roh["s4_n"]["bedingung"]
    assert "ganze N bis 300" in roh["s6_genuegt"]["bedingung"]
    assert "N → ∞" in roh["s2_fest"]["bedingung"]
    im_text("(I0 = 1, 40 Ausbruchsläufe, Zufalls-Seed 2026; Messung der Schwester-Demo)", "in den vier Zellen mit Formelwert unter 0,45", "ganze N bis 300", "im Grenzfall N → ∞: 20,32 %")


def test_torus_gleichung_mit_r0_gleich_k_mal_t_und_standardgleichung():
    """4er-Torus, T = 0,30: R0 = ⟨k⟩·T = 1,2 gibt 0,3137 (Perkolationsform); die Standardgleichung mit R0 = β·⟨k⟩, β = T/(1 − T), gibt rund 0,70."""
    assert de(G.endgroesse(4 * 0.30), 4) == "0,3137"
    assert de(G.endgroesse(4 * 0.30 / (1.0 - 0.30)), 2) == "0,70"
    im_text("0,3137 der Gleichung mit R0 = ⟨k⟩·T = 1,2 (die Standardgleichung mit β·⟨k⟩ gäbe 0,70)")


# ---------------------------------------------------------------- Schwester-Zahlen: jede steht in einem Zitat von mfv_bands.json
def _baender_text():
    roh = json.loads((ORT / "mfv_bands.json").read_text(encoding="utf-8"))
    return " ".join(f"{b['zitat']} {b['wert']}" for k, b in roh.items() if k != "_hinweis")


SCHWESTER_ZAHLEN = ("−5,96 %", "−0,22 %", "1,79 ± 0,20", "66,73 %", "50,02 %", "33,34 %", "20,32 %", "0,0001", "0,3137", "9,4 %", "20,5 %", "−0,125 ± 0,5995", "31 bei 1,6·10⁶ Lauf-Schritten, 45 bei 3·10⁷, 59 bei 4,8·10⁸", "139 / 48 / 19 / 9 / 2")


@pytest.mark.parametrize("zahl", SCHWESTER_ZAHLEN)
def test_schwester_zahl_steht_in_einem_zitat(zahl):
    assert zahl in README
    text = re.sub(r"-(?=\d)", "−", _baender_text())
    assert zahl.replace(" %", "") in text.replace(" %", "") or zahl in text


# ---------------------------------------------------------------- Wächter über alle Zahlen der README
ZAHL = re.compile(r"(?<![A-Za-z0-9_.,*^−-])\d[\d.,]*\d|(?<![A-Za-z0-9_.,*^−-])\d")
GEPRUEFT_ZAHLEN = set()
for _satz in (
    "12,06 7,58 5,15 0,98 0,33 0,15 13,25 5,32 2,92 0,81 0,46 0,32 14 6 1,2 0,2 15 3,5 1 0,4 16,1 16,6 22,6 37,1 13,2 19,9 23,2 24,8 6,75",
    "0,5 0,7972 0,7954 0,0018 0,5021 0,3971 0,0294 0,7956 0,0004 0,5010 0,3981 0,0040 0,0121 0,0026 0,0003 0,0025 0,027",
    "63 31 16 102 45 23 139 59 29 163 68 33 7,55 0,4811 1,23 1,20 100 65 0 35 98 62 36 44 8 30 5 25 351 269 82 345 0,0515 7 99 7,60 27 0,70",
    "−5,96 −0,22 1,79 0,20 66,73 50,02 33,34 20,32 0,0001 0,3137 9,4 20,5 0,125 0,5995 48 19 9",
):
    GEPRUEFT_ZAHLEN.update(_satz.split())
BEDINGUNGEN = {   # Eingabewerte und Namen, keine Ergebnisse
    "0", "1", "2", "3", "4", "5", "10", "20", "60", "1,5", "1,6", "1,75", "1,3", "0,05", "0,03", "0,01", "0,003", "10.000", "1.000", "100", "150", "200", "300", "500", "700", "1000", "1500", "2000",
    "3000", "256", "0,30", "2026", "1,6·10⁶", "3·10⁷", "4,8·10⁸", "2,82·10⁹", "2,82", "4,8", "1927", "2008", "110", "40", "0,45",
}


def _pruefabschnitte():
    teile = re.split(r"^## ", README, flags=re.M)
    gewaehlt = [t for t in teile if t.startswith(("Warum", "Modell", "Methodik", "Befunde", "Ehrliche Grenzen", "Abgrenzung", "Bewusst nicht"))]
    return "\n".join(gewaehlt)


def test_kein_ungeprueftes_zahlwort_im_readme_text():
    text = _pruefabschnitte()
    fremd = sorted({m.group(0) for m in ZAHL.finditer(text)} - GEPRUEFT_ZAHLEN - BEDINGUNGEN)
    assert fremd == [], f"Zahlen ohne Prüfung oder Bedingung: {fremd}"


def test_jede_geprueft_gelistete_zahl_steht_im_text():
    text = _pruefabschnitte().replace("−", "").replace("−", "")
    fehlt = sorted(z.replace("−", "") for z in GEPRUEFT_ZAHLEN if z.replace("−", "") not in text)
    assert fehlt == [], f"gelistet, aber nicht im README-Text: {fehlt}"


def test_readme_nennt_keine_planungswoerter_und_keine_mutation():
    for wort in ("Stück", "Phase 0", "Standardfall", "Vormessung", "Mutation", "TO" + "DO", "TEST" + "ZAHL"):
        assert wort not in README, wort
    assert README.count("Mittelfeld") >= 1 and README.index("Mittelfeld") < README.index("## Warum dieses Problem")
