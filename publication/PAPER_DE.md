# Heterogene Multi-LLM-Residuenzerlegung und wiederverwendbare Code-Werkzeuge zur extrapolativen Gesetzes-Entdeckung: Ein explorativer Benchmark- und Methodenbericht

**Autor:** Martin Schweizer  
Independent AI Research (`luminea-research.org`), München, Deutschland  

**Datum:** 3. Dezember 2026 · *Explorativer Preprint*

---

## Zusammenfassung (Abstract)

Um zu prüfen, ob mehrstufige Sprachmodell-Pipelines (LLMs) tatsächliche mathematische Zusammenhänge rekonstruieren, statt bekannte Lehrbuchformeln abzurufen oder lokale Stichproben durch Kurvenanpassung zu überfitten, bedarf es kontaminationsfreier Prüfverfahren. Wir stellen *Prüfstein* vor, einen Benchmark zur aktiven symbolischen Gesetzes-Entdeckung, in dem Solver synthetische Mehrvariablen- und Zustandssysteme in einem kleinen Nahbereich (`[0, 25]` für Gleitkommazahlen, `[1, 30]` für Ganzzahlen, Länge `1..10` für Sequenzen) aktiv abfragen und eine ausführbare Python-Funktion einreichen, die einmalig auf 1.000 ungesehenen Fernpunkten (`[30, 320]`, `[150, 3200]` bzw. Länge `13..20`) ausgewertet wird. Über acht eingefrorene kommerzielle API-Endpunkte vierer Anbieter (Google Gemini, Anthropic Claude, OpenAI GPT und xAI Grok) haben wir in drei aufeinanderfolgenden Testserien ($N = 52$ Blind-Gesetze, je $k = 1$ Lauf pro Zelle) drei Ansätze unter identischer nomineller Pro-Aufgaben-Kostenobergrenze explorativ verglichen: (A) einen Einzelmodell-Pool mit Neustarts, (B) eine einlinige iterative Mutationsschleife (*FunSearch*-artig) sowie (C) eine Mehrkomponenten-Pipeline aus zweistufiger Anbieter-übergreifender Residuen-Zerlegung, kurzem Kritiker-Prompt und wiederverwendbaren Python-Diagnoseskripten.

Auf dem primären Endpunkt — der exakten Gesetzes-Rekonstruktion im Fernbereich — löste Gruppe C 17/52 Gesetze (32,7 %, 95-%-Wilson-KI `[21,5 %, 46,2 %]`) gegenüber 13/52 (25,0 %, `[15,2 %, 38,2 %]`) in Gruppe A (5:1 diskordante Paare, zweiseitiger exakter McNemar-Test $p = 0,2188$) und 13/52 (25,0 % protokolliert; 14/52 = 26,9 % `[16,8 %, 40,3 %]` nach Bereinigung eines `range`-Sandbox-Limits in Welle 1) in Gruppe B. Dieser Unterschied ist statistisch nicht signifikant. Eine Detailprüfung der tatsächlichen Ausgaben und Sekundärmetriken legt drei methodische Befunde offen: (1) Aufgrund ihrer 18-Schritt-Grenze beendete Gruppe B Läufe vor Erreichen des nominellen Kostendeckels, verbrauchte direkt nur das 0,60-Fache von Gruppe A bei gleicher Lösungsrate und war damit pro eingesetzter Rechnungseinheit die kosteneffizienteste Gruppe; (2) die geringere mittlere Sondenzahl von Gruppe C (62,9 vs. 109,4 Abfragen/Gesetz) ist überwiegend ein Budget-Abbruchartefakt auf ungelösten Aufgaben (72,2 vs. 128,2 Abfragen), da mehrstufige Modellaufrufe rund 70 % des Aufgabenbudgets vorab binden, während auf gelösten Gesetzen Gruppe B die wenigsten Messungen benötigte (23,7 vs. 43,6 bei C und 53,1 bei A); und (3) inklusive der vorherigen Werkzeug-Erzeugung stieg der Gesamtaufwand von Gruppe C von 0,97× (direkt) auf das 1,25-Fache von Gruppe A. Da Gruppe C mehrere Bausteine ohne Einzel-Ablationen bündelte und zwischen den Serien verändert wurde, bleibt eine kausale Zuordnung offen. Wir dokumentieren alle Klassenergebnisse, sämtliche 20 Sub-Templates, die Prompt-Strukturen sowie Anforderungen an eine Präregistrierung für Bestätigungsstudien.

---

## 1. Einleitung

Die Kopplung code-generierender Sprachmodelle mit automatischen Auswertern ermöglicht die iterative Suche nach Algorithmen und mathematischen Funktionen. Die meisten bestehenden Verfahren mutieren jeweils ein einzelnes Kandidatenprogramm weiter. Daraus ergibt sich die Frage, ob eine Zerlegung über verschiedene Modellfamilien hinweg — bei der ein erstes Modell einen Randschnitt anpasst, ein zweites Modell eines anderen Anbieters die verbleibenden numerischen Residuen modelliert und wiederverwendbare Python-Diagnoseskripte Strukturmerkmale vorab zusammenfassen — die Entdeckung exakter Formeln bei festem Aufgabenbudget verbessert.

Dieser Bericht dokumentiert eine explorative Studie, die ursprünglich von biologischen Analogien in einer Multi-Agenten-Umgebung (interner Arbeitsname *Luminea*) ausging, hier jedoch vollständig auf ihre tatsächlichen algorithmischen Mechanismen zurückgeführt wird. Sämtliche Sprachmodelle waren unveränderte kommerzielle Black-Box-APIs, alle Umgebungen rein deterministische Python-Simulationen ohne reale Sensoren, und das untersuchte zweistufige Verfahren entspricht algorithmisch einem sequentiellen Residuen-Fitting (analog zum Boosting) in Verbindung mit einer kleinen Bibliothek vorab generierter Python-Hilfsskripte.

