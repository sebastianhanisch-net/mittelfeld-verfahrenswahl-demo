"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Auswahlregler (Frage, Struktur, Dauer, Toleranz, Rechenbudget, Regel) haben feste Werte (`options`); ein Wert aus der Adresszeile wird auf die nächste erlaubte Option gesetzt.
Alle Grenzen stehen in mfv_constants.py und werden hier nur zusammengesetzt."""

import random
from dataclasses import dataclass

import streamlit as st

import mfv_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None
    hi: object = None
    options: tuple | None = None


def _opt(url_param, caster, default, options):
    return SettingSpec(url_param, caster, default, min(options), max(options), tuple(options))


SETTING_SPECS = {
    "frage_select": _opt("frage", int, C.DEFAULT_FRAGE, tuple(range(C.FRAGE_MIN, C.FRAGE_MAX + 1))),
    "struktur_select": _opt("struktur", int, C.DEFAULT_STRUKTUR, tuple(range(C.STRUKTUR_MIN, C.STRUKTUR_MAX + 1))),
    "dauer_select": _opt("dauer", int, C.DEFAULT_DAUER, tuple(range(C.DAUER_MIN, C.DAUER_MAX + 1))),
    "r0_slider": SettingSpec("r0", float, C.DEFAULT_R0, C.R0_MIN, C.R0_MAX),
    "i0_slider": SettingSpec("i0", int, C.DEFAULT_I0, C.I0_MIN, C.I0_MAX),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "grad_slider": SettingSpec("k", int, C.DEFAULT_GRAD, C.GRAD_MIN, C.GRAD_MAX),
    "tau_select": _opt("tau", float, C.DEFAULT_TAU, C.TAU_OPTIONEN),
    "budget_select": _opt("b", int, C.DEFAULT_BUDGET, C.BUDGET_OPTIONEN),
    "n3_slider": SettingSpec("n3", int, C.DEFAULT_N3, C.N3_MIN, C.N3_MAX),
    "laeufe_slider": SettingSpec("l", int, C.DEFAULT_LAEUFE, C.LAEUFE_MIN, C.LAEUFE_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "n4_slider": SettingSpec("n4", int, C.DEFAULT_N4, C.N4_MIN, C.N4_MAX),
    "regel_select": _opt("regel", int, C.DEFAULT_REGEL, tuple(range(C.REGEL_MIN, C.REGEL_MAX + 1))),
}
PRESET_KEYS = {"frage": "frage_select", "struktur": "struktur_select", "dauer": "dauer_select", "r0": "r0_slider", "i0": "i0_slider", "n": "n_slider", "grad": "grad_slider",
               "tau": "tau_select", "budget": "budget_select", "n3": "n3_slider", "laeufe": "laeufe_slider", "seed": "seed_input", "n4": "n4_slider", "regel": "regel_select"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def options(state_key):
    return SETTING_SPECS[state_key].options


def begrenze(spec: SettingSpec, value):
    """Wert aus der Adresszeile auf einen erlaubten Wert setzen: Auswahlregler auf die nächste Option, die übrigen in die Grenzen."""
    if spec.options is not None:
        return min(spec.options, key=lambda o: abs(o - value))
    return min(max(spec.lo, value), spec.hi)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf erlaubte Werte begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if value != value or value in (float("inf"), float("-inf")):
                continue
            st.session_state[state_key] = begrenze(spec, value)
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`).
    Sonst bliebe der alte Reglerwert stehen, und Markierung und angezeigter Fall stimmten nicht überein."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
