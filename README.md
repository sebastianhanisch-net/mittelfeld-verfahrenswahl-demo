# Verfahrenswahl: Gleichung oder Einzelne? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-mittelfeld-verfahrenswahl-demo.streamlit.app/)**

Das **Mittelfeld** ist hier eine **Gleichung für den Mittelwert**: eine einzige Kurve für den Anteil der Angesteckten, ohne Zufall, gerechnet so, als gäbe es unendlich viele Einzelne. Es ist nicht das Stellplatzfeld
aus der Erklärseite `hof-disposition-erklaert`. Die **Einzelnen** sind dieselben Betriebe oder Personen als Zufallsprozess, einer nach dem anderen. Diese Demo ist der Wegweiser am Ende der Reihe „Mittelfeld gegen Agenten“:
Sie sagt zu fünf Antworten (Frage, Struktur, Zahlen, Dauer der Ansteckung, Rechenbudget), **welches Verfahren genügt**, mit der Regel, der Fundstelle und der Stufe der Zahl. Vehikel sind erfundene Ausbrüche;
es ist keine Aussage über reale Seuchen.

## Warum dieses Problem

Wer eine Ausbreitung rechnen will, hat drei Verfahren zur Wahl: die Gleichung (eine Kurve, fast kostenlos), die exakte Kette (die ganze Verteilung, aber nur für gleiche Einzelne und alle mit allen) und die Einzelnen
(ein Zufallsprozess, teuer, aber ohne die Mittelwertnäherung). Die Kernfrage: **Welche Frage verlangt welches Verfahren, und ab welchem N genügt die Gleichung?** Die Schwester-Demos beantworten je eine Teilfrage; hier steht die
Antwort an einer Stelle, mit den Voraussetzungen jeder Zahl und mit einem Test der Zahlenregeln an Zellen, die beim Festlegen der Regel nicht vorkamen.

## Modell

Zeitstetig, Genesungsrate γ = 1, Übertragungswahrscheinlichkeit je Kante T = β/(β + γ); alle mit allen: R0 = β⟨k⟩, auf einem Zufallsnetz G(n,p): R0 = ⟨k⟩T. Die Gleichung für die Endgröße ist
z = 1 − (1 − i0)·exp(−R0·z) mit **Anfangsanteil i0 = I0/N**. Ein **Ausbruch** ist eine Endgröße von mindestens 10 % von N; das Mittel „im Ausbruch“ ist bedingt auf ihn, das „unbedingte“ Mittel zählt alle Läufe.
Die exakte Kette geht Ebene für Ebene durch die Zahl der Anfälligen (Wahrscheinlichkeit der nächsten Ansteckung R0·s/(R0·s + N)). SIS: Ansteckung R0·I·(N − I)/N, Genesung I; die exakte Dauer bis zum Aussterben
kommt aus einer Rückwärtsrekursion, der Zustand davor aus der quasistationären Verteilung. Die Formeln stehen im 📐-Expander der App.

## Methodik

* **Wegweiser R1 bis R12** (`mfv_wegweiser.py`): jede Antwort nennt Verfahren, Regel, Fundstelle, **Stufe** (H = exakt gerechnet, zweiter Rechenweg im Test; bei den Faustregeln R1, R2 und R7 aus exakt gerechneten Rastern
  abgeleitet, mit Reserve, nicht je Zelle nachgerechnet; A = in dieser Demo neu gemessen, B = Zahl einer Schwester-Demo mit wörtlichem Zitat in
  `mfv_bands.json`, B\* = nur Bericht, – = nicht gemessen) und Urteil (genügt, genügt nicht, keine Aussage, keine Empfehlung) sowie die Kosten der drei Verfahren in Zähleinheiten (keine Sekunden).
* **Zahlenregeln** (`mfv_regel.py`): Das Mittel im Ausbruch genügt, wenn N·τ ≥ C ist, das Ausbleiben ebenso mit eigener Schwelle; gemessen nur für R0 ≥ 1,5, I0 ≤ 5, N ≥ 100, exponentielle Dauer, alle mit allen.
  SIS: die Gleichung genügt ab einem N, das aus R0 und τ folgt; mit Korrektur der ersten Ordnung früher.