Die Arbeit liefert zwei Beiträge:
1. **Den *Prüfstein*-Extrapolations-Benchmark:** Ein kontaminationsfreies Testfeld aus 20 parametrisierten kontinuierlichen, zahlentheoretischen, zustandsbehafteten und zweistufigen Gesetzes-Templates, das aktive Nahbereichs-Messungen (`probe_system`) strikt von einer einmaligen Prüfung auf 1.000 weit entfernten Testpunkten trennt.
2. **Einen explorativen 52-Gesetze-Vergleich samt Methoden-Audit:** Offene Darstellung eines statistisch nicht signifikanten Primärergebnisses (32,7 % vs. 25,0 %, $p = 0,219$) sowie der Nachweis, wie Schrittgrenzen gegenüber Kostendeckeln Effizienzvergleiche verzerren, wie feste Aufgabenbudgets zu scheinbar hochsignifikanten Sondeneinsparungen führen ($p < 10^{-6}$ infolge früheren Budgetabbruchs bei Fehlversuchen) und wie Bodeneffekte bei zu schweren Aufgabenklassen die statistische Teststärke halbieren.

---

## 2. Verwandte Arbeiten

**Evolutionäre Programmsuche und LLM-Crossover.** *ELM* (Lehman et al., 2022) und *FunSearch* (Romera-Paredes et al., 2024) etablierten die LLM-gestützte Programmmutation, erweitert auf Heuristik-Koevolution in *EoH* (Liu et al., 2024), Belohnungsdesign in *Eureka* (Ma et al., 2024), algorithmische Entdeckung in *AlphaEvolve* (Novikov et al., 2025) sowie selbstmodifizierende Agenten in der *Darwin Gödel Machine* (Zhang et al., 2025). Rekombination über Sprachmodelle wurde u. a. in *Language Model Crossover (LMX)* (Meyerson et al., 2023) und *EvoPrompt* (Guo et al., 2024) untersucht. Im Unterschied zu *LMX*, das unabhängige Elternkandidaten direkt kreuzt, übergibt unsere Gruppe-C-Pipeline explizite Residuen $\delta y = y - f_1(x)$ von Modell 1 an Modell 2 und steht damit sequentiellem Residuen-Fitting sowie heterogenen Multi-Agenten-Debatten und *Mixture-of-Agents*-Ansätzen nahe (Du et al., 2023; Wang et al., 2024).

**Wiederverwendbare Code-Bibliotheken und Symbolische Regression.** Das Ansammeln ausführbarer Python-Werkzeuge knüpft direkt an die Skill-Bibliothek in *Voyager* (Wang et al., 2023) sowie *LLMs as Tool Makers (LATM)* (Cai et al., 2023) an. In der klassischen symbolischen Regression (*PySR*, Cranmer, 2023; *SRBench*, La Cava et al., 2021; *AI Feynman*, Udrescu & Tegmark, 2020), der LLM-Gleichungssuche (*LLM-SR*, Shojaee et al., 2025a) und der synthetischen Geometrie (*AlphaGeometry*, Trinh et al., 2024) ist das Vermeiden von Vorwissens-Kontamination zentral, wofür jüngst *LLM-SRBench* (Shojaee et al., 2025b) transformierte synthetische Gleichungen einführte. *Prüfstein* ergänzt passive Datensatz-Benchmarks durch **aktive Nahbereichs-Messpunktwahl** (`probe_system`) sowie diskrete zahlentheoretische und zustandsbehaftete Automatenklassen mit 1.000-Punkte-Fernextrapolation.

---

## 3. Benchmark-Aufbau: Packing-Vorversuch und *Prüfstein*-Gesetzesklassen

### 3.1 Vorversuch: Online-3D-Container-Packing (Null-Ergebnis)
Zunächst wurden Heuristiken auf Online-3D-Vektor-Packing über $N = 30$ synthetische Auftragsströme à 120 Jobs geprüft (`engine/pruefstein_v1.py`). Jeder Auftrag besaß drei Ressourcenbedarfe $(r_0, r_1, r_2)$ sowie eine zyklische Lastphase $\phi \in [0, 1)$, die bei gleichphasiger Belegung im selben Server-Container eine nichtlineare Interferenz-Zusatzlast ($\propto \cos^2(\pi \Delta\phi)$) auslöste. Die beste 36-zeilige Heuristik aus Gruppe C benötigte im Mittel 41,13 Container gegenüber 41,30 für *First-Fit*, 41,33 für *Best-Fit L2*, je 41,37 für *Best-Fit L1*, Gruppe A und Gruppe B sowie 42,10 für die *Dot-Product*-Mehrkomponentenheuristik nach Panigrahy et al. (2011) (theoretische Nachhinein-Schranke: 40,93). Bei nur 0,4 % Abstand zu *First-Fit* und $p = 0,414$ (gepaarter Wilcoxon-Test) stellt dies ein klares **Null-Ergebnis** aufgrund einer engen geometrischen Decke (< 1 % Spielraum) dar.

### 3.2 Der *Prüfstein*-Symbol-Benchmark: Definition der Gesetzesklassen I–IV
Jede Aufgabe zur Gesetzes-Entdeckung wird deterministisch über disjunkte ganzzahlige Seed-Intervalle des Standard-Zufallsgenerators (`random.Random(seed)`) erzeugt: Übungsaufgaben (`700.001–700.006`), Hilfsaufgaben (`300.000–499.999`) sowie drei Blind-Testserien (`950.001–950.016` für Serie 1, `960.001–960.020` für Serie 2, `970.001–970.016` für Serie 3). Alle Eingaben tragen neutrale Schlüssel (`u, v, w` oder `seq`). Jede der vier Klassen umfasst fünf zufällig parametrisierte Sub-Templates (alle 20 exakten Gleichungen und Parametermengen sind in Anhang B vollständig tabelliert):

