"""Konstanten: Regler-Grenzen, Auswahllisten, Farben und Presets.

Rechenaufwand am Regler-Maximum (Live-Regel: höchstens 10 s je Klick auf Streamlit Cloud; gerechnet wird lokal, der Cloud-Faktor 3 bis 5 ist eine Annahme):
* Experiment 2 (exakte Kette) rechnet live das feste N-Raster N_RASTER_LIVE bis 1000 (zusammen rund 2,1·10⁶ Zustände je R0 und I0); N = 3000 und 10⁴ liegen eingefroren vor.
* Experiment 3: höchstens 500 Läufe der Einzelnen bei N ≤ 1000, ein SplitMix64-Wert je Ereignis und Lauf.
* Experiment 4: erwartete Dauer (O(N)), quasistationäre Verteilung (dicht, N ≤ 640) und die Rechengrenze n_max (Suche über N = 6 … 399).
Die Wegweiser-Regeln selbst kosten nichts (Vergleiche).
"""

# ---- Fragebogen ------------------------------------------------------------------------------------------------------------------------------
FRAGE_MITTEL, FRAGE_AUSBLEIBEN, FRAGE_VERLAUF, FRAGE_STREUUNG, FRAGE_SIS_MITTEL, FRAGE_SIS_AUSSTERBEN, FRAGE_SCHWINGUNG, FRAGE_KOSTEN, FRAGE_LEITER = range(9)
FRAGE_NAMEN = {
    FRAGE_MITTEL: "Wie groß wird der Ausbruch im Mittel? (Endgröße im Ausbruch)",
    FRAGE_AUSBLEIBEN: "Wie wahrscheinlich bleibt der Ausbruch aus?",
    FRAGE_VERLAUF: "Wie sieht der Verlauf aus, wann ist der Gipfel?",
    FRAGE_STREUUNG: "Wie stark streut das Ergebnis, wie sieht die ganze Verteilung aus?",
    FRAGE_SIS_MITTEL: "Wie viele sind im stabilen Zustand befallen? (SIS)",
    FRAGE_SIS_AUSSTERBEN: "Wann und wie wahrscheinlich stirbt es im stabilen Zustand aus? (SIS)",
    FRAGE_SCHWINGUNG: "Schwingt das System dauerhaft? (Räuber und Beute)",
    FRAGE_KOSTEN: "Was kostet welches Verfahren?",
    FRAGE_LEITER: "Sehr großes N mit Zufall: gibt es etwas zwischen Gleichung und Einzelnen?",
}
STRUKTUR_ALLE, STRUKTUR_GITTER, STRUKTUR_REGULAER, STRUKTUR_GNP, STRUKTUR_UNGLEICH = range(5)
STRUKTUR_NAMEN = {
    STRUKTUR_ALLE: "alle mit allen (gut durchmischt)",
    STRUKTUR_GITTER: "Gitter (jeder nur mit seinen Nachbarn)",
    STRUKTUR_REGULAER: "zufälliges Netz, jeder hat gleich viele Kontakte",
    STRUKTUR_GNP: "zufälliges Netz G(n,p), Kontakte streuen wie Poisson",
    STRUKTUR_UNGLEICH: "Netz mit sehr ungleichen Kontaktzahlen (Barabási-Albert)",
}
DAUER_EXPONENTIELL, DAUER_FEST, DAUER_UNGLEICH = range(3)
DAUER_NAMEN = {
    DAUER_EXPONENTIELL: "exponentiell, alle Einzelnen gleich",
    DAUER_FEST: "feste Dauer der Ansteckung",
    DAUER_UNGLEICH: "ungleiche Ansteckungskraft (Gamma)",
}