* **Regelprobe** (Experiment 5): Die Regeldatei bekam ihre SHA-256-Prüfsumme (`mfv_regel.sha256`, geprüft von `mfv_pruefsumme.py --check`), **bevor** die neuen Zellen gerechnet wurden (nach dem Bauprotokoll; ein Git-Beleg fehlt, solange die Demo kein Repo hat). Später wurde nur der Docstring der Regeldatei korrigiert und die
  Prüfsumme dafür neu gesetzt („v2, nachträglich“, siehe Verifikation); der Regelcode ist unverändert. Rückschau und große Raster sind nach
  der Regel gebaut und beschreibend; nur die neuen Zellen sind eine Vorhersage.
* **Zufall** nur aus der SplitMix64-Quelle `mfv_rng.py` (bitgleich auf Windows getestet; dieselben Tests laufen in der Linux-CI), ohne `numpy.random`; ein Lauf nutzt einen eigenen Zählerbereich. Nur der Knopf „Neuer Zufalls-Seed“ wählt den Seed mit Pythons `random`.
* **Live gerechnet** wird bis N = 1000; die Tabellen für N = 3000 und 10.000 und die 10.000 Läufe von Experiment 3 sind in `mfv_eingefroren.json` gespeichert (Erzeuger `tools/mfv_tabellen.py`, `--check` vergleicht).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stammen aus der exakten Kette, sofern nichts anderes dabeisteht. Der Test steht jeweils in `tests/test_claims.py`, wenn nicht anders genannt.

