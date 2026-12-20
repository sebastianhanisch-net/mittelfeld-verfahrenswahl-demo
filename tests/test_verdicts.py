"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text). Die Tests bauen die Eingaben von Hand (Dataclassen mit festen Zahlen), damit Grenzen und genannte Zahlen geprüft werden, nicht der Zufall."""

from dataclasses import replace

import mfv_evaluation as ev
import mfv_regel as R
import mfv_wegweiser as W

ARTEN = {"success", "warning", "info"}


def _zeilen(*werte):
    return tuple(ev.Zeile2(n, em / n, eq / n, "live") for n, em, eq in werte)


def test_wie_gross_success_wenn_beide_unter_den_schwellen():
    r = ev.WieGross(2.0, 1, 0.01, _zeilen((100, 4.0, 2.0), (1000, 1.8, 2.0)), 6.0, 3.5, ())
    art, text = ev.verdict_wie_gross(r)
    assert art == "success" and "höchstens 4,00 (bei N = 100)" in text and "höchstens 2,00" in text and "N ≥ 600" in text and "N ≥ 350" in text and "1/N" in text


def test_wie_gross_warning_wenn_ein_wert_ueber_der_schwelle_liegt():
    art, text = ev.verdict_wie_gross(ev.WieGross(2.0, 1, 0.01, _zeilen((100, 6.5, 2.0), (1000, 1.0, 1.0)), 6.0, 3.5, ()))
    assert art == "warning" and "über der Schwelle" in text and "6,50" in text
    art, _ = ev.verdict_wie_gross(ev.WieGross(2.0, 1, 0.01, _zeilen((100, 4.0, 3.6), (1000, 1.0, 1.0)), 6.0, 3.5, ()))
    assert art == "warning"                                              # Ausbleiben 3,6 über 3,5
    art, _ = ev.verdict_wie_gross(ev.WieGross(2.0, 1, 0.01, _zeilen((100, 6.0, 3.5)), 6.0, 3.5, ()))
    assert art == "success"                                              # genau auf der Schwelle: genügt


def test_wie_gross_info_wenn_die_regel_schweigt():
    art, text = ev.verdict_wie_gross(ev.WieGross(1.3, 1, 0.01, _zeilen((100, 20.0, 10.0), (1000, 12.0, 9.0)), None, None, ()))
    assert art == "info" and "R0 unter 1,5" in text
    art, text = ev.verdict_wie_gross(ev.WieGross(2.0, 8, 0.01, _zeilen((100, 4.0, 2.0)), 6.0, 3.5, ()))
    assert art == "info" and "I0 über 5" in text


def _fuenf(**kw):
    basis = dict(n=1000, r0=2.0, i0=1, laeufe=200, seed=2026, gleichung=0.7972, pa_exakt=0.4979, mittel_exakt=0.7954, sd_exakt=0.0294, unbedingt_exakt=0.3964, pa_sim=0.5, mittel_sim=0.79,
                 se_mittel=0.003, sd_sim=0.03, unbedingt_sim=0.4, se_unbedingt=0.03, ereignisse_mittel=1000.0, gross=None)
    basis.update(kw)
    return ev.FuenfFragen(**basis)


def test_fuenf_fragen_genuegt_aber_die_einzelnen_sehen_es_nicht():
    art, text = ev.verdict_fuenf_fragen(_fuenf(), 0.01)
    assert art == "success" and "Fehler −0,0018" in text and "genügt für τ = 0,01" in text and "0,5021" in text and "Fehler 0,50" in text and "Fehler −0,40" in text
    assert "über dem Fehler der Gleichung (0,0018)" in text and "das Urteil „genügt“ kommt aus der exakten Kette" in text
    assert "beantwortet die Gleichung nur die Frage nach dem Mittel im Ausbruch (τ = 0,01)" in text


