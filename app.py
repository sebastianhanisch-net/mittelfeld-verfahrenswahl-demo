"""Verfahrenswahl: Gleichung oder Einzelne? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Der Wegweiser sagt zu fünf Antworten (Frage, Struktur, Zahlen, Dauer, Rechenbudget), welches Verfahren genügt: die Gleichung für den Mittelwert („Mittelfeld“), die
exakte Kette, die Einzelnen oder etwas dazwischen, mit Regel, Fundstelle, Stufe und Urteil. Vier Experimente belegen die Zahlenregeln, das fünfte prüft sie an neuen Zellen.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import mfv_constants as C
import mfv_evaluation as ev
from mfv_format import ganz, gerundet
from mfv_layout import dunkles_design, kopf_css
from mfv_pdf_export import build_pdf
from mfv_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    options,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from mfv_visualization import build_fuenf_fragen, build_regelprobe, build_sis, build_wie_gross

st.set_page_config(page_title="Verfahrenswahl: Gleichung oder Einzelne? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _wegweiser(frage, struktur, dauer, r0, i0, n, grad, tau, budget):
    return ev.analyse_wegweiser(ev.Settings(frage, struktur, dauer, r0, i0, n, grad, tau, budget))


@st.cache_data(show_spinner=False, max_entries=32)
def _wie_gross(r0, i0, tau):
    return ev.analyse_wie_gross(r0, i0, tau)


@st.cache_data(show_spinner=False, max_entries=32)
def _fuenf_fragen(n3, r0, i0, laeufe, seed):
    return ev.analyse_fuenf_fragen(n3, r0, i0, laeufe, seed)


@st.cache_data(show_spinner=False, max_entries=32)
def _sis(n4, r0, budget):
    return ev.analyse_sis(n4, r0, budget)


@st.cache_data(show_spinner=False, max_entries=8)
def _regelprobe(regel):
    return ev.analyse_regelprobe(regel)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mfv_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Verfahrenswahl: Gleichung oder Einzelne?")
st.markdown(
    """
Das **Mittelfeld** ist hier eine **Gleichung für den Mittelwert**: eine einzige Kurve für den Anteil der Angesteckten, ohne Zufall, gerechnet so, als gäbe es unendlich viele Einzelne
(es ist nicht das Stellplatzfeld aus der Erklärseite `hof-disposition-erklaert`). Die **Einzelnen** sind dieselben Betriebe oder Personen als Zufallsprozess, einer nach dem anderen. Der Wegweiser sagt, **welche Frage
welches Verfahren verlangt**: wann die Gleichung genügt, wann die exakte Rechnung oder die Einzelnen nötig sind, und was jedes Verfahren kostet (in Zähleinheiten, nicht in Sekunden).
Vehikel sind erfundene Ausbrüche; es ist keine Aussage über reale Seuchen.