1. **Klasse I — Kontinuierliche nichtlineare & rationale Funktionen (`uvw_float`):** Kombinationen aus Wurzeln, rationalen Nennern, Logarithmen und Kosinus-Phasentermen; Nahbereich $u, v, w \in [0, 25]$, Fernbereich $u \in [45, 320],\; v \in [35, 300],\; w \in [30, 280]$ (z. B. Template `I.1`: $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$).
2. **Klasse II — Diskrete zahlentheoretische Funktionen (`uvw_int`):** Exakte ganzzahlige Verknüpfungen aus $\gcd(u,v)$, $\operatorname{lcm}(u,v)$, Teileranzahl $\tau(n)$, Primfaktor-Vielfachheit $\Omega(n)$, Anzahl verschiedener Primteiler $\omega(n)$, Primfaktorsumme $\operatorname{sopfr}(n)$, Eulerscher $\varphi$-Funktion und Modulo-Resten; Nahbereich $\{1, \dots, 30\}^3$, Fernbereich $\{150, \dots, 3200\}^3$ (z. B. Template `II.0`: $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$).
3. **Klasse III — Zustandsbehaftete Sequenz-Automaten (`seq_int` / `seq_float`):** Rekursionen mit Schwellenwert-Verzweigung, Vorzeichenwechsel, gedämpfter Dynamik zweiter Ordnung oder Modulo-Übertrag über Listen `seq`; Nahbereichslänge $1 \dots 10$, Fernbereichslänge $13 \dots 20$ bei erweitertem Wertebereich (z. B. Template `III.0`: $s_0 = 0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ falls $x_t > \theta$, sonst $s_{t-1} + c x_t$).
4. **Klasse IV — Zweistufige kompositionelle Funktionen (`uvw_float` / `uvw_int` / `seq_u_int`):** Verschachtelte Funktionen $y = G(I_1, I_2)$ über zwei gekoppelte Zwischen-Invarianten (z. B. Template `IV.0`: $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$).

**Prüfkriterium und empirische Prüfung gegen Polynom-Anpassung.** Jeder Lauf startet mit 14 Nahbereichspunkten, darf per `probe_system` bis zu 16 Nahbereichspunkte pro Aufruf abfragen und Kandidaten (`def run(inputs, state):`) gegen 40 feste Nahbereichspunkte testen (ausgeführt in einem AST-gefilterten Wrapper ohne `import`/I/O mit Schleifenlimit 20.000; dies verhindert Endlosschleifen im Benchmark, bietet aber keinen formalen Schutz gegen gezielte Sandbox-Ausbrüche). Nach Laufende wird der beste Nahbereichs-Kandidat **einmalig** auf 1.000 ungesehenen Fernpunkten geprüft: Ganzzahl-Gesetze verlangen 1.000/1.000 exakte Ganzzahl-Treffer; Gleitkomma-Gesetze verlangen einen maximalen normierten Relativfehler $\max_i |\hat{y}_i - y_i| / \max(1, |y_i|) < 10^{-4}$ über alle 1.000 Punkte. Als nicht-LLM-Kontrollrechnung löste eine Kleinste-Quadrate-Anpassung multivariater kubischer Polynome (20 Monom-Terme auf allen 54 Nahbereichspunkten) **0 von 21 kontinuierlichen `uvw_float`-Gesetzen (0,0 %)** und divergierte im Fernbereich mit einem minimalen Maximalfehler von $20,9\times$ (Median $610,4\times$).

---

## 4. Verglichene Solver-Pipelines und Versuchsprotokoll

![Abbildung 1: Versuchsaufbau und Extrapolations-Klippe](figures/fig1_setup_and_cliff_de.svg)

