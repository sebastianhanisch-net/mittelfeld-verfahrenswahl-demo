"""PDF-Export des aktuellen Ergebnisses (fpdf2). Kernschriften sind latin-1: Umlaute gehen, Sonderzeichen werden ersetzt."""

from __future__ import annotations

from fpdf import FPDF

import mfv_evaluation as ev
from mfv_format import zahl

_REPLACE = {"→": "->", "–": "-", "—": "-", "−": "-", "≤": "<=", "≥": ">=", "·": "*", "×": "x", "„": '"', "“": '"', "²": "2", "³": "3", "⁻": "-", "⁰": "0", "¹": "1", "⁴": "4",
            "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "κ": "kappa", "λ": "lambda", "τ": "tau", "Ω": "Omega", "θ": "theta", "β": "beta", "γ": "gamma", "″": "''", "′": "'",
            "≈": "ca.", "√": "Wurzel", "…": "...", "ν": "nu", "⟨": "<", "⟩": ">", "∞": "unendlich", "Σ": "Summe", "Λ": "Lambda", "±": "+-", "∈": "in", "‑": "-"}


def _s(text) -> str:
    out = str(text).replace("**", "").replace("`", "")
    for old, new in _REPLACE.items():
        out = out.replace(old, new)
    return out.encode("latin-1", "replace").decode("latin-1")


def _absatz(pdf: FPDF, titel: str, text: str) -> None:
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, _s(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 4.8, _s(text), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def build_pdf(s: ev.Settings, emp, wg: ev.WieGross, f3: ev.FuenfFragen, sis: ev.SisAussterben, rp: ev.Regelprobe) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, _s("Verfahrenswahl: Gleichung oder Einzelne?"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 4.8, _s("Das Mittelfeld ist die Gleichung für den Mittelwert (eine Kurve, kein Zufall). Die Zahlen sind hier exakt gerechnet, simuliert oder aus Schwester-Demos zitiert (Stufe B und B*); "
                              "die Zahlenregeln sind Faustregeln mit Reserve. Keine Aussage über reale Epidemien."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    _absatz(pdf, "Experiment 1: Wegweiser", ev.verdict_wegweiser(emp)[1])
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, _s("Kosten in Zähleinheiten"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    for zeile in emp.kosten:
        pdf.multi_cell(0, 4.8, _s("- " + zeile), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    _absatz(pdf, "Experiment 2: Wie groß muss N sein?", ev.verdict_wie_gross(wg)[1])
    pdf.set_font("Helvetica", "B", 8.5)
    widths = (24, 40, 40, 30)
    for w, h in zip(widths, ("N", "N*|Fehler| Mittel", "N*|Fehler| Ausbleiben", "Quelle")):
        pdf.cell(w, 6, _s(h), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 8.5)
    for z in wg.zeilen:
        for w, v in zip(widths, (z.n, zahl(z.n_mal_mittel, 2), zahl(z.n_mal_ausbleiben, 2), z.quelle)):
            pdf.cell(w, 5.2, _s(v), border=1)
        pdf.ln()
    pdf.ln(3)
    _absatz(pdf, "Experiment 3: Eine Gleichung, vier Fragen", ev.verdict_fuenf_fragen(f3, s.tau)[1])
    _absatz(pdf, "Experiment 4: SIS und das Aussterben", ev.verdict_sis(sis)[1])
    _absatz(pdf, "Experiment 5: Die Regelprobe", ev.verdict_regelprobe(rp)[1])
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, _s(f"Zufalls-Seed der Einzelnen: {s.seed}. Quelle: mittelfeld-verfahrenswahl-demo, Sebastian Hanisch."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