def test_fuenf_fragen_satz_zur_zahl_der_beantworteten_fragen_haengt_von_den_zahlen_ab():
    """Das Ausbleiben (Gleichung sagt 0) und das unbedingte Mittel können bei großem R0 und I0 innerhalb von τ liegen: dann stimmt „nur das Mittel im Ausbruch“ nicht."""
    _, text = ev.verdict_fuenf_fragen(_fuenf(r0=10.0, i0=5, pa_exakt=1.0 - 1.03e-5, unbedingt_exakt=0.7954 - 1.3e-5), 0.01)
    assert "Mittel im Ausbruch, Ausbleiben, unbedingtes Mittel; die Streuung kennt sie nicht" in text and "nur die Frage" not in text
    _, text = ev.verdict_fuenf_fragen(_fuenf(mittel_exakt=0.7672), 0.01)
    assert "keine der vier Fragen im Rahmen von τ = 0,01" in text


def test_fuenf_fragen_warning_wenn_der_fehler_ueber_tau_liegt_und_sicht_der_einzelnen():
    art, text = ev.verdict_fuenf_fragen(_fuenf(mittel_exakt=0.7672, se_mittel=0.001), 0.01)
    assert art == "warning" and "genügt nicht für τ = 0,01" in text and "hier sehen die Einzelnen den Unterschied" in text


def test_sis_verdict_grenze_der_rechengrenze():
    basis = ev.SisAussterben(n=31, r0=2.0, budget=1_600_000, xs=0.5, mittel=0.4693, erste_ordnung=0.4677, dauer=100.0, lauf_schritte=12345.0, n_max=31, nu=(), tabelle=())
    art, text = ev.verdict_sis(basis)
    assert art == "success" and "bis N = 31" in text and "die Dauer aus der exakten Kette braucht nur 31 Rekursionsschritte" in text and "eine andere Zähleinheit als Lauf-Schritte" in text and "trotzdem billiger" not in text and "unter der Gleichung" in text
    art, text = ev.verdict_sis(replace(basis, n=32))
    assert art == "warning" and "nur bis N = 31" in text and "sieht nur die exakte Kette das Aussterben" in text
    art, text = ev.verdict_sis(replace(basis, n=80, n_max=0, mittel=0.52))
    assert art == "warning" and "gar nicht" in text and "über der Gleichung" in text


def _probe(neu, sha_passt=True):
    zero = dict(paare=10, treffer=8, fehlalarm=0, verpasst=2, immer_falsch=1)
    return ev.Regelprobe(0, "R1", zero, zero, zero, zero, neu, (), "ab" * 32, sha_passt)


def test_regelprobe_ohne_fehlalarm_ist_success_mit_ehrlicher_lesart():
    art, text = ev.verdict_regelprobe(_probe(dict(paare=100, treffer=65, fehlalarm=0, verpasst=35, immer_falsch=1)))
    assert art == "success" and "65 von 100 Paaren" in text and "„immer Gleichung“ wäre in 99 richtig" in text and "35 verpassten Zellen" in text and "keine unabhängige Prüfung" in text
    assert "in den gezählten Zellen" in text and "keine Garantie" in text and "sagt die Regel nie" not in text


def test_regelprobe_mit_fehlalarm_ist_warning_und_nennt_v2():
    art, text = ev.verdict_regelprobe(_probe(dict(paare=100, treffer=60, fehlalarm=3, verpasst=37, immer_falsch=20)))
    assert art == "warning" and "3 Fehlalarme" in text and "v2, nachträglich" in text


def test_regelprobe_mit_abweichender_pruefsumme_warnt():
    art, text = ev.verdict_regelprobe(_probe(dict(paare=100, treffer=65, fehlalarm=0, verpasst=35, immer_falsch=1), sha_passt=False))
    assert art == "warning" and "Prüfsumme weicht ab" in text


def test_wegweiser_verdikt_arten_und_form():
    for frage in range(9):
        e = W.empfehlung(W.Antworten(frage=frage))
        art, text = ev.verdict_wegweiser(e)
        assert art in ARTEN and text.startswith("**") and f"Regel {e.regel}," in text and f"Stufe {e.stufe})" in text


def test_wegweiser_genau_an_der_schwelle_genuegt():
    c = R.C_END[2.0]
    n = int(c / 0.01)
    art, _ = ev.verdict_wegweiser(W.empfehlung(W.Antworten(n=n, tau=0.01)))
    assert art == "success"
    art, _ = ev.verdict_wegweiser(W.empfehlung(W.Antworten(n=n - 1, tau=0.01)))
    assert art == "warning"