Alle drei Gruppen nutzten dieselben acht eingefrorenen API-Endpunkte (aufgeteilt in „deep“ und „fast“): Google (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`), Anthropic (`claude-sonnet-4-6` / `claude-haiku-4-5-20251001`), OpenAI (`gpt-5.2` / `gpt-5-mini`) und xAI (`grok-4.20-0309-reasoning` / `grok-4.20-0309-non-reasoning`). Pro Gesetz und Gruppe wurde genau ein Lauf durchgeführt ($k = 1$, Temperaturen $0,25\text{–}0,48$).

- **Gruppe A (`Solo Multi-Restart Pool`):** Führt wiederholt unabhängige 3-Schritt-Sitzungen aus (2 `fast`-Messrunden + 1 `deep`-Formelabgabe) und rotiert über alle vier Anbieter, bis 40/40 Nahbereichstreffer erreicht sind oder der nominelle Aufgaben-Kostendeckel erschöpft ist.
- **Gruppe B (`Einlinige iterative Mutation`):** Eine budgetangepasste Einzellinien-Variante im Stil von *FunSearch* (kein volles Insel-Modell mit Tausenden Auswertungen). Ein fest zugewiesener Anbieter pro Gesetz (`law_index mod 4`) wechselt bis zu 18 Schritte zwischen Messung und Abgabe auf Basis des besten Vorgängercodes und konkreter Gegenbeispiele. Da ab Schritt 9 nur noch günstige `fast`-Aufrufe erfolgten, erreichte Gruppe B regelmäßig die 18-Schritt-Grenze vor dem nominellen Kostendeckel und verbrauchte direkt nur das **0,60-Fache von Gruppe A**.
- **Gruppe C (`Heterogene Multi-LLM-Residuen-Pipeline + Werkzeugbibliothek`):** Verbindet vier Bausteine: (1) vorab erzeugte Python-Diagnoseskripte (3 in Serie 1; 4 Domänenskripte in Serie 2; zusätzlich bis zu 3 polynomielle Gauß-Jordan-Skripte in Serie 3); (2) **Stufe-1-Schnittanpassung** durch Anbieter $p_1$ ($f_1$); (3) **Stufe-2-Residuenanpassung** durch Anbieter $p_2 \neq p_1$ auf der exakten Residuen-Tabelle $\delta y_i = y_i - f_1(x_i)$ ($f_2$); sowie (4) **Stufe-3-Kritik & Synthese** (in Serie 3 ergänzt um optionale `# WORKBENCH`-Skriptausführung).

**Vollständige Gesamtkosten-Normierung und Änderungen zwischen den Serien.** Normiert auf die direkten Suchkosten von Gruppe A (`1,00×`) verbrauchte Gruppe C direkt **0,97×**, **inklusive der vorherigen Erzeugung der Diagnoseskripte (Initial-Erzeugung sowie 12 Sandbox-Ticks auf disjunkten Hilfsaufgaben `300.000–499.999` vor Serie 3) jedoch insgesamt das 1,25-Fache von Gruppe A** — eine Vorleistung, die den Gruppen A und B nicht zur Verfügung stand. Zudem liefen die drei Serien chronologisch in der Reihenfolge **Serie 1 (`1,00×` Deckel, $N=16$) $\to$ Serie 2 (`1,67×` Deckel, $N=20$) $\to$ Serie 3 (`1,33×` Deckel, $N=16$)**, wobei die Pipeline zwischen den Serien verändert wurde (Ausbau von Gruppe A von 2 auf 3 Schritte vor Serie 2, schrittweiser Ausbau von Gruppe C sowie Anhebung von `_safe_range` von 1.024 auf 10.000 nach Welle 1 von Serie 3). Eine externe Präregistrierung lag nicht vor.

---

## 5. Ergebnisse und Artefakt-Prüfungen

### 5.1 Entdeckungsraten nach Testserien und Klassen ($N = 52$)

Tabelle 1 zeigt alle drei Serien in chronologischer Reihenfolge inklusive 95-%-Wilson-Konfidenzintervallen; Tabelle 2 schlüsselt sämtliche Ergebnisse nach den Klassen I–IV auf.

| Serie (chronologisch) | Gesetze ($N$) | Nomineller Deckel | Gruppe A (Solo-Pool)<br>Gelöst [95-%-Wilson-KI] | Gruppe B (Mutation)<br>Gelöst [95-%-Wilson-KI] | Gruppe C (Pipeline)<br>Gelöst [95-%-Wilson-KI] | Aufwand ggü. Gruppe A<br>A : B : C [Inkl. Gesamt] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Serie 1 (3 Skripte, 1-Zug) | 16 | 1,00× | 3/16 (18,8 %)<br>`[6,6 %, 43,0 %]` | 3/16 (18,8 %)<br>`[6,6 %, 43,0 %]` | 4/16 (25,0 %)<br>`[10,2 %, 49,5 %]` | 1,00 : 0,61 : 1,04 `[1,09]` |
| Serie 2 (4 Skripte, 2-Zug) | 20 | 1,67× | 5/20 (25,0 %)<br>`[11,2 %, 46,9 %]` | 6/20 (30,0 %)<br>`[14,5 %, 51,9 %]` | 8/20 (40,0 %)<br>`[21,9 %, 61,3 %]` | 1,00 : 0,54 : 0,95 `[0,98]` |
| Serie 3 (+Solver, `# WORKBENCH`) | 16 | 1,33× | 5/16 (31,2 %)<br>`[14,2 %, 55,6 %]` | 4/16 (25,0 % / 31,2 %*)<br>`[10,2 %, 49,5 %]` | 5/16 (31,2 %)<br>`[14,2 %, 55,6 %]` | 1,00 : 0,68 : 0,94 `[1,81]` |
| **Gepoolt Gesamt** | **52** | — | **13/52 (25,0 %)**<br>`[15,2 %, 38,2 %]` | **13/52 (25,0 % / 26,9 %*)**<br>`[15,2 %, 38,2 %]` / `[16,8 %, 40,3 %]*` | **17/52 (32,7 %)**<br>`[21,5 %, 46,2 %]` | **1,00 : 0,60 : 0,97 `[1,25]`** |

*Fußnote zu `S22-II-01`: In Welle 1 von Serie 3 fand Gruppe B (`google`) die exakte Formel $2\tau(u)w + (v \bmod 5) + 3\gcd(u,v)^2$ (40/40 Nahbereichstreffer), nutzte jedoch `range(1, u + 1)`, was für Fernpunkte $u > 1024$ am damaligen Limit `_safe_range(1024)` scheiterte (266/1.000 Treffer). Nach Anhebung auf 10.000 ab Welle 2 zeigte eine Prüfung aller 156 Einreichungen, dass ausschließlich dieser eine Lauf betroffen war.*

| Gesetzesklasse (Gepoolt $N = 52$, je $n = 13$) | Serie 1 ($n=4$)<br>A / B / C | Serie 2 ($n=5$)<br>A / B / C | Serie 3 ($n=4$)<br>A / B / C | Gepoolt ($n=13$)<br>Gruppe A | Gepoolt ($n=13$)<br>Gruppe B | Gepoolt ($n=13$)<br>Gruppe C |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Klasse I · Kontinuierlich-nichtlinear | 2 / 1 / 3 | 2 / 3 / 4 | 3 / 2 / 3 | 7/13 (53,8 %) | 6/13 (46,2 %) | 10/13 (76,9 %) |
| Klasse II · Diskrete Zahlentheorie | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0* / 0 | 0/13 (0,0 %) | 0/13 (1/13*) | 0/13 (0,0 %) |
| Klasse III · Zustands-Automaten | 1 / 2 / 1 | 3 / 3 / 3 | 2 / 2 / 2 | 6/13 (46,2 %) | 7/13 (53,8 %) | 6/13 (46,2 %) |
| Klasse IV · Zweistufig-kompositionell | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 0 | 0/13 (0,0 %) | 0/13 (0,0 %) | 1/13 (7,7 %) |

**Statistische Bewertung des primären Endpunkts.** Gepoolt löste Gruppe C vier Gesetze mehr als Gruppe A (5 exklusiv durch C, 1 exklusiv durch A, 12 durch beide). Der exakte zweiseitige McNemar-Test ergibt $p = 0,2188$ (gegenüber Gruppe B: $p = 0,2891$ protokolliert bzw. $p = 0,5078$ bereinigt bei 6:3 Diskordanzen). **Ein statistisch signifikanter Vorteil bei der Entdeckungsrate liegt damit nicht vor.** Der numerische Vorsprung von Gruppe C entstammt fast ausschließlich Klasse I (10/13 vs. 7/13) sowie einer einzelnen Lösung in Klasse IV (`S21-IV-01`, $y = \frac{4(u^2 + 4v^2)}{1 + (v - 2w)^2} + 2(v - 2w)$), während Klasse III gleichauf lag (6, 7, 6) und die Klassen II und IV ausgeprägte Bodeneffekte zeigten.

### 5.2 Prüfung der Sekundärmetriken: Sonden-Artefakt und Codelänge

![Abbildung 2: Ergebnisse nach Klassen und Zerlegung des Sonden-Artefakts](figures/fig2_results_and_artifact_de.svg)

**Warum die geringere mittlere Sondenzahl ein Budget-Abbruchartefakt ist.** Über alle 52 Gesetze fragte Gruppe C im Mittel 62,9 Messpunkte ab, verglichen mit 80,4 (Gruppe B) und 109,4 (Gruppe A; Wilcoxon $p < 10^{-6}$). Die Trennung nach gelösten und ungelösten Aufgaben (Tabelle 3) zeigt jedoch, dass dies kein Beleg höherer Messeffizienz ist:

| Gruppe | Ø Sonden<br>(Alle $N=52$) | Ø Sonden<br>(Nur Gelöste) | Ø Sonden<br>(Nur Ungelöste) | Ø Sonden auf gemeinsam<br>Gelösten A∩C ($n=12$) | Ø LOC<br>(Alle Gelösten) | Ø LOC auf allen 3<br>gemeinsam Gelösten ($n=9$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Gruppe A (Solo-Pool) | 109,4 | 53,1 ($n=13$) | 128,2 ($n=39$) | 52,2 | 10,31 (`134/13`) | 10,67 LOC |
| Gruppe B (Mutation) | 80,4 | 23,7 ($n=13$) | 99,3 ($n=39$) | — | 9,15 (`119/13`) | 9,89 LOC |
| Gruppe C (Pipeline) | 62,9 | 43,6 ($n=17$) | 72,2 ($n=35$) | 40,0 | 7,29 (`124/17`) | 8,44 LOC |

Auf tatsächlich gelösten Gesetzen benötigte Gruppe B die wenigsten Sonden (23,7), und auf den $n = 12$ sowohl von A als auch C gelösten Gesetzen schrumpft der Abstand auf 52,2 vs. 40,0. Die große Gesamtdifferenz entsteht auf den **ungelösten** Gesetzen: Scheitert Gruppe A, startet ihre Schleife weitere günstige `fast`-Messrunden bis zum Kostendeckel (128,2 Sonden), während Gruppe C rund 70 % des Budgets für mehrstufige `deep`-Synthese- und Kritik-Aufrufe verbraucht und das Limit bereits nach 72,2 Sonden erreicht.

**Verzerrungsfreier Vergleich der Codelänge (`LOC`).** Um Selektionsverzerrungen durch unterschiedliche Aufgabenmengen auszuschließen, dürfen streng genommen nur gemeinsam gelöste Gesetze verglichen werden: Auf $A \cap C$ ($n = 12$) ergeben sich 10,58 vs. 7,92 LOC (gepaarter Wilcoxon $p = 0,218$, nicht signifikant), auf $A \cap B \cap C$ ($n = 9$) 10,67 (A), 9,89 (B) und 8,44 (C) LOC.

### 5.3 Einordnung der Kostenstufen-Beobachtung
In Serie 3 (`1,33×` Deckel) führte das Einfügen interaktiver `# WORKBENCH`-Aufrufe bei vier Aufgaben dazu, dass das Aufgabenbudget unmittelbar vor der finalen Formelabgabe erschöpft war. Dies legt als **explorative Hypothese** nahe, dass mehrstufige Pipelines einen Mindest-Budgetspielraum benötigen, um ihre Vorlaufkosten zu amortisieren — **unsere Daten belegen jedoch kein Schwellengesetz**: Zwischen den Serien wechselten sowohl die Gesetzessätze (Gruppe A schnitt bei `1,33×` mit 31,2 % besser ab als bei `1,67×` mit 25,0 %) als auch die Pipeline-Versionen, und die 95-%-Wilson-Konfidenzintervalle in Tabelle 1 überlappen breit.

---

## 6. Diskussion: Methodische Grenzen und Anforderungen an Bestätigungsstudien

Aus dieser explorativen Untersuchung ergeben sich sechs konkrete Anforderungen für belastbare Folgestudien und künftige Benchmark-Versionen:
1. **Faktorielle Ablationen statt Paket-Vergleich:** Um Ursachen zu trennen, müssen Einzelanbieter, rotierender Solo-Pool, zweistufiges Residuen-Boosting (gleicher vs. fremder Anbieter), **echtes unabhängiges Crossover** (parallele Kandidatensuche *ohne* Residuen-Übergabe, gefolgt von Synthese) sowie Diagnoseskripte und Kritiker-Prompt einzeln geprüft werden.
2. **Echte Ausgaben-Parität statt nomineller Deckel:** Zwei Budget-Asymmetrien prägten diese Studie: Gruppe C verbrauchte inklusive Werkzeug-Vorlauf das `1,25-Fache` von Gruppe A, während Gruppe B durch ihre 18-Schritt-Grenze faktisch bei `0,60×` von Gruppe A abgeschnitten wurde — und damit pro direkt eingesetzter Rechnungseinheit sogar die höchste Treffer-Effizienz erzielte (`25,0 %` bzw. `26,9 %*` bei `0,60×` Aufwand). Künftige Vergleiche müssen vorzeitige Schrittgrenzen in Mutations-Baselines aufheben und Werkzeug-Vorlaufkosten gleichmäßig auf alle Gruppen umlegen.
3. **Schwierigkeits-Kalibrierung und klassische Nicht-LLM-Baselines:** Da Klasse II (`0/13` bei A/C; `1/13*` bei B) und Klasse IV (`1/39` über alle Läufe) unter dem gewählten Budget nahezu unlösbar blieben, **trennten effektiv nur 26 der 52 Gesetze (Klassen I und III) zwischen den Gruppen**, was die statistische Teststärke halbierte. Künftige *Prüfstein*-Versionen sollten mittelschwere zahlentheoretische und kompositionelle Stufen ergänzen sowie klassische symbolische Regression ohne LLM — insbesondere *PySR* (Cranmer, 2023) — als Referenz mitführen.
4. **Fallzahlplanung mit offengelegter Diskordanz-Annahme:** Für 80 % Teststärke bei einem Unterschied von 8–10 Prozentpunkten (zweiseitig $\alpha = 0,05$) sind $N \ge 120\text{–}200$ trennscharfe Gesetze erforderlich — **unter der Annahme einer Diskordanzrate von rund 12 %** (entsprechend den hier beobachteten $6/52 = 11,5\%$ zwischen Gruppe A und C; Mehrfach-Seeds $k \ge 3\text{–}5$ pro Zelle können die effektive Diskordanz verändern).
5. **Kostenkurven auf eingefrorener Codebasis:** Budgetstufen (`1×, 2×, 3×`) müssen mit exakt derselben Softwareversion auf demselben Gesetzessatz getestet werden.
6. **Externe Präregistrierung:** Code, Prompts, Seed-Bereiche und primärer Endpunkt müssen vor dem ersten Testlauf öffentlich mit externem Zeitstempel eingefroren werden.

---

## 7. Reproduzierbarkeit und Offenlegung des KI-Einsatzes

**Code- und Datenverfügbarkeit.** Ein bereinigtes, eigenständig ausführbares Open-Source-Paket (`v1.0.0`) — bestehend aus allen Benchmark-Generatoren (`engine/pruefstein_v1.py`, `engine/pruefstein_stage2.py`), Solver-Pipelines (`engine/pruefstein_stage2_study.py`), Unit-Tests (`tests/`), den generierten Python-Diagnoseskripten, den normierten Roh-JSON-Ergebnissen aller 52 Gesetze (`data/`) sowie einem deterministischen Prüftool (`scripts/verify_paper_results.py`) — wird zeitgleich mit diesem Preprint unter Apache-2.0 (Code) und CC-BY-4.0 (Daten/Text) über `https://luminea-research.org` (sowie GitHub/Zenodo) veröffentlicht. Die Anhänge A und B dokumentieren die Prompt-Strukturen und sämtliche 20 Sub-Templates direkt in diesem Dokument.

**Autorenverantwortung und Offenlegung der KI-Unterstützung (gemäß COPE / ICMJE).** Martin Schweizer ist alleiniger Autor dieser Arbeit und trägt die vollständige inhaltliche und wissenschaftliche Verantwortung. Entsprechend den Richtlinien von COPE, ICMJE und arXiv — nach denen KI-Systeme keine Autorenschaft übernehmen können — wird die KI-Nutzung hier transparent im Methodenteil offengelegt: Die Implementierung der Python-Codebasis, Auswertungsskripte und Textentwürfe erfolgte unter Einsatz von **Antigravity**, Googles agentischer Entwicklungsumgebung auf Basis von Gemini-Modellen. Methodisch zu beachten ist dabei die **Modellfamilien-Überschneidung:** Google Gemini (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`) war zugleich Basismodell der Entwicklungsumgebung und eine der vier getesteten Modellfamilien neben Anthropic Claude, OpenAI GPT und xAI Grok; die Anbieterzuweisung im Experiment erfolgte deterministisch per Index-Rotation (`law_index mod 4`).

---

## Anhang A: Übersicht der Prompt-Strukturen aller Vergleichsgruppen

Alle Gruppen erhielten identische Typbeschreibungen (`public_hint_schema`), die Liste bisheriger Messpunkte `[{'point': ..., 'y': ...}]` sowie denselben Regelblock (`LAB_RULES_BLOCK`: reine Funktion `def run(inputs, state):` ohne `import`, `lambda`, `try/except` oder `_dunder`-Zugriffe; `math`, `statistics`, `divmod` global verfügbar; Hinweis auf die einmalige 1.000-Punkte-Fernprüfung; Auswahl zwischen JSON `{"tool": "probe_system", "points": [...]}` mit bis zu 16 Punkten oder einem Python-Codeblock mit `def run(inputs, state):`).
- **Gruppe A (`Solo-Pool`):** Schritt 1 fordert 14–16 1D-Rand-/Prim-/Impulspunkte an; Schritt 2 fordert 14–16 Kopplungs-/Modulo-/Übergangspunkte an (oder frühe Abgabe); Schritt 3 erzwingt `submit_law`.
- **Gruppe B (`Iterative Mutation`):** Schritt 1 fordert 12–16 Isolationspunkte an; jeder gerade Schritt (bzw. ab 68 % Verbrauch des nominellen Deckels oder 72 Messpunkten) erzwingt `submit_law` unter Anzeige des besten bisherigen Codes, der `near_exact_matches / 40`-Trefferquote und bis zu 3 Gegenbeispielen.
- **Gruppe C (`Multi-LLM-Pipeline`):** Blendet vorab die JSON-Ausgaben der aktiven Python-Diagnoseskripte ein (`run_microscope_sensors`). Stufe 1 ($p_1$) führt je einen Mess- (`M1`) und Pflicht-Abgabezug (`M2`) für Randschnitte aus; Stufe 2 ($p_2 \neq p_1$) erhält den Code aus Stufe 1 samt exakten Residuen `delta_y = true_y - pred_1` und führt je einen orthogonalen Mess- (`V1`) und Pflicht-Abgabezug (`V2`) aus; Stufe 3 nutzt in Runde 1 und 3 einen kurzen `fast`-Kritiker-Prompt, gefolgt von alternierenden `deep`/`fast`-Synthese-Aufrufen (in Serie 3 optional mit `# WORKBENCH`). Der vollständige Wortlaut steht in `engine/pruefstein_stage2_study.py`.

---

## Anhang B: Vollständige Spezifikation aller 20 Generator-Sub-Templates (`engine/pruefstein_stage2.py`)

Für jedes Gesetz `(law_id, law_class, sub_variant, seed)` werden die Koeffizienten deterministisch per SHA-256-geseedetem `random.Random` gezogen (`v = sub_variant mod 5`):

| Template | Eingabetyp | Exakte Orakel-Gleichung | Parametermengen |
| :--- | :---: | :--- | :--- |
| `I.0` | `uvw_float` | $y = \frac{au^2 + bvw}{u + c} + d(u - v)^2$ | $a \in \{2,3,4,5\},\; b \in \{2,3,5,6\},\; c \in \{2,3,4,5\},\; d \in \{0.5,1.5,2.0\}$ |
| `I.1` | `uvw_float` | $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$ | $a \in \{2,3,4\},\; b \in \{4,9,16\},\; c \in \{2,3,5\},\; d \in \{1,2,4\}$ |
| `I.2` | `uvw_float` | $y = \frac{a(uv - w^2)}{u + v + b} + cuw + dv$ | $a \in \{3,4,6\},\; b \in \{2,3,5\},\; c \in \{0.5,1.5,2.0\},\; d \in \{2,3,4\}$ |
| `I.3` | `uvw_float` | $y = au\ln(1 + bv) + c(w - u)^2 + dv\cos(\pi(u - w)/p)$ | $a \in \{2,3,4\},\; b \in \{1,2,3\},\; c \in \{0.5,1.0,1.5\},\; d \in \{2,4,6\},\; p \in \{2,4\}$ |
| `I.4` | `uvw_float` | $y = \frac{auv}{w + c} + b\sqrt{v^2 + w^2} + du^2$ | $a \in \{2,3,4\},\; b \in \{2,4,5\},\; c \in \{1,2,3\},\; d \in \{0.5,1.5,2.5\}$ |
| `II.0` | `uvw_int` | $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$ | $a \in \{2,3,4\},\; b \in \{2,3,5\},\; c \in \{1,2,3\},\; p \in \{5,7,11\}$ |
| `II.1` | `uvw_int` | $y = a\Omega(u)w + b\operatorname{lcm}(u,v) + c((u + w) \bmod p)$ | $a \in \{2,3,5\},\; b \in \{1,2,3\},\; c \in \{2,4\},\; p \in \{5,7\}$ |
| `II.2` | `uvw_int` | $y = a\operatorname{sopfr}(u)v + b\omega(v)w^2 + c\gcd(u,w)$ | $a \in \{2,3\},\; b \in \{2,4\},\; c \in \{3,5\}$ |
| `II.3` | `uvw_int` | $y = a\varphi(u) + bvw$ (falls $\gcd(u,v)=1$) sonst $a\varphi(u) + c\gcd(u,v) + w$ | $a \in \{2,3,4\},\; b \in \{2,3\},\; c \in \{4,5,7\}$ |
| `II.4` | `uvw_int` | $y = a\operatorname{lcm}(u,w) + b\tau(v)u + c(w \bmod p)$ | $a \in \{2,3,4\},\; b \in \{2,3,5\},\; c \in \{1,2,4\},\; p \in \{5,7,11\}$ |
| `III.0` | `seq_int` | $s_0=0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ (falls $x_t > \theta$) sonst $s_{t-1} + cx_t$ | $\theta \in \{3,4,5\},\; a \in \{2,3\},\; b \in \{2,3\},\; c \in \{1,2\}$ |
| `III.1` | `seq_int` | $s_0=0, p_0=1;\; p_t = -p_{t-1}\text{ falls } x_t \ge \theta;\; s_t = a s_{t-1} + p_t b x_t + c$ | $\theta \in \{4,5,6\},\; a \in \{2,3\},\; b \in \{2,3,4\},\; c \in \{1,2\}$ |
| `III.2` | `seq_float` | $p_0=0, v_0=0;\; v_t = d v_{t-1} + a x_t - b p_{t-1},\; p_t = p_{t-1} + v_t$ | $d \in \{0.5,0.75\},\; a \in \{2.0,3.0\},\; b \in \{0.25,0.5\}$ |
| `III.3` | `seq_int` | $s_0 = c_0;\; q_t = a s_{t-1} + b x_t,\; s_t = (q_t \bmod m) + d\lfloor q_t / m \rfloor$ | $c_0 \in \{1,2\},\; a \in \{3,4\},\; b \in \{2,5\},\; m \in \{11,13,17\},\; d \in \{2,3\}$ |
| `III.4` | `seq_float` | $s_0=0;\; s_t = a s_{t-1} + b x_t^2$ (falls $x_t \ge \theta$) sonst $a s_{t-1} + c x_t$ | $\theta \in \{4,5\},\; a \in \{0.5,0.75\},\; b \in \{2.0,3.0\},\; c \in \{1.5,2.5\}$ |
| `IV.0` | `uvw_float` | $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$ | $a \in \{2,3,4\},\; b \in \{3,4,6\},\; c \in \{2,3\},\; d \in \{1.5,2.0,2.5\}$ |
| `IV.1` | `uvw_int` | $g = \gcd(u,v),\; y = ag^2\tau(w) + b(u/g + v/g)(w \bmod p)$ | $a \in \{2,3\},\; b \in \{2,3,4\},\; p \in \{5,7\}$ |
| `IV.2` | `uvw_float` | $z = uv - aw^2;\; y = bz + c(u + v)$ (falls $z \ge 0$) sonst $-dz^2 + c(u + v)$ | $a \in \{2,3\},\; b \in \{2,3,4\},\; c \in \{2,5\},\; d \in \{0.5,1.5\}$ |
| `IV.3` | `seq_u_int` | $e = \sum_{x \in \text{seq}} (ax \text{ falls } 2 \mid x \text{ sonst } bx^2),\; y = e\gcd(e,u) + c\tau(u)$ | $a \in \{2,3\},\; b \in \{1,2\},\; c \in \{3,5\}$ |
| `IV.4` | `uvw_float` | $r = \sqrt{u^2 + av^2},\; q = \frac{u + bw}{v + c},\; y = rq + dw$ | $a \in \{4,9\},\; b \in \{2,3\},\; c \in \{2,4\},\; d \in \{1.5,2.5\}$ |

---

## Literaturverzeichnis

1. Cai, T., Wang, X., Ma, T., Chen, X., & Zhou, D. (2023). Large language models as tool makers (*LATM*). *arXiv:2305.17126* / *ICLR 2024*.
2. Cranmer, M. (2023). Interpretable machine learning for science with PySR and SymbolicRegression.jl. *arXiv:2305.01582*.
3. Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., & Mordatch, I. (2023). Improving factuality and reasoning in language models through multiagent debate. *arXiv:2305.14325* / *ICML 2024*.
4. Guo, Q. et al. (2024). Connecting large language models with evolutionary algorithms yields powerful prompt optimizers (*EvoPrompt*). *Proceedings of ICLR 2024*.
5. La Cava, W. et al. (2021). Contemporary symbolic regression methods and their relative performance (*SRBench*). *NeurIPS Datasets and Benchmarks Track*.
6. Lehman, J. et al. (2022). Evolution through large models (*ELM*). *arXiv:2206.08896*.
7. Liu, F. et al. (2024). Evolution of Heuristics (*EoH*). *Proceedings of ICML 2024*.
8. Ma, Y. J. et al. (2024). Eureka: Human-level reward design via coding large language models. *Proceedings of ICLR 2024*.
9. Meyerson, E. et al. (2023). Language model crossover: Variation through few-shot prompting (*LMX*). *arXiv:2302.12170* / *ACM TELO*.
10. Novikov, A. et al. (2025). AlphaEvolve: A coding agent for scientific and algorithmic discovery. *arXiv:2506.13131*.
11. Panigrahy, R., Talwar, K., Uyeda, L., & Wieder, U. (2011). Heuristics for vector bin packing. *Microsoft Research Technical Report*.
12. Romera-Paredes, B. et al. (2024). Mathematical discoveries from program search with large language models (*FunSearch*). *Nature*, 625, 468–475.
13. Shojaee, P. et al. (2025a). LLM-SR: Scientific equation discovery via programming with large language models. *Proceedings of ICLR 2025*.
14. Shojaee, P. et al. (2025b). LLM-SRBench: A new benchmark for scientific equation discovery with large language models. *arXiv:2504.10415* / *ICML 2025*.
15. Trinh, T. H., Wu, Y., Le, Q. V., He, H., & Luong, T. (2024). Solving olympiad geometry without human demonstrations (*AlphaGeometry*). *Nature*, 625, 476–482.
16. Udrescu, S.-M., & Tegmark, M. (2020). AI Feynman: A physics-inspired method for symbolic regression. *Science Advances*, 6(16), eaay2631.
17. Wang, G. et al. (2023). Voyager: An open-ended embodied agent with large language models. *arXiv:2305.16291* / *TMLR*.
18. Wang, J. et al. (2024). Mixture-of-Agents enhances large language model capabilities. *arXiv:2406.04692* / *ICLR 2025*.
19. Zhang, J., Hu, S., Lu, C., Lange, R., & Clune, J. (2025). Darwin Gödel Machine: Open-ended evolution of self-improving agents. *arXiv:2505.22954*.
