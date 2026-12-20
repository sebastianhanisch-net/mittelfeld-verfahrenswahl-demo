"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import mfv_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_wie_gross(r):
    """N·|Fehler| gegen N (logarithmische N-Achse) für das Mittel im Ausbruch und das Ausbleiben, mit den Schwellen C der Regel."""
    ns = [z.n for z in r.zeilen]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ns, y=[z.n_mal_mittel for z in r.zeilen], mode="lines+markers", line=dict(color=C.COLOR_GLEICHUNG, width=2.5), name="Mittel im Ausbruch: N·|Fehler|",
                             hovertemplate="N = %{x}: N·|Fehler| = %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ns, y=[z.n_mal_ausbleiben for z in r.zeilen], mode="lines+markers", line=dict(color=C.COLOR_KETTE, width=2.5), name="Ausbleiben: N·|Fehler|",
                             hovertemplate="N = %{x}: N·|Fehler| = %{y:.2f}<extra></extra>"))
    if r.c_end is not None:
        for wert, farbe, name in ((r.c_end, C.COLOR_GLEICHUNG, "Schwelle C (Mittel)"), (r.c_q, C.COLOR_KETTE, "Schwelle C (Ausbleiben)")):
            fig.add_trace(go.Scatter(x=[ns[0], ns[-1]], y=[wert, wert], mode="lines", line=dict(color=farbe, width=1.5, dash="dash"), name=name, hovertemplate=f"{name} = {wert:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Größe N", type="log")
    fig.update_yaxes(title_text="N · |Fehler|", rangemode="tozero")
    return _base(fig)


def build_fuenf_fragen(r, bins=50):
    """Exakte Verteilung des Endanteils K/N (Säulen, in Gruppen) und die Einzelnen (Punkte) mit den Marken der Gleichung und des exakten Mittels im Ausbruch."""
    n = r.n
    breite = (n + 1) / bins
    exakt = [0.0] * bins
    for k, p in enumerate(r.verteilung):
        exakt[min(bins - 1, int(k / breite))] += p
    sim = [0] * bins
    for k in r.final:
        sim[min(bins - 1, int(k / breite))] += 1
    mitte = [(j + 0.5) * breite / n for j in range(bins)]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=mitte, y=exakt, marker_color=C.COLOR_KETTE, name="exakte Kette", hovertemplate="Endanteil %{x:.2f}: %{y:.4f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=mitte, y=[s / len(r.final) for s in sim], mode="markers", marker=dict(color=C.COLOR_SIM, size=7), name="Einzelne",
                             hovertemplate="Endanteil %{x:.2f}: %{y:.4f}<extra></extra>"))
    top = max(exakt) * 1.05
    for wert, farbe, name, dash in ((r.gleichung, C.COLOR_GLEICHUNG, "Gleichung", "solid"), (r.mittel_exakt, C.COLOR_EXAKT, "exaktes Mittel im Ausbruch", "dot")):
        fig.add_trace(go.Scatter(x=[wert, wert], y=[0, top], mode="lines", line=dict(color=farbe, width=2.5, dash=dash), name=f"{name} = {wert:.4f}", hovertemplate=f"{name} = {wert:.4f}<extra></extra>"))
    fig.update_xaxes(title_text="Endanteil K/N (Anteil aller N, die sich angesteckt haben)", range=[0, 1])
    fig.update_yaxes(title_text="Wahrscheinlichkeit je Gruppe")
    return _base(fig)


def build_sis(r):
    """Quasistationäre Verteilung des Anteils x = I/N mit den Marken x*, x* + c/N und dem exakten Mittelwert."""
    x = [(i + 1) / r.n for i in range(len(r.nu))]
    top = max(r.nu)
    fig = go.Figure(go.Bar(x=x, y=list(r.nu), marker_color=C.COLOR_KETTE, name="quasistationäre Verteilung", hovertemplate="x = %{x:.3f}: %{y:.4f}<extra></extra>"))
    for wert, farbe, name, dash in ((r.xs, C.COLOR_GLEICHUNG, "Gleichung x*", "solid"), (r.erste_ordnung, C.COLOR_GRENZE, "x* + c/N", "dash"), (r.mittel, C.COLOR_EXAKT, "exakter Mittelwert", "dot")):
        fig.add_trace(go.Scatter(x=[wert, wert], y=[0, top], mode="lines", line=dict(color=farbe, width=2.5, dash=dash), name=name, hovertemplate=f"{name} = {wert:.4f}<extra></extra>"))
    fig.update_xaxes(title_text="Anteil der Befallenen x = I/N", range=[0, 1])
    fig.update_yaxes(title_text="Wahrscheinlichkeit")
    return _base(fig)


def build_regelprobe(r):
    """Anteile Treffer, Fehlalarm, verpasst (in Prozent der Paare) für Rückschau, große Raster und neue Zellen (die Regel, nicht die Wahrheit)."""
    fig = go.Figure()
    mengen = (("Rückschau (beschreibend)", r.rueck_neu), ("große Raster an der Regelgrenze (beschreibend)", r.gross_neu), ("neue Zellen (Vorhersage)", r.neu))
    for schluessel, name, farbe in (("treffer", "Treffer", C.COLOR_GRENZE), ("fehlalarm", "Fehlalarm", C.COLOR_GLEICHUNG), ("verpasst", "verpasst", C.COLOR_SIM)):
        fig.add_trace(go.Bar(x=[m[0] for m in mengen], y=[100.0 * m[1][schluessel] / m[1]["paare"] for m in mengen], marker_color=farbe, name=name,
                             hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="Anteil der Paare (%)", range=[0, 100])
    fig.update_xaxes(title_text="Zellmenge")
    return _base(fig, 340)
