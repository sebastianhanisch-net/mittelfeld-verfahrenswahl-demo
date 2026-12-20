"""Wegweiser: jede Voreinstellung gibt die erwartete Regel und das erwartete Urteil, jede Regel R1 bis R12 ist über eine Voreinstellung erreichbar, Eigenschaften der Regeln."""

import math
from dataclasses import replace

import pytest

import mfv_constants as C
import mfv_regel as R
import mfv_wegweiser as W

# Voreinstellung -> (Regel, Urteil, Teilstring im Verfahren)
ERWARTET = {
    "Mittel, N = 1000 (genügt)": ("R1", "genügt", "Gleichung (Mittelfeld)"),
    "Mittel, N = 300 (genügt nicht)": ("R1", "genügt nicht", "exakte Kette"),
    "Mittel, R0 = 1,3 (keine Aussage)": ("R1", "keine Aussage", "exakte Kette"),
    "Ausbleiben, N = 1000": ("R2", "genügt", "(1/R0)^I0 = 0,5000"),
    "Ausbleiben, feste Dauer": ("R2", "genügt nicht", "Poisson"),
    "Verlauf und Gipfelzeit": ("R3", "genügt nicht", "Einzelne"),
    "Streuung und Verteilung": ("R4", "genügt nicht", "exakte Kette"),
    "Gitter": ("R5", "genügt nicht", "Einzelne"),
    "Zufallsnetz G(n,p), k = 8": ("R6", "keine Aussage", "R0 = ⟨k⟩·T = 1,333"),
    "Reguläres Netz, Paarnäherung": ("R6", "keine Aussage", "Paarnäherung"),
    "Netz mit ungleichen Graden": ("R6", "genügt nicht", "Einzelne"),
    "SIS im stabilen Zustand (N = 500)": ("R7", "genügt", "Gleichung (Mittelfeld)"),
    "SIS mit Korrektur (N = 60)": ("R7", "genügt", "1/N-Korrektur"),
    "SIS Aussterben (N = 80)": ("R8", "genügt nicht", "exakte Kette"),
    "Räuber und Beute (Ω = 100)": ("R9", "genügt nicht", "exakte Kette"),
    "Kosten (N = 1000)": ("R10", "keine Aussage", "wählbar"),
    "Sehr großes N mit Zufall": ("R11", "keine Aussage", "Tau-Leaping"),
    "Zwei Abweichungen zugleich": ("R12", "keine Empfehlung", "keine Empfehlung"),
}


def antworten_aus(preset: dict) -> W.Antworten:
    return W.Antworten(frage=preset["frage"], struktur=preset["struktur"], dauer=preset["dauer"], r0=preset["r0"], i0=preset["i0"], n=preset["n"],
                       grad=preset["grad"], tau=preset["tau"], budget=float(preset["budget"]))


def test_jede_voreinstellung_hat_eine_erwartung_und_umgekehrt():
    assert set(ERWARTET) == set(C.PRESETS)


@pytest.mark.parametrize("name", list(ERWARTET))
def test_voreinstellung_gibt_erwartete_regel_und_urteil(name):
    regel, urteil, verfahren = ERWARTET[name]
    e = W.empfehlung(antworten_aus(C.PRESETS[name]))
    assert (e.regel, e.urteil) == (regel, urteil), e.text
    assert verfahren in e.verfahren, e.verfahren
    assert e.art == W.ART[urteil]


def test_zweig_test_jede_regel_ist_ueber_eine_voreinstellung_erreichbar():
    erreicht = {W.empfehlung(antworten_aus(p)).regel for p in C.PRESETS.values()}
    assert erreicht == set(W.ALLE_REGELN)


def test_jede_empfehlung_hat_stufe_fundstelle_kosten_und_text():
    for name, p in C.PRESETS.items():
        e = W.empfehlung(antworten_aus(p))
        assert e.stufe in ("H", "A", "B", "B*", "–"), (name, e.stufe)
        assert e.fundstelle and e.text and e.zaehleinheit and e.verfahren, name
        assert len(e.kosten) == 3, (name, e.kosten)
        assert e.regel in W.ALLE_REGELN
    # nur R12 darf ohne Messung dastehen; keine Regel außer R12 und R1/R2/R3/R4 mit nicht gemessenen Fällen hat Stufe „–“
    assert W.empfehlung(antworten_aus(C.PRESETS["Zwei Abweichungen zugleich"])).stufe == "–"


def test_texte_ohne_planungswoerter_und_ohne_platzhalter():
    verboten = ("Stück", "Phase 0", "Standardfall", "TO" + "DO", "Saatwert", "Vormessung")
    for name, p in C.PRESETS.items():
        e = W.empfehlung(antworten_aus(p))
        for feld in (e.text, e.verfahren, e.fundstelle, *e.kosten):
            assert not any(w in feld for w in verboten), (name, feld)


