"""Auswertung: Rechnungen der fünf Experimente und die Verdikte als reine Funktionen `verdict_*` (geben `(Art, Text)` zurück; die App ruft `getattr(st, Art)(Text)`).

Experiment 1: Wegweiser (mfv_wegweiser.py). Experiment 2: wie groß muss N sein (exakte Kette live bis N = 1000, darüber eingefroren).
Experiment 3: eine Gleichung, vier Fragen (exakte Kette gegen die Einzelnen). Experiment 4: SIS, Aussterben (exakte Kette, Rechengrenze der Einzelnen).
Experiment 5: die Regelprobe (nur eingefroren, aus `mfv_eingefroren.json`).
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import mfv_constants as C
import mfv_ereignis as E
import mfv_gleichung as G
import mfv_regel as R
import mfv_sir as S
import mfv_sis as SIS
import mfv_wegweiser as W
from mfv_format import ganz, gerundet, prozent, zahl

ORT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    frage: int = C.DEFAULT_FRAGE
    struktur: int = C.DEFAULT_STRUKTUR
    dauer: int = C.DEFAULT_DAUER
    r0: float = C.DEFAULT_R0
    i0: int = C.DEFAULT_I0
    n: int = C.DEFAULT_N
    grad: int = C.DEFAULT_GRAD
    tau: float = C.DEFAULT_TAU
    budget: int = C.DEFAULT_BUDGET
    n3: int = C.DEFAULT_N3
    laeufe: int = C.DEFAULT_LAEUFE
    seed: int = C.DEFAULT_SEED
    n4: int = C.DEFAULT_N4
    regel: int = C.DEFAULT_REGEL

    def antworten(self) -> W.Antworten:
        return W.Antworten(self.frage, self.struktur, self.dauer, self.r0, self.i0, self.n, self.grad, self.tau, float(self.budget))


@lru_cache(maxsize=1)
def eingefroren() -> dict:
    return json.loads((ORT / C.FROZEN_FILE).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- Experiment 1: Wegweiser
def analyse_wegweiser(s: Settings) -> W.Empfehlung:
    return W.empfehlung(s.antworten())


def verdict_wegweiser(e: W.Empfehlung) -> tuple[str, str]:
    kopf = f"**{e.urteil[0].upper() + e.urteil[1:]}.** Verfahren: {e.verfahren} (Regel {e.regel}, Stufe {e.stufe}). "
    return e.art, kopf + e.text


# ---------------------------------------------------------------- Experiment 2: wie groß muss N sein?
@dataclass(frozen=True)
class Zeile2:
    n: int
    fehler_mittel: float
    fehler_ausbleiben: float
    quelle: str          # „live“ oder „eingefroren“

    @property
    def n_mal_mittel(self) -> float:
        return self.n * self.fehler_mittel

    @property
    def n_mal_ausbleiben(self) -> float:
        return self.n * self.fehler_ausbleiben


@dataclass(frozen=True)
class WieGross:
    r0: float
    i0: int
    tau: float
    zeilen: tuple
    c_end: float | None
    c_q: float | None
    fehlend: tuple      # N-Werte ohne eingefrorene Zelle


def analyse_wie_gross(r0: float, i0: int, tau: float) -> WieGross:
    zeilen = []
    for n in C.N_RASTER_LIVE:
        if i0 >= n:
            continue
        pa, m, _ = S.im_ausbruch(S.endgroesse_verteilung(n, r0, i0), n, C.THETA)
        zeilen.append(Zeile2(n, abs(m - G.endgroesse(r0, i0 / n)), abs((1.0 - pa) - r0 ** (-i0)), "live"))
    fehlend = []
    for n in C.N_RASTER_FROZEN:
        z = [z for z in eingefroren()["e2"]["zellen"] if z["r0"] == r0 and z["i0"] == i0 and z["n"] == n]
        if z:
            zeilen.append(Zeile2(n, z[0]["fehler_mittel"], z[0]["fehler_ausbleiben"], "eingefroren"))
        else:
            fehlend.append(n)
    ok = r0 >= R.R0_MIN
    return WieGross(r0, i0, tau, tuple(zeilen), R.C_END[R.zeile(R.C_END, r0)] if ok else None, R.C_Q[R.zeile(R.C_Q, r0)] if ok else None, tuple(fehlend))


def verdict_wie_gross(r: WieGross) -> tuple[str, str]:
    stuetz = [z for z in r.zeilen if z.n >= R.N_MIN]
    zm = max(stuetz, key=lambda z: z.n_mal_mittel)
    zq = max(stuetz, key=lambda z: z.n_mal_ausbleiben)
    teil = (f"R0 = {gerundet(r.r0)}, I0 = {r.i0}, N von {C.N_RASTER_LIVE[0]} bis {ganz(max(z.n for z in r.zeilen))}: N·|Fehler| des Mittels im Ausbruch höchstens {zahl(zm.n_mal_mittel, 2)} (bei N = {ganz(zm.n)}), "
            f"des Ausbleibens höchstens {zahl(zq.n_mal_ausbleiben, 2)} (bei N = {ganz(zq.n)}). ")
    if r.c_end is None or r.i0 > R.I0_MAX:
        grund = f"R0 unter {zahl(R.R0_MIN, 1)}" if r.c_end is None else f"I0 über {R.I0_MAX}"
        return "info", teil + f"Die Regel schweigt ({grund}): dort ist kein fester Faktor gemessen; die Werte zeigen nur, wie N·|Fehler| hier verläuft."
    unter_m, unter_q = zm.n_mal_mittel <= r.c_end + 1e-9, zq.n_mal_ausbleiben <= r.c_q + 1e-9
    schwelle = f"Schwellen der Regel C = {zahl(r.c_end, 1)} (Mittel) und C = {zahl(r.c_q, 1)} (Ausbleiben): nötig sind N ≥ {ganz(math.ceil(r.c_end / r.tau))} bzw. N ≥ {ganz(math.ceil(r.c_q / r.tau))} bei τ = {gerundet(r.tau)}. "
    if unter_m and unter_q:
        return "success", teil + f"Beide bleiben unter den Schwellen der Regel ({schwelle.rstrip()}) Auf diesem Raster fällt der Fehler etwa wie 1/N (kein Gesetz: zwischen den Raster-N schwankt N·|Fehler|)."
    return "warning", teil + f"Mindestens ein Wert liegt über der Schwelle der Regel ({schwelle.rstrip()}) Die Regel ist hier für diese Zelle zu knapp."


# ---------------------------------------------------------------- Experiment 3: eine Gleichung, vier Fragen
@dataclass(frozen=True)
class FuenfFragen:
    n: int
    r0: float
    i0: int
    laeufe: int
    seed: int
    gleichung: float
    pa_exakt: float
    mittel_exakt: float
    sd_exakt: float
    unbedingt_exakt: float
    pa_sim: float
    mittel_sim: float
    se_mittel: float
    sd_sim: float
    unbedingt_sim: float
    se_unbedingt: float
    ereignisse_mittel: float
    gross: dict | None      # eingefrorene Zeile mit 10.000 Läufen, wenn die Einstellung passt
    verteilung: tuple = ()  # exakte Verteilung P[K] der Endgröße
    final: tuple = ()       # Endgrößen der Einzelnen


def analyse_fuenf_fragen(n: int, r0: float, i0: int, laeufe: int, seed: int) -> FuenfFragen:
    p = S.endgroesse_verteilung(n, r0, i0)
    pa_ex, m_ex, sd_ex = S.im_ausbruch(p, n, C.THETA)
    final, nev = E.endgroessen(seed, n, r0, i0, laeufe)
    pa, m, se, unb, se_unb = E.auswertung(final, n, C.THETA)
    anteil = final / n
    aus = anteil >= C.THETA - 1e-12
    sd_sim = float(anteil[aus].std(ddof=1)) if aus.sum() >= 2 else float("nan")
    gross = eingefroren()["e3"] if (n, r0, i0) == (eingefroren()["e3"]["n"], eingefroren()["e3"]["r0"], eingefroren()["e3"]["i0"]) else None
    return FuenfFragen(n, r0, i0, laeufe, seed, G.endgroesse(r0, i0 / n), pa_ex, m_ex, sd_ex, S.unbedingtes_mittel(p, n), pa, m, se, sd_sim, unb, se_unb, float(nev.mean()), gross,
                       tuple(p), tuple(int(x) for x in final))


def _was_die_gleichung_beantwortet(fehler: float, ausbleiben: float, unb: float, tau: float) -> str:
    """Welche der vier Fragen die Gleichung bei diesen Zahlen im Rahmen von τ beantwortet (die Streuung kennt sie nie)."""
    ok = [name for name, f in (("Mittel im Ausbruch", fehler), ("Ausbleiben", ausbleiben), ("unbedingtes Mittel", unb)) if abs(f) <= tau]
    if not ok:
        return f"Bei diesen Zahlen beantwortet die Gleichung keine der vier Fragen im Rahmen von τ = {gerundet(tau)}."
    if ok == ["Mittel im Ausbruch"]:
        return f"Bei diesen Zahlen beantwortet die Gleichung nur die Frage nach dem Mittel im Ausbruch (τ = {gerundet(tau)})."
    return f"Bei diesen Zahlen beantwortet die Gleichung im Rahmen von τ = {gerundet(tau)} die Fragen: {', '.join(ok)}; die Streuung kennt sie nicht."


def verdict_fuenf_fragen(r: FuenfFragen, tau: float) -> tuple[str, str]:
    fehler = r.mittel_exakt - r.gleichung
    ausbleiben = 1.0 - r.pa_exakt
    unb = r.unbedingt_exakt - r.gleichung
    teil = (f"N = {ganz(r.n)}, R0 = {gerundet(r.r0)}, I0 = {r.i0}, exakt gerechnet. Mittel im Ausbruch: Gleichung {zahl(r.gleichung, 4)}, exakt {zahl(r.mittel_exakt, 4)}, Fehler {zahl(fehler, 4)} "
            f"({'genügt' if abs(fehler) <= tau else 'genügt nicht'} für τ = {gerundet(tau)}). Ausbleiben: die Gleichung sagt 0, exakt {zahl(ausbleiben, 4)} (Fehler {zahl(ausbleiben, 2)}). "
            f"Unbedingtes Mittel der Endgröße (alle Läufe): Fehler {zahl(unb, 2)}. Streuung der Endgröße im Ausbruch: die Gleichung kennt keine, exakt {zahl(r.sd_exakt, 4)}. "
            + _was_die_gleichung_beantwortet(fehler, ausbleiben, unb, tau) + " ")
    if r.se_mittel == r.se_mittel and r.se_mittel > abs(fehler):
        sim = (f"Mit {r.laeufe} Einzelnen (Zufalls-Seed {r.seed}) liegt der Standardfehler des Mittels im Ausbruch ({zahl(r.se_mittel, 4)}) über dem Fehler der Gleichung ({zahl(abs(fehler), 4)}): "
               "die Einzelnen sehen den Unterschied nicht; das Urteil „genügt“ kommt aus der exakten Kette.")
    else:
        sim = (f"Mit {r.laeufe} Einzelnen (Zufalls-Seed {r.seed}) liegt der Standardfehler des Mittels im Ausbruch bei {zahl(r.se_mittel, 4)}, unter dem Fehler der Gleichung ({zahl(abs(fehler), 4)}): "
               "hier sehen die Einzelnen den Unterschied.")
    return ("success" if abs(fehler) <= tau else "warning"), teil + sim


# ---------------------------------------------------------------- Experiment 4: SIS, Aussterben
@dataclass(frozen=True)
class SisAussterben:
    n: int
    r0: float
    budget: int
    xs: float
    mittel: float
    erste_ordnung: float
    dauer: float
    lauf_schritte: float
    n_max: int
    nu: tuple
    tabelle: tuple       # ((R0, (n_max je Budget)), …)


@lru_cache(maxsize=8)
def _tabelle_n_max() -> tuple:
    return tuple((r0, tuple(SIS.n_max(r0, b) for b in C.BUDGET_OPTIONEN)) for r0 in (1.5, 2.0, 3.0))


def analyse_sis(n: int, r0: float, budget: int) -> SisAussterben:
    nu, mittel = SIS.quasistationaer(n, r0)
    return SisAussterben(n, r0, budget, G.sis_gleichgewicht(r0), mittel, G.sis_erste_ordnung(n, r0), SIS.dauer_vom_gleichgewicht(n, r0), SIS.lauf_schritte(n, r0),
                         SIS.n_max(r0, budget), tuple(float(x) for x in nu), _tabelle_n_max())


def verdict_sis(r: SisAussterben) -> tuple[str, str]:
    teil = (f"N = {ganz(r.n)}, R0 = {gerundet(r.r0)}: die Gleichung sagt „bleibt für immer“ bei x* = {zahl(r.xs, 4)}; exakt stirbt es nach im Mittel {ganz(r.dauer)} Genesungsdauern aus "
            f"(Start am gerundeten Gleichgewicht). Der Mittelwert der noch laufenden Epidemien liegt bei {zahl(r.mittel, 4)}, {zahl(abs(r.mittel - r.xs), 4)} "
            f"{'unter' if r.mittel < r.xs else 'über'} der Gleichung. ")
    kosten = f"Ein Lauf der Einzelnen bis zum Aussterben kostet {ganz(r.lauf_schritte)} Lauf-Schritte. "
    if r.n_max >= r.n:
        return "success", teil + kosten + f"100 Läufe bleiben im Budget von {ganz(r.budget)} Lauf-Schritten bis N = {r.n_max}: die Einzelnen tragen hier; die Dauer aus der exakten Kette braucht nur {ganz(r.n)} Rekursionsschritte (eine andere Zähleinheit als Lauf-Schritte)."
    nm = f"bis N = {r.n_max}" if r.n_max > 0 else "gar nicht"
    return "warning", teil + kosten + f"100 Läufe tragen im Budget von {ganz(r.budget)} Lauf-Schritten nur {nm}; hier sieht nur die exakte Kette das Aussterben."


# ---------------------------------------------------------------- Experiment 5: die Regelprobe
REGEL_SCHLUESSEL = {0: ("r1", "r1"), 1: ("r2", "r2"), 2: ("sis_gleichung", "sis_gleichung"), 3: ("sis_erste_ordnung", "sis_erste_ordnung")}


@dataclass(frozen=True)
class Regelprobe:
    regel: int
    name: str
    rueck_neu: dict
    rueck_alt: dict
    gross_neu: dict
    gross_alt: dict
    neu: dict
    gegenfaelle: tuple
    sha256: str
    sha_passt: bool


def analyse_regelprobe(regel: int) -> Regelprobe:
    e5 = eingefroren()["e5"]
    schl = REGEL_SCHLUESSEL[regel][0]
    gegen_namen = {0: "R1", 1: "R2", 2: "R7 Gleichung", 3: "R7 1. Ordnung"}
    import mfv_pruefsumme as P
    return Regelprobe(regel, C.REGEL_NAMEN[regel], e5["rueckschau"][f"{schl}_angepasst"], e5["rueckschau"][f"{schl}_erste_fassung"], e5["gross"][f"{schl}_angepasst"],
                      e5["gross"][f"{schl}_erste_fassung"], e5["neu"][schl], tuple(g for g in e5["gegenfaelle"] if g["regel"] == gegen_namen[regel]), e5["regel_sha256"],
                      e5["regel_sha256"] == P.regel_pruefsumme())


def _zaehlzeile(z: dict) -> str:
    return (f"{ganz(z['paare'])} Paare (Zelle, Toleranz): Treffer {ganz(z['treffer'])}, Fehlalarm {ganz(z['fehlalarm'])}, verpasst {ganz(z['verpasst'])}; "
            f"„immer Gleichung“ liegt in {ganz(z['immer_falsch'])} Paaren falsch")


def verdict_regelprobe(r: Regelprobe) -> tuple[str, str]:
    neu = r.neu
    immer_treffer = neu["paare"] - neu["immer_falsch"]
    teil = (f"{r.name}. Neue Zellen (Vorhersage, nach Festlegen der Regel gerechnet): {_zaehlzeile(neu)}. "
            f"Die Regel trifft in {ganz(neu['treffer'])} von {ganz(neu['paare'])} Paaren, „immer Gleichung“ wäre in {ganz(immer_treffer)} richtig. ")
    if neu["fehlalarm"] == 0:
        art = "success"
        tail = (f"Kein Fehlalarm in den gezählten Zellen: in keiner sagt die Regel „genügt“, wo die Gleichung danebenliegt (die Reserve erklärt das, ist aber keine Garantie); den Preis zahlt sie mit "
                f"{ganz(neu['verpasst'])} verpassten Zellen, in denen die Gleichung doch genügt hätte. Die Konstanten stammen aus derselben Modellfamilie; das ist keine unabhängige Prüfung.")
    else:
        art = "warning"
        tail = (f"{ganz(neu['fehlalarm'])} Fehlalarme: die Regel sagt „genügt“, wo die Gleichung danebenliegt. Sie gilt dort nicht; die Konstanten zu ändern wäre „v2, nachträglich“. "
                "Die Konstanten stammen aus derselben Modellfamilie; das ist keine unabhängige Prüfung.")
    if not r.sha_passt:
        art = "warning"
        tail += " Die Regeldatei hat sich seit der Rechnung geändert (Prüfsumme weicht ab): die Tabelle gilt für die frühere Fassung."
    return art, teil + tail