Weiter unten: die **❓ Kernfrage**, vier **🔬 Experimente**, **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So liest man den Wegweiser", expanded=True):
    st.markdown(
        """
1. **Fünf Antworten** (Seitenleiste): die Frage (Mittel, Ausbleiben, Verlauf, Streuung, SIS-Zustand, Aussterben, Schwingung, Kosten, sehr großes N), die Struktur (alle mit allen, Gitter, Netze), die Zahlen
   (R0, I0, N, Toleranz τ), die Dauer der Ansteckung und das Rechenbudget.
2. **Die Antwort** nennt das Verfahren, die Regel (R1 bis R12), die Fundstelle und die **Stufe** der Zahl: **H** = exakt gerechnet (zweiter Rechenweg im Test; bei den Faustregeln R1, R2 und R7 aus exakt gerechneten Rastern abgeleitet, mit Reserve), **A** = in dieser Demo neu gemessen,
   **B** = Zahl einer Schwester-Demo (wörtlich zitiert), **B\\*** = nur Bericht, nicht nachgeprüft, **–** = nicht gemessen.
3. **Das Urteil:** *genügt* (die Gleichung oder die genannte Näherung trifft mit Fehler höchstens τ), *genügt nicht*, *keine Aussage* (außerhalb des gemessenen Bereichs) oder *keine Empfehlung*
   (zwei Abweichungen zugleich, nicht gemessen). Jede Antwort zeigt die Kosten der drei Verfahren in Zähleinheiten.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("❓ Frage und Struktur")
    frage = st.selectbox("Frage", options=list(options("frage_select")), format_func=lambda i: C.FRAGE_NAMEN[i], key="frage_select", help="Was soll beantwortet werden?")
    struktur = st.selectbox("Struktur", options=list(options("struktur_select")), format_func=lambda i: C.STRUKTUR_NAMEN[i], key="struktur_select",
                            help="Wer steckt wen an? Für SIS und Räuber-Beute ist nur „alle mit allen“ gemessen.")
    dauer = st.selectbox("Dauer der Ansteckung", options=list(options("dauer_select")), format_func=lambda i: C.DAUER_NAMEN[i], key="dauer_select",
                         help="Exponentielle Dauer mit gleichen Einzelnen ist der gemessene Hauptfall.")
    st.header("🔢 Zahlen")
    r0 = st.slider("Ansteckung R0", *bounds("r0_slider"), key="r0_slider", step=0.1, format="%.1f", help="Ansteckungen je Angesteckten in einer Genesungsdauer. Auf Netzen: β·⟨k⟩ der Standardgleichung.")
    i0 = st.slider("Anfangs Angesteckte I0", *bounds("i0_slider"), key="i0_slider", help="Die Regeln für das Mittel und das Ausbleiben gelten für I0 ≤ 5.")
    n = st.slider("Zahl der Einzelnen N", *bounds("n_slider"), key="n_slider", step=10, help="Größe der Gruppe (bei Räuber und Beute: die Größe Ω).")
    grad = st.slider("Mittlere Kontaktzahl ⟨k⟩", *bounds("grad_slider"), key="grad_slider", help="Nur für Netze: mittlere Zahl der Kontakte je Einzelnem.")
    tau = st.selectbox("Toleranz τ (absolut)", options=list(options("tau_select")), format_func=lambda x: gerundet(x), key="tau_select",
                       help="Der Fehler darf höchstens τ betragen (als Anteil von N bzw. als Wahrscheinlichkeit).")
    budget = st.selectbox("Rechenbudget (Lauf-Schritte)", options=list(options("budget_select")), format_func=ganz, key="budget_select",
                          help="Nur für das Aussterben im stabilen Zustand: so viele Lauf-Schritte dürfen 100 Läufe der Einzelnen zusammen kosten.")
    st.header("🎲 Experiment 3")
    n3 = st.slider("N der Einzelnen", *bounds("n3_slider"), key="n3_slider", step=100, help="Größe der Gruppe in Experiment 3 (die exakte Kette rechnet live bis 1000).")
    laeufe = st.slider("Zahl der Läufe", *bounds("laeufe_slider"), key="laeufe_slider", step=50, help="Unabhängige Läufe der Einzelnen.")
    seed = st.number_input("Zufalls-Seed der Einzelnen", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)
    st.header("🛰️ Experiment 4 und 5")
    n4 = st.slider("N im stabilen Zustand (SIS)", *bounds("n4_slider"), key="n4_slider", help="Größe der Gruppe in Experiment 4 (quasistationäre Verteilung bis 640).")
    regel = st.selectbox("Regel der Regelprobe", options=list(options("regel_select")), format_func=lambda i: C.REGEL_NAMEN[i], key="regel_select", help="Welche Zahlenregel Experiment 5 zeigt.")

r0 = round(float(r0), 1)
sync_query_params({"frage_select": int(frage), "struktur_select": int(struktur), "dauer_select": int(dauer), "r0_slider": r0, "i0_slider": int(i0), "n_slider": int(n), "grad_slider": int(grad),
                   "tau_select": float(tau), "budget_select": int(budget), "n3_slider": int(n3), "laeufe_slider": int(laeufe), "seed_input": int(seed), "n4_slider": int(n4),
                   "regel_select": int(regel)})

s = ev.Settings(int(frage), int(struktur), int(dauer), r0, int(i0), int(n), int(grad), float(tau), int(budget), int(n3), int(laeufe), int(seed), int(n4), int(regel))
emp = _wegweiser(s.frage, s.struktur, s.dauer, s.r0, s.i0, s.n, s.grad, s.tau, s.budget)

# --- Ergebnis und Kernfrage (Experiment 1) -------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Urteil", emp.urteil, delta=f"Regel {emp.regel}", delta_color="off")
m2.metric("Verfahren", emp.verfahren.split(" (")[0].split(";")[0], delta="empfohlen", delta_color="off")
m3.metric("Stufe der Zahl", emp.stufe, delta=C.HOEHE_STUFE.get(emp.stufe, "nicht gemessen").split(" (")[0], delta_color="off")
m4.metric("Fundstelle", emp.fundstelle.split(";")[0].split(",")[0].strip(), delta="Quelle der Zahl", delta_color="off")
st.markdown("**Kosten in Zähleinheiten** (" + emp.zaehleinheit + "):")
st.table({"Verfahren und Kosten": list(emp.kosten)})

if st.button("📄 PDF erstellen", key="pdf_make"):
    st.session_state["pdf_bytes"] = (s, build_pdf(s, emp, _wie_gross(s.r0, s.i0, s.tau), _fuenf_fragen(s.n3, s.r0, s.i0, s.laeufe, s.seed), _sis(s.n4, s.r0, s.budget), _regelprobe(s.regel)))
pdf_state = st.session_state.get("pdf_bytes")
if pdf_state is not None and pdf_state[0] == s:
    st.download_button("⬇️ PDF herunterladen", data=pdf_state[1], file_name="verfahrenswahl.pdf", mime="application/pdf", key="pdf_download")

st.markdown("## ❓ Kernfrage (Experiment 1): Genügt die Gleichung, oder braucht es die Einzelnen?")
kind, text = ev.verdict_wegweiser(emp)
getattr(st, kind)(text)
st.caption(f"Fundstelle: {emp.fundstelle}. Stufe {emp.stufe}: {C.HOEHE_STUFE.get(emp.stufe, 'nicht gemessen')}.")

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Wie groß muss N sein?")
st.caption(
    "Für R0, I0 und τ aus der Seitenleiste: N·|Fehler| der Gleichung gegen die exakte Kette, einmal für das Mittel der Endgröße im Ausbruch (Endgröße ≥ 10 % von N, Gleichung mit i0 = I0/N), "
    "einmal für die Wahrscheinlichkeit, dass der Ausbruch ausbleibt, gegen (1/R0)^I0. N = 100 bis 1000 rechnet live, N = 3000 und 10.000 ist eingefroren (nur für R0 = 1,5 / 2 / 3 / 5 und I0 = 1 und 5). "
    "Gestrichelt: die Schwellen C der Regel."
)
wg = _wie_gross(s.r0, s.i0, s.tau)
st.plotly_chart(build_wie_gross(wg), width="stretch", key="wie_gross_chart")
st.dataframe([{"N": z.n, "N·|Fehler| (Mittel im Ausbruch)": f"{z.n_mal_mittel:.2f}".replace(".", ","), "N·|Fehler| (Ausbleiben)": f"{z.n_mal_ausbleiben:.2f}".replace(".", ","), "Quelle": z.quelle}
              for z in wg.zeilen], hide_index=True, width="stretch")
if wg.fehlend:
    st.caption("Für dieses R0 und I0 liegt N = " + " und ".join(ganz(x) for x in wg.fehlend) + " nicht eingefroren vor.")
kind, text = ev.verdict_wie_gross(wg)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Eine Gleichung, vier Fragen")
st.caption(
    "Dieselbe Gruppe (N, R0, I0 aus der Seitenleiste), vier Fragen: Mittel im Ausbruch, Ausbleiben, unbedingtes Mittel der Endgröße (alle Läufe) und Streuung. Säulen: die exakte Verteilung des Endanteils; "
    "Punkte: die Einzelnen (Zufalls-Seed in der Seitenleiste); rot: die Gleichung."
)
f3 = _fuenf_fragen(s.n3, s.r0, s.i0, s.laeufe, s.seed)
st.plotly_chart(build_fuenf_fragen(f3), width="stretch", key="fuenf_fragen_chart")
st.dataframe([
    {"Frage": "Mittel im Ausbruch", "Gleichung": f"{f3.gleichung:.4f}".replace(".", ","), "exakt": f"{f3.mittel_exakt:.4f}".replace(".", ","), "Einzelne": f"{f3.mittel_sim:.4f} ± {f3.se_mittel:.4f}".replace(".", ",")},
    {"Frage": "Ausbleiben des Ausbruchs", "Gleichung": "0", "exakt": f"{1 - f3.pa_exakt:.4f}".replace(".", ","), "Einzelne": f"{1 - f3.pa_sim:.4f}".replace(".", ",")},
    {"Frage": "unbedingtes Mittel der Endgröße", "Gleichung": f"{f3.gleichung:.4f}".replace(".", ","), "exakt": f"{f3.unbedingt_exakt:.4f}".replace(".", ","),
     "Einzelne": f"{f3.unbedingt_sim:.4f} ± {f3.se_unbedingt:.4f}".replace(".", ",")},
    {"Frage": "Streuung der Endgröße im Ausbruch", "Gleichung": "keine", "exakt": f"{f3.sd_exakt:.4f}".replace(".", ","), "Einzelne": f"{f3.sd_sim:.4f}".replace(".", ",")},
], hide_index=True, width="stretch")
if f3.gross is not None:
    g = f3.gross
    st.caption(f"Eingefroren, {ganz(g['laeufe'])} Läufe der Einzelnen (N = {ganz(g['n'])}, R0 = {gerundet(g['r0'])}, I0 = {g['i0']}, ein einziger Zufalls-Seed {g['seed']}): Mittel im Ausbruch "
               f"{g['sim']['mittel_ausbruch']:.4f} ± {g['sim']['se_mittel']:.4f}, Ausbleiben {1 - g['sim']['p_ausbruch']:.4f}, unbedingtes Mittel {g['sim']['unbedingt']:.4f} (± ist der Standardfehler; "
               f"andere Seeds streuen um die exakten Werte); im Mittel {g['sim']['ereignisse_mittel']:.0f} Ereignisse je Lauf.".replace(".", ","))
kind, text = ev.verdict_fuenf_fragen(f3, s.tau)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: SIS im stabilen Zustand und das Aussterben")
st.caption(
    "Betriebe im Verbund, die sich wieder erholen (SIS, Ansteckung R0·I·(N − I)/N, Genesung I). Die Gleichung hält den Zustand für immer; die exakte Kette sieht das Aussterben. "
    "Säulen: die quasistationäre Verteilung (bedingt auf Nicht-Aussterben); Marken: Gleichung x*, x* + c/N und der exakte Mittelwert."
)
sis = _sis(s.n4, s.r0, s.budget)
st.plotly_chart(build_sis(sis), width="stretch", key="sis_chart")
st.markdown("**Rechengrenze der Einzelnen:** größtes N, bei dem 100 Läufe bis zum Aussterben im Budget bleiben (Lauf-Schritte). Ein Lauf-Schritt ist ein Schritt der gleichmäßigten Kette mit der Höchstrate "
            "Λ = N(R0 + 1)²/(4·R0); eine Simulation, die nur die Ereignisse zählt, braucht weniger Schritte: die Grenzen gelten für dieses Kostenmaß.")
st.dataframe([{"R0": gerundet(r0_), **{f"Budget {ganz(b)}": nm for b, nm in zip(C.BUDGET_OPTIONEN, ns)}} for r0_, ns in sis.tabelle], hide_index=True, width="stretch")
kind, text = ev.verdict_sis(sis)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Die Regel an ihrer Grenze")
st.caption(
    "Wie oft liegt die Regel richtig? Zählung an der Regelgrenze (Zellen mit N von 0,5 bis 3 mal C/τ): Treffer, Fehlalarm (die Regel sagt „genügt“, die Gleichung liegt daneben), verpasst (die Regel sagt „nicht“, "
    "die Gleichung hätte genügt). **Rückschau** und große Raster sind nach der Regel gebaut (beschreibend); die **neuen Zellen** sind eine Vorhersage: festgelegt, nachdem die Regeldatei ihre Prüfsumme bekam. Eingefroren."
)
rp = _regelprobe(s.regel)
st.plotly_chart(build_regelprobe(rp), width="stretch", key="regelprobe_chart")
st.dataframe([
    {"Zellmenge": "Rückschau, angepasste Regel", "Paare": rp.rueck_neu["paare"], "Treffer": rp.rueck_neu["treffer"], "Fehlalarm": rp.rueck_neu["fehlalarm"], "verpasst": rp.rueck_neu["verpasst"], "immer Gleichung falsch": rp.rueck_neu["immer_falsch"]},
    {"Zellmenge": "Rückschau, erste Fassung", "Paare": rp.rueck_alt["paare"], "Treffer": rp.rueck_alt["treffer"], "Fehlalarm": rp.rueck_alt["fehlalarm"], "verpasst": rp.rueck_alt["verpasst"], "immer Gleichung falsch": rp.rueck_alt["immer_falsch"]},
    {"Zellmenge": "großes Raster, angepasste Regel", "Paare": rp.gross_neu["paare"], "Treffer": rp.gross_neu["treffer"], "Fehlalarm": rp.gross_neu["fehlalarm"], "verpasst": rp.gross_neu["verpasst"], "immer Gleichung falsch": rp.gross_neu["immer_falsch"]},
    {"Zellmenge": "großes Raster, erste Fassung", "Paare": rp.gross_alt["paare"], "Treffer": rp.gross_alt["treffer"], "Fehlalarm": rp.gross_alt["fehlalarm"], "verpasst": rp.gross_alt["verpasst"], "immer Gleichung falsch": rp.gross_alt["immer_falsch"]},
    {"Zellmenge": "neue Zellen (Vorhersage)", "Paare": rp.neu["paare"], "Treffer": rp.neu["treffer"], "Fehlalarm": rp.neu["fehlalarm"], "verpasst": rp.neu["verpasst"], "immer Gleichung falsch": rp.neu["immer_falsch"]},
], hide_index=True, width="stretch")
if rp.gegenfaelle:
    st.markdown("**Gegenfälle der ersten Fassung** (sie sagte „genügt“, die Gleichung lag daneben; die angepasste Regel sagt „nicht“):")
    st.dataframe([{"R0": g["r0"], "N": g["n"], "τ": g["tau"], "Fehler": f"{g['fehler']:.5f}".replace(".", ","), "erste Fassung": g["erste_fassung"], "angepasst": g["angepasst"]} for g in rp.gegenfaelle],
                 hide_index=True, width="stretch")
st.caption(f"Prüfsumme der Regeldatei (SHA-256): `{rp.sha256[:16]}…`; " + ("die Datei ist seit der Rechnung unverändert bis auf einen korrigierten Docstring (Regelcode gleich, Prüfsumme neu gesetzt)." if rp.sha_passt else "die Datei weicht ab."))
kind, text = ev.verdict_regelprobe(rp)
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Alle mit allen** (gut durchmischt) | Auf dem 4er-Torus bei T = 0,30 (L = 256) gibt die Gleichung mit R0 = ⟨k⟩·T = 1,2 den Wert 0,3137 (die Standardgleichung mit β·⟨k⟩ gäbe 0,70), die unbedingte mittlere Endgröße ist 0,0001. | `raum-und-netz-ausbreitung-demo`, `paarnaeherung-demo` |
| **Exponentielle Dauer** | Bei fester Dauer bleibt der Ausbruch im Grenzfall N → ∞ mit 20,32 % aus statt mit 50 % (R0 = 2); die Konstanten C der Regel gelten nur bei exponentieller Dauer. | `ausbruch-bleibt-aus-demo` |
| **Gleichung mit Anfangsanteil i0 = I0/N** | Ohne i0 ändert sich N·\\|Fehler\\| (R0 = 1,5, I0 = 5, N = 300: 6,75 statt 12,06) und damit die Konstante C. | diese Demo |
| **R0 ≥ 1,5, I0 ≤ 5, N ≥ 100** | Darunter kein fester Faktor: bei R0 = 1,3, N = 1000, I0 = 1 liegt der Betrag des Fehlers bei 0,0121, bei R0 = 1,2 wechselt er das Vorzeichen; die Regel schweigt. | diese Demo (keine Aussage) |
| **Ausbruch = Endgröße ≥ 10 % von N** | Bei R0 = 1,5, N = 1000, I0 = 1 ändert θ = 2 % statt 10 % das bedingte Mittel um 0,027 (mehr als das Doppelte von τ = 0,01). | diese Demo |
| **SIS quasistationär, N ≥ 20** | Bei kleinem N liegt der Mittelwert über der Gleichung (R0 = 2, N = 3: +0,0982); die Toleranz der Regel ist absolut, die der Schwester-Demo relativ zu x*. | `korrektur-endliches-n-demo` |
| **Konstanten aus derselben Modellfamilie** | Die Regelprobe auf neuen Zellen ist eine Vorhersage, aber keine unabhängige Prüfung: andere Modelle sind nicht gemessen. | Experiment 5 |
"""
)