# ---- Regler (Grenzen stehen nur hier; die App liest sie aus mfv_presets.bounds()) ------------------------------------------------------------------
FRAGE_MIN, FRAGE_MAX, DEFAULT_FRAGE = 0, 8, 0
STRUKTUR_MIN, STRUKTUR_MAX, DEFAULT_STRUKTUR = 0, 4, 0
DAUER_MIN, DAUER_MAX, DEFAULT_DAUER = 0, 2, 0
R0_MIN, R0_MAX, DEFAULT_R0 = 1.1, 10.0, 2.0
I0_MIN, I0_MAX, DEFAULT_I0 = 1, 10, 1
N_MIN, N_MAX, DEFAULT_N = 20, 100000, 1000
GRAD_MIN, GRAD_MAX, DEFAULT_GRAD = 2, 30, 8
TAU_OPTIONEN = (0.1, 0.05, 0.03, 0.01, 0.003)
DEFAULT_TAU = 0.01
BUDGET_OPTIONEN = (1_600_000, 30_000_000, 480_000_000, 2_820_000_000)
DEFAULT_BUDGET = 1_600_000
N3_MIN, N3_MAX, DEFAULT_N3 = 100, 1000, 1000
LAEUFE_MIN, LAEUFE_MAX, DEFAULT_LAEUFE = 50, 500, 200
SEED_MAX, DEFAULT_SEED = 999999, 2026
N4_MIN, N4_MAX, DEFAULT_N4 = 20, 640, 60
REGEL_MIN, REGEL_MAX, DEFAULT_REGEL = 0, 3, 0
REGEL_NAMEN = {
    0: "R1: Mittel im Ausbruch (Gleichung)",
    1: "R2: Ausbleiben des Ausbruchs ((1/R0)^I0)",
    2: "R7: SIS, Gleichung",
    3: "R7: SIS, Gleichung mit 1/N-Korrektur",
}

# ---- feste Annahmen --------------------------------------------------------------------------------------------------------------------------
THETA = 0.10                         # Ausbruch = Endgröße ≥ 10 % von N
N_RASTER_LIVE = (100, 150, 200, 300, 500, 700, 1000)      # Experiment 2, live (exakte Kette)
N_RASTER_FROZEN = (3000, 10000)                           # Experiment 2, eingefroren
R0_RASTER = (1.5, 2.0, 3.0, 5.0)
I0_RASTER = (1, 5)
FROZEN_FILE = "mfv_eingefroren.json"
N_ANZEIGE_MAX_KETTE = 1000           # größtes N, für das die App die Kette live rechnet
HOEHE_STUFE = {"H": "exakt gerechnet (zweiter Rechenweg im Test; bei den Faustregeln R1, R2 und R7 aus exakt gerechneten Rastern abgeleitet, mit Reserve, nicht je Zelle nachgerechnet)", "A": "in dieser Demo neu gemessen (mit Zufalls-Seed)",
               "B": "Zahl einer Schwester-Demo (wörtlich zitiert, vom Test geprüft)", "B*": "nur Bericht, in dieser Demo nicht nachgeprüft"}

# ---- Farben ----------------------------------------------------------------------------------------------------------------------------------
COLOR_GLEICHUNG = "#c0392b"
COLOR_EXAKT = "#222222"
COLOR_SIM = "#e69f00"
COLOR_GRENZE = "#2F6B65"
COLOR_KETTE = "#4c78a8"


def _preset(frage=DEFAULT_FRAGE, struktur=DEFAULT_STRUKTUR, dauer=DEFAULT_DAUER, r0=DEFAULT_R0, i0=DEFAULT_I0, n=DEFAULT_N, grad=DEFAULT_GRAD, tau=DEFAULT_TAU,
            budget=DEFAULT_BUDGET, n3=DEFAULT_N3, laeufe=DEFAULT_LAEUFE, seed=DEFAULT_SEED, n4=DEFAULT_N4, regel=DEFAULT_REGEL):
    """Ein Preset nennt jeden Regler ausdrücklich (Test in tests/test_presets.py)."""
    return {"frage": frage, "struktur": struktur, "dauer": dauer, "r0": r0, "i0": i0, "n": n, "grad": grad, "tau": tau, "budget": budget, "n3": n3,
            "laeufe": laeufe, "seed": seed, "n4": n4, "regel": regel}