| Frage | Befund (mit Bedingung) | Test |
|---|---|---|
| Wie groß ist N·\|Fehler\| der Gleichung für das **Mittel im Ausbruch**? | Auf diesem Raster höchstens 12,06 bei R0 = 1,5, 7,58 bei 1,75, 5,15 bei 2, 0,98 bei 3, 0,33 bei 4 und 0,15 bei 5, jeweils über I0 = 1 bis 5 und N = 100 bis 3000 (zehn N); Gleichung mit i0 = I0/N. Zwischen den Raster-N liegen einzelne Werte etwas höher, zum Beispiel 7,60 bei R0 = 1,75, I0 = 3, N = 110 | `test_maxima_der_fehler` |
| … für das **Ausbleiben** des Ausbruchs? | Auf diesem Raster höchstens 13,25 bei R0 = 1,5, 5,32 bei 1,75, 2,92 bei 2, 0,81 bei 3, 0,46 bei 4 und 0,32 bei 5, gegen den Grenzwert (1/R0)^I0, gleiche Raster | `test_maxima_der_fehler` |
| Welche Schwellen C setzt die Regel? | Mittel: 14 / 6 / 1,2 / 0,2 für R0 ≥ 1,5 / 2 / 3 / 5; Ausbleiben: 15 / 3,5 / 1 / 0,4; jedes Maximum liegt unter seiner Schwelle (nächstkleinere Zeile) | `test_schwellen_ueber_den_maxima` |
| Zählt der Anfangsanteil i0 mit? | Ohne i0 ist N·\|Fehler\| bei R0 = 1,5, I0 = 5, N = 300 gleich 6,75 statt 12,06 | `test_ohne_anfangsanteil` |
| Eine Gleichung, vier Fragen (R0 = 2, I0 = 1, N = 1000) | Gleichung 0,7972 für das Mittel; exakt im Ausbruch 0,7954 (Fehler −0,0018); Ausbleiben exakt 0,5021, die Gleichung sagt 0; unbedingtes Mittel exakt 0,3971; Streuung im Ausbruch 0,0294, die Gleichung hat keine | `test_eine_gleichung_vier_fragen` |
| Sehen die Einzelnen dasselbe? | 10.000 Läufe, Zufalls-Seed 2026: Mittel im Ausbruch 0,7956 ± 0,0004, Ausbleiben 0,5010, unbedingtes Mittel 0,3981 ± 0,0040; ± ist der Standardfehler, und es ist ein einziger Zufalls-Seed: andere Seeds streuen um die exakten Werte der Zeile darüber | `test_einzelne_10000_laeufe` |
| Warum nur ab R0 = 1,5? | Bei R0 = 1,3, N = 1000, I0 = 1 liegt der Fehler bei −0,0121; bei R0 = 1,2 ist er +0,0026 (N = 100) und +0,0003 (N = 1000), bei N = 3000 aber −0,0025: er wechselt das Vorzeichen | `test_kleines_r0` |
| Hängt das von der Ausbruchsgrenze θ ab? | Bei R0 = 1,5, N = 1000, I0 = 1 ändert θ = 2 % statt 10 % das Mittel im Ausbruch um 0,027, mehr als das Doppelte von τ = 0,01 | `test_theta` |
| SIS: wie weit tragen die Einzelnen bis zum Aussterben? | Größtes N, bei dem 100 Läufe bis zum Aussterben im Budget von 1,6·10⁶ Lauf-Schritten bleiben: 63 / 31 / 16 für R0 = 1,5 / 2 / 3; bei 3·10⁷: 102 / 45 / 23; bei 4,8·10⁸: 139 / 59 / 29; bei 2,82·10⁹: 163 / 68 / 33. Ein Lauf-Schritt ist ein Schritt der gleichmäßigten Kette mit der Höchstrate Λ = N(R0 + 1)²/(4·R0); eine Simulation, die nur die Ereignisse zählt (Gillespie), braucht weniger Schritte, die Grenzen gelten also für dieses Kostenmaß | `test_rechengrenze` |
| SIS: wie lange hält der Zustand? | Bei R0 = 2, N = 60 dauert es ab I = 30 (dem gerundeten Gleichgewicht) im Mittel 7,55·10⁴ Genesungsdauern bis zum Aussterben, die Gleichung hält den Zustand für immer; der Mittelwert der quasistationären Verteilung 0,4811 liegt unter x* = 0,5 | `test_sis_zustand_und_dauer` |
| SIS: wie viel Reserve hat der Faktor 1,5 der Regel? | Das größte N mit Fehler über τ liegt höchstens beim 1,23-fachen (Gleichung) bzw. 1,20-fachen (erste Ordnung) der Grundgröße N0 (N0 = 1/((R0 − 1)·τ) bzw. die Wurzelformel), auf dem Raster R0 = 1,5 bis 5 (zehn Werte) × τ = 0,03 / 0,01 / 0,003 mit N von 20 bis 2000 (nur Zellen mit 2·N0 ≤ 2000) | `test_sis_faktor` |
| Wie viel Reserve haben die Schwellen C? | C liegt 13,2 % bis 37,1 % über dem größten gemessenen N·\|Fehler\| der jeweiligen Zeile (Mittel: 16,1 / 16,6 / 22,6 / 37,1 %; Ausbleiben: 13,2 / 19,9 / 23,2 / 24,8 %) | `test_schwellen_ueber_den_maxima` |
| Wie oft liegt die Regel richtig (**Vorhersage** auf neuen Zellen)? | Mittel: 100 Paare, 65 Treffer, 0 Fehlalarme, 35 verpasst; Ausbleiben: 98 Paare, 62 Treffer, 0 Fehlalarme, 36 verpasst; SIS-Gleichung: 44 Paare, 36 Treffer, 0 Fehlalarme, 8 verpasst; SIS erste Ordnung: 30 Paare, 25 Treffer, 0 Fehlalarme, 5 verpasst | `test_regelprobe_neue_zellen` |
| Hat die Regel Gegenfälle gebraucht? | Die erste Fassung der Konstanten sagte in mehreren Zellen „genügt“, wo die Gleichung neben τ lag (sieben davon sind als Pflichttests festgehalten; die Zählungen der großen Raster stehen unten), zum Beispiel R0 = 2, I0 = 3, N = 100, τ = 0,05 mit Fehler 0,0515; die angepasste Regel sagt dort „nicht“ | `test_gegenfaelle` |

Die Zählungen **Rückschau** (36 Paare für R1 und R2, 27 für die angepassten SIS-Regeln) und **große Raster** (zum Beispiel 351 Paare für das Mittel mit 269 Treffern, 0 Fehlalarmen, 82 verpassten gegen 345 Paare mit 1 Fehlalarm der ersten Fassung) stehen in
Experiment 5 und in `tests/test_regelprobe.py`; sie sind **beschreibend**, weil die Konstanten aus denselben Zellen kommen.

## Ehrliche Grenzen

* **Die Regelprobe ist keine unabhängige Prüfung.** Die neuen Zellen sind als Vorhersage gedacht (die Prüfsumme der Regeldatei wurde nach dem Bauprotokoll vor dem Rechnen gespeichert; einen Git-Beleg gibt es noch nicht), aber die Konstanten und die Zellen kommen aus derselben Modellfamilie
  (gleiche Einzelne, alle mit allen, exponentielle Dauer). Andere Modelle sind nicht gemessen.
