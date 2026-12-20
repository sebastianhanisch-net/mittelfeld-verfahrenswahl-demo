"""Der Wegweiser: aus fünf Antworten (Frage, Struktur, Zahlen, Dauer, Rechenbudget) das Verfahren, die Regel, die Fundstelle, die Stufe und das Urteil.

Reine Funktionen ohne Streamlit. Die Zahlenregeln R1, R2 und R7 stehen in `mfv_regel.py` (mit Prüfsumme); alle anderen Zeilen sind Verweise auf Messungen, die diese
Demo selbst gerechnet hat (Stufe H, A) oder auf eine Schwester-Demo (Stufe B, Zitat in `mfv_bands.json`, vom Test gegen deren README geprüft).

Stufen: H = exakt gerechnet (zweiter Rechenweg im Test; bei den Faustregeln R1, R2 und R7 aus exakt gerechneten Rastern abgeleitet, mit Reserve), A = in dieser Demo neu gemessen (Zufalls-Seed), B = Zahl einer Schwester-Demo, B* = nur Bericht, nicht nachgeprüft, – = nicht gemessen.
Urteile: „genügt“ (Art success), „genügt nicht“ (warning), „keine Aussage“ (info), „keine Empfehlung“ (info).
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import mfv_constants as C
import mfv_gleichung as G
import mfv_regel as R
import mfv_sir as S
import mfv_sis as SIS
from mfv_format import ganz, gerundet, zahl

BAENDER = json.loads((Path(__file__).resolve().parent / "mfv_bands.json").read_text(encoding="utf-8"))
BAENDER = {k: v for k, v in BAENDER.items() if not k.startswith("_")}

URTEIL_GENUEGT, URTEIL_NICHT, URTEIL_KEINE_AUSSAGE, URTEIL_KEINE_EMPFEHLUNG = "genügt", "genügt nicht", "keine Aussage", "keine Empfehlung"
ART = {URTEIL_GENUEGT: "success", URTEIL_NICHT: "warning", URTEIL_KEINE_AUSSAGE: "info", URTEIL_KEINE_EMPFEHLUNG: "info"}
ALLE_REGELN = ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12")

V_GLEICHUNG = "Gleichung (Mittelfeld)"
V_KETTE = "exakte Kette (Verteilung der Endgröße)"
V_EINZELNE = "Einzelne (Ereignisliste)"


@dataclass(frozen=True)
class Antworten:
    frage: int = C.DEFAULT_FRAGE
    struktur: int = C.DEFAULT_STRUKTUR
    dauer: int = C.DEFAULT_DAUER
    r0: float = C.DEFAULT_R0
    i0: int = C.DEFAULT_I0
    n: int = C.DEFAULT_N
    grad: int = C.DEFAULT_GRAD
    tau: float = C.DEFAULT_TAU
    budget: float = float(C.DEFAULT_BUDGET)


@dataclass(frozen=True)
class Empfehlung:
    regel: str
    urteil: str
    verfahren: str
    stufe: str
    fundstelle: str
    text: str
    zaehleinheit: str
    kosten: tuple

    @property
    def art(self) -> str:
        return ART[self.urteil]


def band(schluessel: str) -> str:
    """Wert einer Schwester-Demo mit Demo und Bedingung (aus mfv_bands.json)."""
    b = BAENDER[schluessel]
    return f"{b['wert']} ({b['demo']}; {b['bedingung']})"


def fundstelle_band(*schluessel: str) -> str:
    return "; ".join(f"{BAENDER[k]['demo']}, README" for k in dict.fromkeys(schluessel))


# ---------------------------------------------------------------- Kosten (nur Zähleinheiten)
def kosten_zeilen(a: Antworten, sis: bool = False) -> tuple:
    """Zähleinheiten je Verfahren bei den eingegebenen Zahlen. Keine Sekunden: die hängen vom Rechner ab."""
    n = a.n
    if sis:
        zeilen = ["Gleichung: eine Formel (x* = 1 − 1/R0), dazu die Korrektur c/N",
                  f"exakte Kette: Rückwärtsrekursion mit {ganz(n)} Schritten für die erwartete Dauer; die quasistationäre Verteilung braucht eine dichte Zerlegung der Größe {ganz(n)} × {ganz(n)}"]
        s = SIS.lauf_schritte(n, a.r0) if n < 1000 else float("inf")
        zeilen.append(f"Einzelne: {ganz(s)} Lauf-Schritte je Lauf bis zum Aussterben (E[T]·Λ), mal Zahl der Läufe" if math.isfinite(s) else
                      "Einzelne: über 10^300 Lauf-Schritte je Lauf bis zum Aussterben (E[T]·Λ), mal Zahl der Läufe")
        return tuple(zeilen)
    z, it = G.endgroesse(a.r0, min(0.5, a.i0 / n), iterationen=True)
    i0 = min(a.i0, n)
    return (f"Gleichung: {ganz(it)} Auswertungen der Fixpunktiteration (R0 = {gerundet(a.r0)}, i0 = I0/N)",
            f"exakte Kette: {ganz(S.zustaende(n, i0))} Zustände (wächst mit N²)",
            f"Einzelne: höchstens {ganz(2 * n - i0)} Ereignisse je Lauf (2N − I0), mal Zahl der Läufe")


def _e(regel, urteil, verfahren, stufe, fundstelle, text, a, einheit, sis=False):
    return Empfehlung(regel, urteil, verfahren, stufe, fundstelle, text, einheit, kosten_zeilen(a, sis))


EINHEIT_SIR = "Zustände der Kette (s, i) bzw. Ereignisse je Lauf der Einzelnen"
EINHEIT_SIS = "Lauf-Schritte (gleichmäßigte Kette) bzw. Rekursionsschritte der erwarteten Dauer"

VORAUS_R1 = "gut durchmischt, exponentielle Dauer, R0 ≥ 1,5, I0 ≤ 5, N ≥ 100, Ausbruch = Endgröße ≥ 10 % von N, Gleichung mit i0 = I0/N, τ absolut als Anteil von N"


# ---------------------------------------------------------------- Regeln
def _r12(a: Antworten) -> Empfehlung:
    sis = a.frage in (C.FRAGE_SIS_MITTEL, C.FRAGE_SIS_AUSSTERBEN, C.FRAGE_SCHWINGUNG)
    wo = "SIS und Räuber-Beute sind nur für alle mit allen und exponentielle Dauer gemessen" if sis else "ein Netz und eine nicht exponentielle Dauer zugleich sind nicht gemessen"
    return _e("R12", URTEIL_KEINE_EMPFEHLUNG, "keine Empfehlung (nicht gemessen)", "–", "keine Messung",
              f"Zwei Abweichungen vom gut durchmischten Verbund mit exponentieller Dauer wirken zugleich: {wo}, und die Wirkungen addieren sich nicht einfach. "
              "Die Demo gibt hier keine Empfehlung; die Einzelnen rechnen es, ohne dass diese Demo ihren Fehler kennt.", a, EINHEIT_SIR, sis)


def _r1(a: Antworten) -> Empfehlung:
    n, r0, i0, tau = a.n, a.r0, a.i0, a.tau
    stelle = "mfv_regel.py (R1); Messung in Experiment 2; mittelfeld-sir-demo, README (Fehler gegen N)"
    if a.dauer != C.DAUER_EXPONENTIELL:
        return _e("R1", URTEIL_KEINE_AUSSAGE, V_EINZELNE, "–", stelle, "Die Konstanten der Regel sind nur für die exponentielle Dauer gemessen; bei fester oder ungleicher Dauer "
                  "ist das Mittel im Ausbruch nicht gemessen. Einzelne mit der passenden Dauer rechnen es.", a, EINHEIT_SIR)
    gruende = []
    if r0 < R.R0_MIN:
        gruende.append(f"R0 = {gerundet(r0)} liegt unter {zahl(R.R0_MIN, 1)}: dort ist N·|Fehler| kein fester Faktor (R0 = 1,3, N = 1000: Fehler 0,0121, das liegt über τ = 0,01 und unter 0,03; bei R0 = 1,2 wechselt der Fehler das Vorzeichen)")
    if i0 > R.I0_MAX:
        gruende.append(f"I0 = {i0} liegt über {R.I0_MAX}: größere Anfangszahlen sind nicht gemessen")
    if n < R.N_MIN:
        gruende.append(f"N = {ganz(n)} liegt unter {R.N_MIN}: dort wächst N·|Fehler| noch")
    if gruende:
        return _e("R1", URTEIL_KEINE_AUSSAGE, V_KETTE, "H", stelle,
                  "Keine Aussage: " + "; ".join(gruende) + ". Die exakte Kette rechnet die Verteilung der Endgröße ohne Näherung (Voraussetzungen der Regel: " + VORAUS_R1 + ").", a, EINHEIT_SIR)
    c = R.C_END[R.zeile(R.C_END, r0)]
    noetig = c / tau
    if n * tau >= c - 1e-9:
        return _e("R1", URTEIL_GENUEGT, V_GLEICHUNG, "H", stelle,
                  f"Die Gleichung genügt für das Mittel der Endgröße im Ausbruch: N·τ = {zahl(n * tau, 2)} liegt über der Schwelle C = {zahl(c, 1)} (Zeile R0 ab {zahl(R.zeile(R.C_END, r0), 1)}), "
                  f"das heißt N ≥ {ganz(math.ceil(noetig))}. Voraussetzungen: {VORAUS_R1}. Die Gleichung beantwortet nur diese Frage: Ausbleiben, Streuung und Verlauf nicht. "
                  f"Zum Vergleich der Fehler der Gleichung in Prozent: {band('s1_fehler')}.", a, EINHEIT_SIR)
    return _e("R1", URTEIL_NICHT, "exakte Kette oder Einzelne", "H", stelle,
              f"Die Gleichung genügt hier nicht für τ = {gerundet(tau)}: N·τ = {zahl(n * tau, 2)} liegt unter der Schwelle C = {zahl(c, 1)}; nötig wäre N ≥ {ganz(math.ceil(noetig))}. "
              f"Besser die exakte Kette (bis N = 10.000, Zustände siehe unten) oder Einzelne. Voraussetzungen: {VORAUS_R1}.", a, EINHEIT_SIR)


def _r2(a: Antworten) -> Empfehlung:
    n, r0, i0, tau = a.n, a.r0, a.i0, a.tau
    stelle = "mfv_regel.py (R2); ausbruch-bleibt-aus-demo, README"
    gleich_nie = "Die Gleichung selbst sagt „Ausbruch immer“, also Ausbleiben 0 (bei N = 1000, R0 = 2, I0 = 1 exakt 0,5021: Fehler 0,50; nicht zu verwechseln mit dem Fehler 0,40 des unbedingten Mittels der Endgröße)."
    if a.dauer == C.DAUER_FEST:
        q = G.ausbleiben_feste_dauer(r0, i0)
        return _e("R2", URTEIL_NICHT, "Verzweigung mit Poisson-Nachkommen (q = e^(R0(q−1))) oder Einzelne", "B", stelle + "; " + fundstelle_band("s2_fest"),
                  f"Bei fester Dauer ist (1/R0)^I0 falsch: für N → ∞ bleibt der Ausbruch mit {zahl(100 * q, 2)} % aus statt mit {zahl(100 * G.ausbleiben_verzweigung(r0, i0), 2)} % (hier gerechnet aus q = exp(R0·(q − 1)), q^I0). "
                  f"Zum Vergleich {band('s2_fest')}. {gleich_nie}", a, EINHEIT_SIR)
    if a.dauer == C.DAUER_UNGLEICH:
        return _e("R2", URTEIL_KEINE_AUSSAGE, "gemischt-geometrische Verzweigung oder Einzelne", "B", stelle + "; " + fundstelle_band("s2_gamma"),
                  f"Bei ungleicher Ansteckungskraft hängt das Ausbleiben an der Streuung der Ansteckungskraft: {band('s2_gamma')}. Für andere Werte von k und R0 gibt die Demo keine Zahl. {gleich_nie}", a, EINHEIT_SIR)
    gruende = []
    if r0 < R.R0_MIN:
        gruende.append(f"R0 = {gerundet(r0)} liegt unter {zahl(R.R0_MIN, 1)}")
    if i0 > R.I0_MAX:
        gruende.append(f"I0 = {i0} liegt über {R.I0_MAX}")
    if n < R.N_MIN:
        gruende.append(f"N = {ganz(n)} liegt unter {R.N_MIN}")
    if gruende:
        return _e("R2", URTEIL_KEINE_AUSSAGE, V_KETTE, "H", stelle, "Keine Aussage: " + "; ".join(gruende) + ". Die exakte Kette gibt das Ausbleiben ohne Näherung. " + gleich_nie, a, EINHEIT_SIR)
    c = R.C_Q[R.zeile(R.C_Q, r0)]
    noetig = c / tau
    if n * tau >= c - 1e-9:
        return _e("R2", URTEIL_GENUEGT, f"(1/R0)^I0 = {zahl(G.ausbleiben_verzweigung(r0, i0), 4)} (Verzweigungsnäherung, nicht die Gleichung)", "H", stelle,
                  f"Die Faustregel (1/R0)^I0 genügt: N·τ = {zahl(n * tau, 2)} liegt über C = {zahl(c, 1)}, das heißt N ≥ {ganz(math.ceil(noetig))}; sie gilt nur bei exponentieller Dauer "
                  f"und gleichen Einzelnen. Zum Vergleich {band('s2_ausbleiben')}; bei mehr Anfangsangesteckten braucht der Grenzwert größeres N: {band('s2_i0')}. {gleich_nie}", a, EINHEIT_SIR)
    return _e("R2", URTEIL_NICHT, V_KETTE, "H", stelle,
              f"Die Faustregel (1/R0)^I0 genügt hier nicht für τ = {gerundet(tau)}: N·τ = {zahl(n * tau, 2)} liegt unter C = {zahl(c, 1)}; nötig wäre N ≥ {ganz(math.ceil(noetig))}. {gleich_nie}", a, EINHEIT_SIR)


def _r3(a: Antworten) -> Empfehlung:
    stelle = "mittelfeld-sir-demo, README (Verlauf, Gipfelzeit)"
    if a.dauer != C.DAUER_EXPONENTIELL:
        return _e("R3", URTEIL_KEINE_AUSSAGE, V_EINZELNE, "–", stelle, "Der Verlauf bei fester oder ungleicher Dauer ist nicht gemessen; Einzelne mit der passenden Dauer rechnen ihn.", a, EINHEIT_SIR)
    if a.n <= 10000:
        return _e("R3", URTEIL_NICHT, V_EINZELNE + "; die Gleichung nur als Mittelkurve", "B", stelle + "; " + fundstelle_band("s1_gipfel", "s1_gipfel_gross"),
                  f"Die Gleichung ergibt eine einzige Kurve; der Gipfel eines Laufs kommt zu einer anderen Zeit und streut. {band('s1_gipfel')}; {band('s1_gipfel_gross')}. "
                  "Für den Verlauf eines einzelnen Ausbruchs und seine Gipfelzeit braucht es die Einzelnen.", a, EINHEIT_SIR)
    return _e("R3", URTEIL_KEINE_AUSSAGE, V_EINZELNE, "B*", stelle, "Über N = 10.000 sind Verlauf und Gipfelzeit in den Schwester-Demos nicht gemessen; die Einzelnen rechnen sie.", a, EINHEIT_SIR)


def _r4(a: Antworten) -> Empfehlung:
    stelle = "mfv_sir.py (Experiment 2 und 3); mittelfeld-sir-demo, README (Hybrid)"
    if a.dauer != C.DAUER_EXPONENTIELL:
        return _e("R4", URTEIL_NICHT, V_EINZELNE, "–", stelle, "Streuung und Verteilung kennt die Gleichung nicht; die exakte Kette gilt nur bei exponentieller Dauer, hier bleiben die Einzelnen.", a, EINHEIT_SIR)
    if a.n <= 10000:
        return _e("R4", URTEIL_NICHT, V_KETTE, "H", stelle + "; " + fundstelle_band("s1_hybrid"),
                  "Streuung und Verteilung der Endgröße kennt die Gleichung nicht (sie gibt eine Zahl). Die exakte Kette gibt die ganze Verteilung ohne Näherung; "
                  f"der Hybrid aus Einzelnen und Gleichung taugt dafür nicht: {band('s1_hybrid')}.", a, EINHEIT_SIR)
    return _e("R4", URTEIL_NICHT, V_EINZELNE, "B", stelle + "; " + fundstelle_band("s1_hybrid"),
              f"Über N = 10.000 wird die Kette zu teuer ({ganz(S.zustaende(a.n, min(a.i0, a.n)))} Zustände); die Einzelnen zeigen die Streuung. Der Hybrid taugt dafür nicht: {band('s1_hybrid')}.", a, EINHEIT_SIR)


def _netz(a: Antworten) -> Empfehlung:
    """R5 (Gitter), R6 (Zufallsnetze, Netze mit ungleichen Graden)."""
    frage_mittel = a.frage == C.FRAGE_MITTEL
    ausser = "" if frage_mittel else " Für diese Frage ist auf Netzen nichts gemessen; die Aussage gilt für die Endgröße."
    if a.struktur == C.STRUKTUR_GITTER:
        return _e("R5", URTEIL_NICHT, V_EINZELNE + " auf dem Gitter", "B", "raum-und-netz-ausbreitung-demo, README (Torus)",
                  f"Auf dem Gitter trägt die Gleichung nicht: {band('s3_torus')}. Der Ausbruch beginnt dort erst bei einer höheren Ansteckungswahrscheinlichkeit als die Gleichung sagt." + ausser, a, EINHEIT_SIR)
    if a.struktur == C.STRUKTUR_GNP:
        k = a.grad
        beta = a.r0 / k
        t = G.uebertragung(beta)
        r0_neu = G.r0_zufallsnetz(k, beta)
        rho = min(0.5, a.i0 / a.n)
        z_neu, z_std = G.endgroesse(r0_neu, rho), G.endgroesse(a.r0, rho)
        return _e("R6", URTEIL_KEINE_AUSSAGE, f"Gleichung mit R0 = ⟨k⟩·T = {zahl(r0_neu, 3)} (nicht β·⟨k⟩ = {zahl(a.r0, 3)})", "H",
                  "mfv_gleichung.py (Perkolationsformel); raum-und-netz-ausbreitung-demo, README",
                  f"Auf dem Zufallsnetz G(n,p) mit ⟨k⟩ = {k} und β = {zahl(beta, 3)} je Kante (Genesungsrate 1) ist T = β/(β + 1) = {zahl(t, 3)}; die Gleichung braucht R0 = ⟨k⟩·T = {zahl(r0_neu, 3)}. "
                  f"Die Standardgleichung mit R0 = {zahl(a.r0, 3)} gibt die Endgröße {zahl(z_std, 3)}, die richtige {zahl(z_neu, 3)} (Anfangsanteil i0 = I0/N = {zahl(rho, 4)}). "
                  f"Das gilt für N → ∞; bei endlichem N weicht der Einsatz des Ausbruchs ab: {band('s3_netze')}. Eine Toleranz τ nennt die Demo hier nicht." + ausser, a, EINHEIT_SIR)
    if a.struktur == C.STRUKTUR_REGULAER:
        art = URTEIL_NICHT if a.n <= 1000 else URTEIL_KEINE_AUSSAGE
        return _e("R6", art, "Paarnäherung (zufällig reguläre, baumartige Netze)", "B", "paarnaeherung-demo, README",
                  f"Auf einem zufälligen Netz mit gleich vielen Kontakten braucht die Gleichung die Paarnäherung; die einfache Gleichung liegt zwischen den Schwellen weit daneben ({band('s4_faktor')}). "
                  f"Bei endlichem N liegt auch die Paarnäherung über der Simulation: {band('s4_n')}." + ausser, a, EINHEIT_SIR)
    return _e("R6", URTEIL_NICHT, V_EINZELNE + " auf dem Netz", "B", "raum-und-netz-ausbreitung-demo, README (Barabási-Albert)",
              f"Bei sehr ungleichen Kontaktzahlen trifft keine Gleichung dieser Demo den Einsatz: {band('s3_ba')}. Die Perkolationsformel nimmt unabhängige Grade an, das Barabási-Albert-Netz erfüllt das nicht. Es bleiben die Einzelnen." + ausser, a, EINHEIT_SIR)


def _r7(a: Antworten) -> Empfehlung:
    n, r0, tau = a.n, a.r0, a.tau
    stelle = "mfv_regel.py (R7); korrektur-endliches-n-demo, README"
    gl, k1 = R.regel_sis(n, r0, tau)
    if gl == "keine Aussage":
        grund = f"R0 = {gerundet(r0)} liegt unter {zahl(R.R0_MIN, 1)}" if r0 < R.R0_MIN else f"N = {ganz(n)} liegt unter {R.N_SIS_MIN}"
        return _e("R7", URTEIL_KEINE_AUSSAGE, "exakte Kette (quasistationäre Verteilung)", "H", stelle,
                  f"Keine Aussage: {grund}. Die Regel gilt für N ≥ {R.N_SIS_MIN} und R0 ≥ {zahl(R.R0_MIN, 1)}; dort rechnet die exakte Kette den Mittelwert ohne Näherung "
                  f"(bei kleinem N kann er über der Gleichung liegen; {band('s6_vorzeichen')}).", a, EINHEIT_SIS, True)
    ng, nk = R.n_noetig_sis_gleichung(r0, tau), R.n_noetig_sis_erste_ordnung(r0, tau)
    voraus = "gut durchmischt, exponentielle Dauer, quasistationär (bedingt auf Nicht-Aussterben), N ≥ 20, R0 ≥ 1,5, τ absolut als Anteil der Befallenen"
    zusatz = (f"Die Faustregel hat den Faktor {zahl(R.F_SIS, 1)} als Reserve. Die Toleranz ist absolut (τ); die Zahlen der Schwester-Demo beziehen sich auf die Lücke relativ zu x*: {band('s6_genuegt')}.")
    if gl == "genuegt":
        return _e("R7", URTEIL_GENUEGT, V_GLEICHUNG + " (x* = 1 − 1/R0)", "H", stelle,
                  f"Im stabilen Zustand genügt die Gleichung für den Anteil der Befallenen: N = {ganz(n)} liegt über {ganz(math.ceil(ng))} (= 1,5/((R0 − 1)·τ)). Voraussetzungen: {voraus}. {zusatz}", a, EINHEIT_SIS, True)
    if k1 == "genuegt":
        return _e("R7", URTEIL_GENUEGT, "Gleichung mit 1/N-Korrektur (x* + c/N, c = −1/(R0 − 1))", "H", stelle,
                  f"Die Gleichung genügt hier nicht (nötig N ≥ {ganz(math.ceil(ng))}), die Korrektur erster Ordnung schon (nötig N ≥ {ganz(math.ceil(nk))}). Voraussetzungen: {voraus}. {zusatz}", a, EINHEIT_SIS, True)
    return _e("R7", URTEIL_NICHT, "exakte Kette (quasistationäre Verteilung)", "H", stelle,
              f"Weder die Gleichung (nötig N ≥ {ganz(math.ceil(ng))}) noch die Korrektur erster Ordnung (nötig N ≥ {ganz(math.ceil(nk))}) genügt für τ = {gerundet(tau)}; "
              f"die exakte Kette rechnet den Mittelwert ohne Näherung (bis N = 640 live). Voraussetzungen: {voraus}. {zusatz}", a, EINHEIT_SIS, True)


def _r8(a: Antworten) -> Empfehlung:
    n, r0 = a.n, a.r0
    stelle = "mfv_sis.py (Experiment 4); quasizyklen-aussterben-demo, README"
    nm = SIS.n_max(r0, a.budget)
    et = SIS.dauer_vom_gleichgewicht(n, r0) if n < 1000 else float("inf")
    einzelne = (f"Die Einzelnen (100 Läufe bis zum Aussterben, Budget {ganz(a.budget)} Lauf-Schritte) reichen nur bis N = {nm}" if nm > 0 else
                f"Die Einzelnen (100 Läufe bis zum Aussterben) sprengen schon bei N = 6 das Budget von {ganz(a.budget)} Lauf-Schritten")
    ok = n <= nm
    return _e("R8", URTEIL_GENUEGT if ok else URTEIL_NICHT, "exakte Kette (erwartete Dauer aus der Rückwärtsrekursion)", "H", stelle,
              f"Das Aussterben im stabilen Zustand sieht nur die Kette: die Gleichung sagt „bleibt für immer“. Erwartete Dauer ab dem Gleichgewicht bei N = {ganz(n)}, R0 = {gerundet(r0)}: {ganz(et)} Genesungsdauern. "
              f"{einzelne}; N = {ganz(n)} liegt {'darunter, die Einzelnen tragen' if ok else 'darüber, die Einzelnen tragen nicht'}. Zum Vergleich {band('s5_grenze')}.", a, EINHEIT_SIS, True)


def _r9(a: Antworten) -> Empfehlung:
    xs, ys, re, im, periode = G.raeuber_beute_satz1()
    stelle = "mfv_gleichung.py (Eigenwerte); quasizyklen-aussterben-demo, README"
    text = (f"Die Gleichung (Satz 1: a = 1, κ = 2, c = 1, m = 0,5) hat ihr Gleichgewicht bei x* = {zahl(xs, 2)}, y* = {zahl(ys, 2)} und dort die Eigenwerte {zahl(re, 3)} ± {zahl(im, 4)}·i "
            f"(Periode {zahl(periode, 2)}): sie schwingt gedämpft und kommt zur Ruhe. Die Einzelnen zeigen anhaltende Schwingungen bis zum Aussterben (Schwester-Demo, Satz 1; hier nicht nachgerechnet).")
    if a.n <= 100:
        return _e("R9", URTEIL_NICHT, "exakte Kette (Dauer bis zum Aussterben) und Einzelne", "B", stelle + "; " + fundstelle_band("s5_dauer", "s5_gedaempft"),
                  f"{text} Die Dauer bis zum ersten Aussterben: {band('s5_dauer')}. Für Ω = {ganz(a.n)}.", a, EINHEIT_SIS)
    return _e("R9", URTEIL_KEINE_AUSSAGE, "Einzelne (Sprungkette)", "H", stelle, f"{text} Über Ω = 100 ist die Dauer in der Schwester-Demo nicht gemessen.", a, EINHEIT_SIS)


def _r10(a: Antworten) -> Empfehlung:
    z, it = G.endgroesse(a.r0, min(0.5, a.i0 / a.n), iterationen=True)
    return _e("R10", URTEIL_KEINE_AUSSAGE, "wählbar: die Zeilen unten", "H", "mfv_sir.py, mfv_ereignis.py (Zähler)",
              "Die Kosten stehen in Zähleinheiten, nicht in Sekunden (Sekunden hängen vom Rechner ab; die Rechenzeit der Demo steht im Bauprotokoll): die Gleichung braucht nur eine Fixpunktiteration, die exakte Kette "
              "wächst mit N², jeder Lauf der Einzelnen kostet bis zu 2N Ereignisse. Welches Verfahren genügt, sagt die jeweilige Frage oben.", a, EINHEIT_SIR)


def _r11(a: Antworten) -> Empfehlung:
    return _e("R11", URTEIL_KEINE_AUSSAGE, "Tau-Leaping oder Langevin (Schrittweite wie beim Euler-Verfahren der Gleichung)", "B", "mittelfeld-sir-demo, README (Leiter)",
              f"Bei sehr großem N, wo die Einzelnen zu teuer und die Gleichung zu glatt sind, liegen Tau-Leaping und Langevin dazwischen: {band('s1_leiter')}. "
              "Mit zufälligen Ausbrüchen und ihrem Aussterben gehen sie schlecht um; dort bleiben die Einzelnen. Die Demo rechnet beide Verfahren nicht selbst.", a, EINHEIT_SIR)


def empfehlung(a: Antworten) -> Empfehlung:
    """Die Empfehlung zu den fünf Antworten."""
    sir = a.frage in (C.FRAGE_MITTEL, C.FRAGE_AUSBLEIBEN, C.FRAGE_VERLAUF, C.FRAGE_STREUUNG)
    sis = a.frage in (C.FRAGE_SIS_MITTEL, C.FRAGE_SIS_AUSSTERBEN, C.FRAGE_SCHWINGUNG)
    if sir and a.struktur != C.STRUKTUR_ALLE and a.dauer != C.DAUER_EXPONENTIELL:
        return _r12(a)
    if sis and (a.struktur != C.STRUKTUR_ALLE or a.dauer != C.DAUER_EXPONENTIELL):
        return _r12(a)
    if sir and a.struktur != C.STRUKTUR_ALLE:
        return _netz(a)
    return {C.FRAGE_MITTEL: _r1, C.FRAGE_AUSBLEIBEN: _r2, C.FRAGE_VERLAUF: _r3, C.FRAGE_STREUUNG: _r4, C.FRAGE_SIS_MITTEL: _r7, C.FRAGE_SIS_AUSSTERBEN: _r8,
            C.FRAGE_SCHWINGUNG: _r9, C.FRAGE_KOSTEN: _r10, C.FRAGE_LEITER: _r11}[a.frage](a)
