"""End-to-end-Rauchtest mit Streamlits AppTest: lädt app.py, klickt jedes Preset, fährt jeden Regler an Minimum und Maximum, ruft den Permalink auf und erzeugt das PDF.

Eine einzige Instanz je Test, die Schritte laufen nacheinander (`set_value` + `run`): eine frische App je Regler kostete mehrere Sekunden Start; die Suite bleibt so unter ihrer Zeitgrenze.
Geprüft wird, dass kein Python-Fehler auftritt, insbesondere keine `StreamlitDuplicateElementId` (Plotly-Diagramme haben je ein `key=`) und keine `StreamlitAPIException` bei den Reglern.
Die Verdikt-Meldungen werden nicht über Expander-Indizes gesucht, sondern über ihren Text."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mfv_constants as C
import mfv_presets as P

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
ARTEN = ("slider", "selectbox", "number_input")


def frische_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def regler(at, key):
    for art in ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} fehlt")


def meldungen(at):
    return [m.value for m in (*at.success, *at.warning, *at.info)]


def test_app_laedt_ohne_fehler_und_zeigt_fuenf_verdikte():
    at = frische_app()
    assert at.title[0].value
    texte = meldungen(at)
    assert len(texte) >= 5
    assert any("Verfahren: " in t and "Regel R1" in t for t in texte)          # Kernfrage (Wegweiser)
    assert any("Neue Zellen" in t for t in texte)                              # Regelprobe


def test_jedes_preset_laeuft_ohne_fehler_und_zeigt_seine_regel():
    at = frische_app()
    for name in C.PRESETS:
        at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
        assert not at.exception, (name, [str(e) for e in at.exception])
        assert any("Verfahren: " in t for t in meldungen(at)), name


@pytest.mark.parametrize("key", list(P.SETTING_SPECS))
def test_jeder_regler_an_minimum_und_maximum(key):
    at = frische_app()
    spec = P.SETTING_SPECS[key]
    for wert in (spec.lo, spec.hi):
        w = regler(at, key)
        w.set_value(int(wert) if spec.caster is int else float(wert)).run(timeout=TIMEOUT)
        assert not at.exception, (key, wert, [str(e) for e in at.exception])


def test_alle_regler_zugleich_am_maximum_und_am_minimum():
    at = frische_app()
    for ende in ("hi", "lo"):
        for key, spec in P.SETTING_SPECS.items():
            wert = getattr(spec, ende)
            regler(at, key).set_value(int(wert) if spec.caster is int else float(wert))
        at.run(timeout=TIMEOUT)
        assert not at.exception, (ende, [str(e) for e in at.exception])


def test_neuer_zufalls_seed_aendert_den_seed():
    at = frische_app()
    alt = regler(at, "seed_input").value
    at.sidebar.button[-1].click().run(timeout=TIMEOUT)
    assert not at.exception and regler(at, "seed_input").value != alt


def test_permalink_setzt_die_regler():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["n"] = "300"
    at.query_params["r0"] = "1.5"
    at.query_params["frage"] = "4"
    at.query_params["tau"] = "0.03"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert regler(at, "n_slider").value == 300 and regler(at, "r0_slider").value == pytest.approx(1.5)
    assert regler(at, "frage_select").value == 4 and regler(at, "tau_select").value == 0.03


def test_permalink_mit_unsinnigen_werten_stuerzt_nicht_ab():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["n"] = "abc"
    at.query_params["r0"] = "999"
    at.query_params["frage"] = "77"
    at.query_params["tau"] = "0.0123"
    at.query_params["b"] = "-5"
    at.query_params["i0"] = "nan"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert C.R0_MIN <= regler(at, "r0_slider").value <= C.R0_MAX
    assert regler(at, "frage_select").value == C.FRAGE_MAX and regler(at, "tau_select").value in C.TAU_OPTIONEN


def test_pdf_wird_erst_auf_klick_erzeugt_und_ist_ein_pdf():
    at = frische_app()
    assert not at.get("download_button")
    at.button(key="pdf_make").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.get("download_button")


def test_pdf_bei_extremen_einstellungen():
    import mfv_evaluation as ev
    from mfv_pdf_export import build_pdf
    for s in (ev.Settings(frage=C.FRAGE_SIS_AUSSTERBEN, n=20, n4=20, r0=1.1, i0=10, n3=100), ev.Settings(n=100000, n4=640, r0=10.0, n3=1000, laeufe=500)):
        emp = ev.analyse_wegweiser(s)
        pdf = build_pdf(s, emp, ev.analyse_wie_gross(s.r0, s.i0, s.tau), ev.analyse_fuenf_fragen(s.n3, s.r0, s.i0, s.laeufe, s.seed), ev.analyse_sis(s.n4, s.r0, s.budget),
                        ev.analyse_regelprobe(s.regel))
        assert bytes(pdf)[:5] == b"%PDF-" and len(bytes(pdf)) > 2000