st.markdown("---")

st.subheader("⚠️ Annahmen, Grenzen und bekannte Probleme")
st.markdown(
    """
* **Die Regeln sind Faustregeln mit Reserve.** C ist die aufgerundete Obergrenze der gemessenen N·|Fehler| mit 13 bis 37 % Reserve gegen die in Experiment 2 gemessenen Maxima; die Regel sagt deshalb mitunter „nicht“, wo die Gleichung noch genügt hätte (Spalte „verpasst“).
* **Nur Absolutfehler.** τ ist der Fehler als Anteil von N (bzw. als Wahrscheinlichkeit); ein relatives Maß gibt eine andere Schwelle.
* **Stufen:** nur H und A sind in dieser Demo gerechnet; B ist eine zitierte Zahl einer Schwester-Demo, B\\* nur ein Bericht. Jede Antwort nennt ihre Stufe.
* **Kosten nur in Zähleinheiten.** Sekunden hängen vom Rechner ab und stehen nicht in der Demo.
* **Netze und andere Dauern:** nur einzelne Fälle sind gemessen; zwei Abweichungen zugleich geben keine Empfehlung.
* **Erfundene Ausbrüche:** keine Aussage über reale Seuchen, Zufalls-Seeds sind fest und bitgleich (auf Windows getestet, dieselben Tests laufen in der Linux-CI); nur der Knopf „Neuer Zufalls-Seed“ wählt den Seed mit Pythons `random`.
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Die Gleichung rechnet mit dem Anteil $z$ der Angesteckten, als wären es unendlich viele Einzelne; die Einzelnen sind ein Zufallsprozess mit Ereignissen (Ansteckung oder Genesung),
dessen Verteilung die **exakte Kette** liefert. „Genügt“ heißt: Fehler höchstens $\tau$. Zeit wird in Genesungsdauern gemessen ($\gamma = 1$).

**Endgröße.** $z = 1 - (1 - i_0)\,e^{-R_0 z}$ mit $i_0 = I_0/N$ (positive Wurzel). Der Ausbruch ist die Endgröße $\ge 10\,\%$ von $N$; das Mittel im Ausbruch ist bedingt auf ihn.

**Ausbleiben.** Bei exponentieller Dauer und großem $N$: $(1/R_0)^{I_0}$ (Verzweigungsnäherung), bei fester Dauer $q^{I_0}$ mit $q = e^{R_0(q-1)}$.

**Exakte Kette.** Auf der Ebene mit $s$ Anfälligen ist die nächste Änderung mit $p = R_0 s/(R_0 s + N)$ eine Ansteckung, sonst eine Genesung; Ebene für Ebene ergibt die Verteilung der Endgröße.

**Regeln.** $N\tau \ge C(R_0)$ für das Mittel im Ausbruch ($C = 14 / 6 / 1{,}2 / 0{,}2$) und das Ausbleiben ($C = 15 / 3{,}5 / 1 / 0{,}4$) bei $R_0 \ge 1{,}5 / 2 / 3 / 5$ (nächstkleinere Zeile).
SIS: $x^* = 1 - 1/R_0$, Gleichung genügt für $N \ge f/((R_0-1)\tau)$, mit Korrektur $x^* - 1/((R_0-1)N)$ für $N \ge f\sqrt{R_0(R_0+1)/((R_0-1)^3\tau)}$, $f = 1{,}5$.

**Aussterben und Kosten.** $E[T]$ aus der Rückwärtsrekursion $D_N = 1/N$, $D_i = (1 + b_i D_{i+1})/i$, $E[T_i] = \sum_{j\le i} D_j$; ein Lauf kostet $E[T]\cdot\Lambda$ Lauf-Schritte, $\Lambda = N(R_0+1)^2/(4R_0)$.

| Symbol | Bedeutung |
|---|---|
| $N$ | Zahl der Einzelnen |
| $R_0$ | Ansteckungen je Angesteckten (im Verbund: $\beta\langle k\rangle/\gamma$; auf $G(n,p)$: $\langle k\rangle T$) |
| $I_0$, $i_0$ | Zahl und Anteil der anfangs Angesteckten |
| $z$ | Endgröße als Anteil von $N$ |
| $\tau$ | zulässiger Fehler (absolut) |
| $C(R_0)$ | Schwelle der Regel: $N\tau \ge C$ |
| $T$ | Übertragungswahrscheinlichkeit je Kante, $T = \beta/(\beta+\gamma)$ |
| $x^*$ | Gleichgewicht des SIS, $1 - 1/R_0$ |
| $E[T]$ | erwartete Dauer bis zum Aussterben |
| $\Lambda$ | Rate der gleichmäßigten Kette |

**Literatur** (nicht am Original geprüft, vor Veröffentlichung am Original prüfen): Kermack und McKendrick (1927) zur Endgrößengleichung; Rahmandad und Sterman (2008) zum Vergleich von Gleichungen und Einzelnen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