* **Keine Fehlalarme in den gezählten Zellen, aber verpasste Zellen.** In keiner der gezählten Zellen sagt die Regel „genügt“, wo die Gleichung danebenliegt; die Reserve der Konstanten (13,2 % bis 37,1 % über den gemessenen Maxima auf dem Raster, siehe oben) erklärt das, ist aber keine Garantie. Der Preis ist, dass die Regel in 35 von 100 Paaren (Mittel) „nicht“ sagt, wo die Gleichung genügt hätte.
  Auf den neuen Zellen hat die Regel weniger Treffer als die Regel „immer Gleichung“ (65 gegen 99 richtige Paare beim Mittel).
* **Nur Absolutfehler.** τ ist der Fehler als Anteil von N bzw. als Wahrscheinlichkeit; ein relatives Maß gibt eine andere Schwelle (die Schwester-Demo `korrektur-endliches-n-demo` misst relativ zu x*).
* **Netze, Gitter, feste Dauer, Räuber und Beute, Tau-Leaping:** Zahlen sind Zahlen der Schwester-Demos (Stufe B, wörtlich zitiert) oder nur Berichte (B\*); zwei Abweichungen zugleich geben keine Empfehlung.
* **Kosten nur in Zähleinheiten.** Sekunden hängen vom Rechner ab und stehen nicht in der Demo.
* Die Neuzellen-Raster legte ich vor dem Rechnen fest; bei SIS stehen R0 = 1,6 und 3,5 schon im großen Raster (beim Festlegen übersehen, danach nicht geändert), neu sind dort τ, Faktoren und Zellen.

## Abgrenzung zu den Schwester-Demos

Zahlen aus dem Wegweiser, die nicht hier gemessen sind (Stufe B, wörtliche Zitate in `mfv_bands.json`, vom Test `tests/test_baender.py` gegen die README der Schwester geprüft, wenn deren Ordner da ist):

| Demo | Zahl der Schwester-Demo (mit Bedingung dort) |
|---|---|
| `mittelfeld-sir-demo` | Fehler der Gleichung für das Mittel bei R0 = 2, I0 = 1: N = 100: −5,96 %, N = 1.000: −0,22 %; Streuung der Gipfelzeit bei N = 1.000: 1,79 ± 0,20 Genesungsdauern (I0 = 1, 40 Ausbruchsläufe, Zufalls-Seed 2026; Messung der Schwester-Demo) |
| `ausbruch-bleibt-aus-demo` | Ausbleiben bei N = 10.000, I0 = 1: exakt 66,73 % / 50,02 % / 33,34 % für R0 = 1,5 / 2 / 3; feste Dauer, im Grenzfall N → ∞: 20,32 % (R0 = 2) |
| `raum-und-netz-ausbreitung-demo` | 4er-Torus, L = 256, T = 0,30: unbedingte mittlere Endgröße 0,0001 gegen 0,3137 der Gleichung mit R0 = ⟨k⟩·T = 1,2 (die Standardgleichung mit β·⟨k⟩ gäbe 0,70) |
| `paarnaeherung-demo` | Zufällig reguläre Netze: in den vier Zellen mit Formelwert unter 0,45 liegt die Simulation bei N = 1.000 zwischen 9,4 % und 20,5 % unter der Paarnäherung |
| `quasizyklen-aussterben-demo` | Räuber und Beute: gedämpfte Eigenwerte −0,125 ± 0,5995·i; SIS bei R0 = 2, 100 Läufe bis zum Aussterben: größtes N 31 bei 1,6·10⁶ Lauf-Schritten, 45 bei 3·10⁷, 59 bei 4,8·10⁸ |
| `korrektur-endliches-n-demo` | SIS dauerhaft ab N = 139 / 48 / 19 / 9 / 2 für R0 = 1,5 / 2 / 3 / 5 / 10 (relative Toleranz 5 % von x*, ganze N bis 300) |

Nachbarn mit anderer Frage: `power-of-d-demo`, `galton-watson-demo` (Ausbleiben als Verzweigung), `perkolation-gitter-demo`, `kaskaden-demo`, `konfigurationsmodell-demo` (Netze mit ungleichen Graden).

## Literatur

Kermack und McKendrick (1927) zur Endgrößengleichung und Rahmandad und Sterman (2008) zum Vergleich von Gleichungen und Einzelnen; beide nicht am Original geprüft, **vor Veröffentlichung am Original prüfen**.

## Verifikation