def test_r12_nur_bei_zwei_abweichungen_nie_bei_einer():
    basis = W.Antworten()
    assert W.empfehlung(replace(basis, struktur=C.STRUKTUR_REGULAER, dauer=C.DAUER_FEST)).regel == "R12"
    assert W.empfehlung(replace(basis, struktur=C.STRUKTUR_REGULAER)).regel == "R6"
    assert W.empfehlung(replace(basis, dauer=C.DAUER_FEST)).regel == "R1"
    # SIS und Räuber-Beute: schon eine Abweichung genügt für „keine Empfehlung“
    for frage in (C.FRAGE_SIS_MITTEL, C.FRAGE_SIS_AUSSTERBEN, C.FRAGE_SCHWINGUNG):
        assert W.empfehlung(replace(basis, frage=frage, struktur=C.STRUKTUR_GITTER)).regel == "R12"
        assert W.empfehlung(replace(basis, frage=frage, dauer=C.DAUER_FEST)).regel == "R12"
    # Kosten und Leiter fragen nicht nach der Struktur
    assert W.empfehlung(replace(basis, frage=C.FRAGE_KOSTEN, struktur=C.STRUKTUR_GITTER, dauer=C.DAUER_FEST)).regel == "R10"


@pytest.mark.parametrize("r0", [1.5, 1.7, 2.0, 2.5, 3.0, 4.0, 5.0, 8.0])
@pytest.mark.parametrize("i0", [1, 3, 5])
def test_regel_ist_monoton_in_n_und_tau(r0, i0):
    """Wächst N oder wächst τ, so wird die Regel nie strenger: einmal „genügt“, immer „genügt“ (Grenze N·τ = C)."""
    for regel in (R.regel_endgroesse, R.regel_ausbleiben):
        for tau in (0.003, 0.01, 0.03, 0.05, 0.1):
            ur = [regel(n, r0, i0, tau) for n in (100, 150, 200, 300, 500, 1000, 3000, 10000, 100000)]
            assert "keine Aussage" not in ur
            ersteres = [u == "genuegt" for u in ur]
            assert ersteres == sorted(ersteres)
        for n in (100, 500, 3000):
            ur = [regel(n, r0, i0, tau) == "genuegt" for tau in (0.003, 0.01, 0.03, 0.05, 0.1)]
            assert ur == sorted(ur)


def test_regel_sis_monoton_und_grenzen():
    for r0 in (1.5, 2.0, 3.0, 5.0):
        for tau in (0.003, 0.01, 0.03, 0.1):
            gl = [R.regel_sis(n, r0, tau)[0] == "genuegt" for n in range(20, 3000, 7)]
            k1 = [R.regel_sis(n, r0, tau)[1] == "genuegt" for n in range(20, 3000, 7)]
            assert gl == sorted(gl) and k1 == sorted(k1)
            if tau <= 0.03:      # dann ist N_Korrektur ≤ N_Gleichung: wo die Gleichung genügt, genügt auch die Korrektur
                assert all(k or not g for g, k in zip(gl, k1))
    assert R.regel_sis(19, 2.0, 0.01) == ("keine Aussage", "keine Aussage")
    assert R.regel_sis(100, 1.4, 0.01) == ("keine Aussage", "keine Aussage")


def test_grenze_der_regeln_liegt_genau_bei_c_durch_tau():
    for r0, c in R.C_END.items():
        tau = 0.003
        n_g = math.ceil(c / tau - 1e-9)
        if n_g <= R.N_MIN:       # R0 = 5: C/τ = 66,7 liegt unter N_MIN = 100, dort schweigt die Regel
            assert R.regel_endgroesse(R.N_MIN, r0, 1, tau) == "genuegt" and R.regel_endgroesse(R.N_MIN - 1, r0, 1, tau) == "keine Aussage"
            continue
        assert R.regel_endgroesse(n_g, r0, 1, tau) == "genuegt" and R.regel_endgroesse(n_g - 1, r0, 1, tau) == "nicht"
    assert R.regel_endgroesse(1000, 2.0, 6, 0.01) == "keine Aussage"      # I0 über 5
    assert R.regel_endgroesse(99, 2.0, 1, 0.5) == "keine Aussage"          # N unter 100
    assert R.regel_endgroesse(1000, 1.49, 1, 0.01) == "keine Aussage"      # R0 unter 1,5
    # eine fremde R0 nimmt die Zeile der nächstkleineren
    assert R.zeile(R.C_END, 2.7) == 2.0 and R.zeile(R.C_END, 9.0) == 5.0 and R.zeile(R.C_Q, 1.5) == 1.5


def test_n_noetig_stimmt_mit_der_regel_ueberein():
    for r0 in (1.5, 2.0, 3.0, 5.0):
        for tau in (0.01, 0.03):
            n = max(R.N_MIN, math.ceil(R.n_noetig_endgroesse(r0, tau)))
            assert R.regel_endgroesse(n, r0, 1, tau) == "genuegt"
            n = max(R.N_MIN, math.ceil(R.n_noetig_ausbleiben(r0, tau)))
            assert R.regel_ausbleiben(n, r0, 1, tau) == "genuegt"
            n = max(R.N_SIS_MIN, math.ceil(R.n_noetig_sis_gleichung(r0, tau)))
            assert R.regel_sis(n, r0, tau)[0] == "genuegt"
            n = max(R.N_SIS_MIN, math.ceil(R.n_noetig_sis_erste_ordnung(r0, tau)))
            assert R.regel_sis(n, r0, tau)[1] == "genuegt"


def test_kosten_zeilen_haben_drei_zeilen_in_zaehleinheiten():
    z = W.kosten_zeilen(W.Antworten(n=100, i0=1))
    assert "Zustände" in z[1] and "5.050" in z[1] and "Ereignisse" in z[2] and "199" in z[2] and "Auswertungen" in z[0]
    zs = W.kosten_zeilen(W.Antworten(n=40), sis=True)
    assert len(zs) == 3 and "Lauf-Schritte" in zs[2]
