"""Presets: Vollständigkeit, gültige Werte, das erste Preset ist die Voreinstellung, und jedes Preset zeigt die Verdiktzeile, die seine Hilfe verspricht."""

import mfv_constants as C
import mfv_evaluation as ev
import mfv_gleichung as G
import mfv_presets as P
import mfv_wegweiser as W
from test_wegweiser import ERWARTET, antworten_aus


def _settings(name):
    p = C.PRESETS[name]
    return ev.Settings(**p)


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed_values():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.options is not None:
                assert wert in spec.options, (name, key)
            else:
                assert spec.lo <= wert <= spec.hi, (name, key)


def test_first_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS))
    assert _settings(erstes) == ev.Settings()
    for key, state_key in P.PRESET_KEYS.items():
        assert C.PRESETS[erstes][key] == P.SETTING_SPECS[state_key].default


def test_setting_specs_cover_every_preset_key_and_defaults_are_inside():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for spec in P.SETTING_SPECS.values():
        assert spec.lo <= spec.default <= spec.hi
        if spec.options is not None:
            assert spec.default in spec.options and spec.lo == min(spec.options) and spec.hi == max(spec.options)


def test_preset_namen_enthalten_keine_planungswoerter():
    for name in list(C.PRESETS) + list(C.PRESET_HELP.values()):
        for wort in ("Stück", "Phase 0", "Standardfall", "Standard:", "Kein Effekt"):
            assert wort not in name, (wort, name)


def test_permalink_wert_wird_auf_die_naechste_option_oder_in_die_grenzen_gesetzt():
    assert P.begrenze(P.SETTING_SPECS["tau_select"], 0.0123) == 0.01 and P.begrenze(P.SETTING_SPECS["tau_select"], 5.0) == 0.1
    assert P.begrenze(P.SETTING_SPECS["budget_select"], -5) == 1_600_000 and P.begrenze(P.SETTING_SPECS["budget_select"], 10 ** 12) == 2_820_000_000
    assert P.begrenze(P.SETTING_SPECS["frage_select"], 77) == C.FRAGE_MAX and P.begrenze(P.SETTING_SPECS["frage_select"], -3) == 0
    assert P.begrenze(P.SETTING_SPECS["r0_slider"], 999.0) == C.R0_MAX and P.begrenze(P.SETTING_SPECS["r0_slider"], 0.1) == C.R0_MIN
    assert P.begrenze(P.SETTING_SPECS["seed_input"], -5) == 0 and P.begrenze(P.SETTING_SPECS["seed_input"], 10 ** 12) == C.SEED_MAX


# ------------------------------------------------------------------------------------------------------------------------ je Preset die versprochene Verdiktzeile
def test_jedes_preset_zeigt_die_erwartete_verdiktzeile():
    for name in C.PRESETS:
        regel, urteil, verfahren = ERWARTET[name]
        e = W.empfehlung(antworten_aus(C.PRESETS[name]))
        art, text = ev.verdict_wegweiser(e)
        assert art == W.ART[urteil] and f"Regel {regel}," in text and verfahren in text, (name, text)
        assert text.startswith("**" + urteil[0].upper() + urteil[1:] + ".**"), (name, text[:40])


def test_hilfetexte_versprechen_nur_was_die_zeile_enthaelt():
    t = {name: ev.verdict_wegweiser(W.empfehlung(antworten_aus(p)))[1] for name, p in C.PRESETS.items()}
    assert "N·τ = 3,00 liegt unter der Schwelle C = 6,0" in t["Mittel, N = 300 (genügt nicht)"]                       # Hilfe: N·τ = 3 unter 6
    assert "N·τ = 10,00 liegt über der Schwelle C = 6,0" in t["Mittel, N = 1000 (genügt)"]
    assert "20,32 % aus statt mit 50,00 %" in t["Ausbleiben, feste Dauer"]                                              # Hilfe: 0,2032 statt 0,5
    assert "N ≥ 3,5" not in t["Ausbleiben, N = 1000"] and "C = 3,5" in t["Ausbleiben, N = 1000"]                         # Hilfe: N·τ ≥ 3,5
    assert "N = 500 liegt über 150" in t["SIS im stabilen Zustand (N = 500)"]                                           # Hilfe: N ≥ 150
    assert "nötig N ≥ 150" in t["SIS mit Korrektur (N = 60)"] and "nötig N ≥ 37" in t["SIS mit Korrektur (N = 60)"]    # Korrektur genügt ab 37
    assert "Budget 1.600.000 Lauf-Schritte) reichen nur bis N = 31" in t["SIS Aussterben (N = 80)"]
    gnp = t["Zufallsnetz G(n,p), k = 8"]
    assert "R0 = ⟨k⟩·T = 1,333" in gnp and "nicht β·⟨k⟩ = 1,600" in gnp
    neu, std = f"{G.endgroesse(4 / 3, 0.001):.3f}".replace(".", ","), f"{G.endgroesse(1.6, 0.001):.3f}".replace(".", ",")      # Anfangsanteil I0/N = 1/1000
    assert f"gibt die Endgröße {std}, die richtige {neu}" in gnp and neu != std
    assert "Keine Empfehlung.**" in t["Zwei Abweichungen zugleich"] and "Regel R12" in t["Zwei Abweichungen zugleich"]