* **Kern:** exakte Kette gegen Handrechnung kleiner Fälle und gegen einen zweiten Rechenweg (Brüche-Rekursion bzw. scipy-Filter, nur in `requirements-dev.txt`); SIS-Dauer gegen das lineare Gleichungssystem, quasistationäre
  Verteilung gegen die nicht symmetrisierte Eigenwertrechnung; die Einzelnen gegen einen Skalar-Lauf mit derselben Zufallsquelle, bitgleich.
* **Wegweiser und Verdikte:** jede Regel R1 bis R12 mit Handwerten; Verdikte als reine Funktionen an von Hand gesetzten Werten; jedes Preset mit der erwarteten Verdiktzeile.
* **Regelprobe:** Prüfsumme der Regeldatei (am 2026-12-20 nach einer Aussagenprüfung neu gesetzt, weil nur der Docstring von `mfv_regel.py` korrigiert wurde; der Syntaxbaum ohne Docstrings ist vorher und nachher
  gleich, der Test `test_regelcode_ist_seit_der_vorhersage_unveraendert_nur_der_docstring_wurde_korrigiert` hält ihn fest), die Gegenfälle der ersten Fassung als Pflichttests, Zählungen frisch gegen die eingefrorenen Werte.
* **Oberfläche:** AppTest-Rauchtest (Voreinstellung, jedes Preset, jeder Regler am Minimum und Maximum, Permalink, PDF erst auf Klick) und Footer-Test.
* **Layout:** Schnellstart oben in der Seitenleiste, fester Kopf, aktives Preset hervorgehoben (`tests/test_layout.py`).
* **Aussagen dieser README:** `tests/test_claims.py` rechnet die Zahlen der Befunde nach oder vergleicht sie mit der eingefrorenen Tabelle (Test oder „Messung dieser README“) und prüft, dass keine ungeprüfte Zahl im Text steht.

300 Tests, `pytest tests -q`; die großen Tabellen und die 10.000 Läufe der Einzelnen sind eingefroren und werden nur stichprobenweise neu gerechnet.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Wegweiser, Experimente 2 bis 5, Grenzen, 📐-Expander |
| `mfv_gleichung.py` | Gleichungen: Endgröße, Ausbleiben, SIS, Netze, Räuber und Beute |
| `mfv_sir.py` | exakte Kette der Endgröße |
| `mfv_sis.py` | SIS: Dauer, quasistationäre Verteilung, Rechengrenze |
| `mfv_ereignis.py` | die Einzelnen (SplitMix64, zählerbasiert) |
| `mfv_rng.py` | Zufallsquelle SplitMix64 (Kopie der Vorlage) |
| `mfv_regel.py` | Zahlenregeln und Schwellen (Prüfsumme in `mfv_regel.sha256`) |
| `mfv_pruefsumme.py` | schreibt und prüft die Prüfsumme der Regeldatei (`mfv_regel.sha256`) |
| `mfv_wegweiser.py` | Wegweiser R1 bis R12 mit Stufen und Kosten |
| `mfv_bands.json` | Zahlen der Schwester-Demos mit Bedingung und wörtlichem Zitat |
| `mfv_eingefroren.json` | eingefrorene Tabellen (Experimente 2, 3, 5) |
| `mfv_constants.py` | Regler-Grenzen, Fragen, Farben, Presets |
| `mfv_evaluation.py` | Analysen und Verdikte |
| `mfv_format.py` | deutsche Zahlenformate |
| `mfv_layout.py` | fester Kopf (Stylesheet) |
| `mfv_presets.py` | Permalink, Presets, Zufalls-Seed-Button |
| `mfv_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `mfv_pdf_export.py` | PDF-Bericht (fpdf2, erst auf Klick) |
| `tools/mfv_tabellen.py` | Erzeuger der eingefrorenen Tabellen (`--check`; braucht scipy) |
| `requirements-dev.txt` | Laufzeit plus pytest und scipy (nur Tests und Erzeuger) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Kern, Wegweiser, Regelprobe, Tabellen, Bänder, Zufall, Claims, Presets, Verdikte, Randfälle, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Tau-Leaping und Langevin** (Regel R11): nur der Verweis auf die Schwester-Demo, keine eigene Rechnung.
* **Netze mit ungleichen Graden, Gitter und feste Dauer mit Zahlenregel:** nicht gemessen; der Wegweiser sagt „keine Aussage“ oder „keine Empfehlung“.
* **Zeiten in Sekunden:** nur Zähleinheiten.
* **Eine unabhängige Prüfung der Regeln** an anderen Modellen: nicht gebaut.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