# Name -> (Preset, erwartete Regel, erwartete Art der Meldung); der Test prüft jede Zeile gegen den Wegweiser.
PRESETS = {
    "Mittel, N = 1000 (genügt)": _preset(),
    "Mittel, N = 300 (genügt nicht)": _preset(n=300),
    "Mittel, R0 = 1,3 (keine Aussage)": _preset(r0=1.3),
    "Ausbleiben, N = 1000": _preset(frage=FRAGE_AUSBLEIBEN),
    "Ausbleiben, feste Dauer": _preset(frage=FRAGE_AUSBLEIBEN, dauer=DAUER_FEST),
    "Verlauf und Gipfelzeit": _preset(frage=FRAGE_VERLAUF),
    "Streuung und Verteilung": _preset(frage=FRAGE_STREUUNG),
    "Gitter": _preset(struktur=STRUKTUR_GITTER, r0=1.5, n=10000),
    "Zufallsnetz G(n,p), k = 8": _preset(struktur=STRUKTUR_GNP, r0=1.6, n=1000, grad=8),
    "Reguläres Netz, Paarnäherung": _preset(struktur=STRUKTUR_REGULAER, r0=1.2, n=10000, grad=4),
    "Netz mit ungleichen Graden": _preset(struktur=STRUKTUR_UNGLEICH, n=10000),
    "SIS im stabilen Zustand (N = 500)": _preset(frage=FRAGE_SIS_MITTEL, n=500),
    "SIS mit Korrektur (N = 60)": _preset(frage=FRAGE_SIS_MITTEL, n=60),
    "SIS Aussterben (N = 80)": _preset(frage=FRAGE_SIS_AUSSTERBEN, n=80),
    "Räuber und Beute (Ω = 100)": _preset(frage=FRAGE_SCHWINGUNG, n=100),
    "Kosten (N = 1000)": _preset(frage=FRAGE_KOSTEN),
    "Sehr großes N mit Zufall": _preset(frage=FRAGE_LEITER, n=100000),
    "Zwei Abweichungen zugleich": _preset(struktur=STRUKTUR_REGULAER, dauer=DAUER_FEST, n=10000, grad=4),
}
PRESET_HELP = {
    "Mittel, N = 1000 (genügt)": "R0 = 2, I0 = 1, N = 1000, τ = 0,01: die Gleichung genügt für das Mittel im Ausbruch.",
    "Mittel, N = 300 (genügt nicht)": "Dasselbe bei N = 300: N·τ = 3 liegt unter der Schwelle 6.",
    "Mittel, R0 = 1,3 (keine Aussage)": "R0 unter 1,5: die Regel schweigt, es bleibt die exakte Kette.",
    "Ausbleiben, N = 1000": "Wie oft der Ausbruch ausbleibt: die Gleichung sagt 0, (1/R0)^I0 genügt für N·τ ≥ 3,5.",
    "Ausbleiben, feste Dauer": "Bei fester Dauer ist (1/R0)^I0 falsch (0,2032 statt 0,5 bei R0 = 2).",
    "Verlauf und Gipfelzeit": "Die Gleichung ist eine Mittelkurve, die Gipfelzeit eines Laufs streut.",
    "Streuung und Verteilung": "Streuung und Verteilung kennt nur die exakte Kette oder die Einzelnen.",
    "Gitter": "Auf dem Gitter trägt die Gleichung nicht.",
    "Zufallsnetz G(n,p), k = 8": "Die Gleichung braucht R0 = ⟨k⟩·T, nicht β·⟨k⟩.",
    "Reguläres Netz, Paarnäherung": "Gleiche Kontaktzahl, baumartig: die Paarnäherung ist die richtige Gleichung.",
    "Netz mit ungleichen Graden": "Bei sehr ungleichen Graden bleiben nur die Einzelnen.",
    "SIS im stabilen Zustand (N = 500)": "R0 = 2, τ = 0,01: N ≥ 150, die Gleichung genügt.",
    "SIS mit Korrektur (N = 60)": "N = 60: die Gleichung genügt nicht, mit der 1/N-Korrektur schon.",
    "SIS Aussterben (N = 80)": "Das Aussterben sieht nur die exakte Kette; die Einzelnen sprengen bei N = 80 das Budget.",
    "Räuber und Beute (Ω = 100)": "Die Gleichung dämpft; die Kette stirbt irgendwann aus.",
    "Kosten (N = 1000)": "Zähleinheiten je Verfahren.",
    "Sehr großes N mit Zufall": "Tau-Leaping oder Langevin zwischen Gleichung und Einzelnen.",
    "Zwei Abweichungen zugleich": "Netz und feste Dauer zugleich: keine Empfehlung.",
}
