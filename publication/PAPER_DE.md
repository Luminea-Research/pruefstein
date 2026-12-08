# Zweistufige Residuenanpassung über verschiedene Sprachmodelle und wiederverwendbare Code-Werkzeuge zur Entdeckung mathematischer Gesetze: Ein explorativer Benchmark- und Methodenbericht

**Autor:** Martin Schweizer  
Independent AI Research (`luminea-research.org`), München, Deutschland  

**Datum:** 3. Dezember 2026 · *Explorativer Preprint*

---

## Zusammenfassung (Abstract)

Um zu prüfen, ob mehrstufige Sprachmodell-Pipelines (LLMs) tatsächliche mathematische Zusammenhänge finden — statt bekannte Formeln aus den Trainingsdaten abzurufen oder lokale Stichproben durch Kurvenanpassung zu überfitten —, braucht es synthetische Testaufgaben ohne Vorwissens-Überlappung. Wir stellen *Prüfstein* vor, einen Benchmark zur Entdeckung mathematischer Gesetze mit aktiver Messpunktwahl. Die getesteten Verfahren dürfen unbekannte Mehrvariablen- und Zustandssysteme in einem kleinen Nahbereich (`[0, 25]` für Gleitkommazahlen, `[1, 30]` für Ganzzahlen, Länge `1..10` für Sequenzen) aktiv abfragen und reichen anschließend eine ausführbare Python-Funktion ein, die einmalig auf 1.000 ungesehenen Punkten im Fernbereich (`[30, 320]`, `[150, 3200]` bzw. Länge `13..20`) geprüft wird. Über acht eingefrorene kommerzielle API-Modelle vierer Anbieter (Google Gemini, Anthropic Claude, OpenAI GPT und xAI Grok) haben wir in drei aufeinanderfolgenden Serien ($N = 52$ Blind-Gesetze, je $k = 1$ Lauf pro Zelle) drei Ansätze unter gleicher nomineller Kostenobergrenze pro Aufgabe verglichen: (A) einen Einzelmodell-Pool mit unabhängigen Neustarts, (B) eine schrittweise Mutationsschleife (*FunSearch*-artig) sowie (C) eine Pipeline aus zweistufiger Residuenanpassung über zwei Anbieter, kurzem Kritiker-Prompt und wiederverwendbaren Python-Diagnoseskripten.

Beim Hauptkriterium — der exakten Rekonstruktion des Gesetzes im Fernbereich — löste Gruppe C 17/52 Gesetze (32,7 %, 95-%-Wilson-KI `[21,5 %, 46,2 %]`) gegenüber 13/52 (25,0 %, `[15,2 %, 38,2 %]`) in Gruppe A (5:1 abweichende Paare, zweiseitiger exakter McNemar-Test $p = 0,2188$) und 13/52 (25,0 % protokolliert; 14/52 = 26,9 % `[16,8 %, 40,3 %]` nach Anhebung eines `range`-Limits in Welle 1) in Gruppe B. Dieser Unterschied ist statistisch nicht signifikant. Die Überprüfung der tatsächlichen Kosten und Nebenmetriken liefert drei methodische Befunde für den Entwurf von Agenten-Benchmarks:
1. Durch ihre Obergrenze von 18 Schritten beendete Gruppe B Läufe vor Erreichen des Kostendeckels. Sie verbrauchte direkt nur das 0,60-Fache von Gruppe A bei gleicher Lösungsrate und arbeitete damit pro eingesetzter Kosteneinheit am effizientesten.
2. Die geringere mittlere Abfragezahl von Gruppe C (62,9 vs. 109,4 Messpunkte pro Gesetz) geht überwiegend auf ungelöste Aufgaben zurück (72,2 vs. 128,2 Abfragen): Da die mehrstufigen Modellaufrufe rund 70 % des Aufgabenbudgets vorab binden, ist das Budget dort früher erschöpft. Auf tatsächlich gelösten Gesetzen benötigte Gruppe B die wenigsten Messungen (23,7 vs. 43,6 bei C und 53,1 bei A).
3. Rechnet man den vorherigen Rechenaufwand für die Erzeugung der Diagnoseskripte hinzu, steigt der Gesamtaufwand von Gruppe C von 0,97× (direkte Suche) auf das 1,25-Fache von Gruppe A. Da Gruppe C mehrere Bausteine gleichzeitig einsetzte und zwischen den Serien angepasst wurde, lässt sich die Wirkung einzelner Komponenten noch nicht trennen. Wir dokumentieren alle Klassenergebnisse, sämtliche 20 Funktions-Templates, die Prompt-Strukturen sowie konkrete Anforderungen an vorregistrierte Bestätigungsstudien.

---

## 1. Einleitung

Verbindet man code-erzeugende Sprachmodelle mit automatischen Auswertern, lassen sich Programme und mathematische Funktionen schrittweise suchen und verbessern. Die meisten bestehenden Verfahren ändern dabei jeweils ein einzelnes Kandidatenprogramm ab. Eine naheliegende Frage ist, ob eine Aufteilung über zwei verschiedene Modellfamilien — bei der ein erstes Modell einen einfachen Randschnitt anpasst, ein zweites Modell eines anderen Anbieters den verbleibenden Restfehler modelliert und wiederverwendbare Python-Skripte einfache Datenmerkmale vorab prüfen — die Trefferquote bei festem Aufgabenbudget erhöht.

Dieser Bericht beschreibt eine explorative Untersuchung, die ursprünglich von biologischen Vorbildern in einer Multi-Agenten-Umgebung (Arbeitsname *Luminea*) angeregt wurde, hier jedoch nüchtern auf ihre tatsächlichen Rechenschritte zurückgeführt wird. Alle Sprachmodelle waren unveränderte kommerzielle API-Modelle mit festen Gewichten, alle Aufgaben waren deterministische Python-Simulationen ohne reale Sensoren, und das getestete Verfahren entspricht algorithmisch einer zweistufigen Residuenanpassung (ähnlich dem funktionalen Boosting) in Verbindung mit vorab erzeugten Python-Hilfsskripten.

Die Arbeit umfasst zwei Beiträge:
1. **Den *Prüfstein*-Benchmark zur aktiven Gesetzes-Entdeckung:** Ein synthetisches Testfeld aus 20 parametrisierten kontinuierlichen, zahlentheoretischen, zustandsbehafteten und zweistufigen Funktions-Templates, das aktive Messungen im Nahbereich (`probe_system`) strikt von einer einmaligen Blindprüfung auf 1.000 weit entfernten Testpunkten trennt.
2. **Einen explorativen Vergleich über 52 Gesetze samt Methodenprüfung:** Transparente Darstellung eines statistisch nicht signifikanten Hauptbefunds (32,7 % vs. 25,0 %, $p = 0,219$) sowie der Nachweis, wie Schrittgrenzen gegenüber Kostengrenzen Effizienzvergleiche verzerren, wie feste Aufgabenbudgets zu irreführenden Unterschieden bei der Messpunktzahl führen ($p < 10^{-6}$ infolge früherer Budgeterschöpfung bei Fehlversuchen) und wie zu schwere Aufgabenklassen die statistische Teststärke halbieren.

---

## 2. Verwandte Arbeiten

**Evolutionäre Programmsuche und Kombination über Sprachmodelle.** *ELM* (Lehman et al., 2022) und *FunSearch* (Romera-Paredes et al., 2024) begründeten die sprachmodellgestützte Programmmutation, erweitert auf Heuristikentwurf in *EoH* (Liu et al., 2024), Belohnungsfunktionen in *Eureka* (Ma et al., 2024), Algorithmen-Suche in *AlphaEvolve* (Novikov et al., 2025) und selbstmodifizierende Agenten in der *Darwin Gödel Machine* (Zhang et al., 2025). Die Kombination mehrerer Kandidaten über Sprachmodelle wurde in *Language Model Crossover (LMX)* (Meyerson et al., 2023) und *EvoPrompt* (Guo et al., 2024) untersucht. Anders als *LMX*, das unabhängige Kandidaten direkt mischt, übergibt Gruppe C die expliziten Restfehler $\delta y = y - f_1(x)$ von Modell 1 an Modell 2 und ähnelt damit einer stufenweisen Residuenanpassung sowie Multi-Agenten-Debatten und *Mixture-of-Agents*-Ansätzen (Du et al., 2023; Wang et al., 2024).

**Wiederverwendbare Code-Werkzeuge und Symbolische Regression.** Das Sammeln wiederverwendbarer Python-Funktionen knüpft direkt an *Voyager* (Wang et al., 2023) sowie *LLMs as Tool Makers (LATM)* (Cai et al., 2023) an. In der klassischen symbolischen Regression (*PySR*, Cranmer, 2023; *SRBench*, La Cava et al., 2021; *AI Feynman*, Udrescu & Tegmark, 2020), der sprachmodellbasierten Gleichungssuche (*LLM-SR*, Shojaee et al., 2025a) und der synthetischen Geometrie (*AlphaGeometry*, Trinh et al., 2024) muss ausgeschlossen werden, dass Modelle bekannte Lehrbuchformeln lediglich wiedererkennen; hierfür nutzt *LLM-SRBench* (Shojaee et al., 2025b) abgewandelte Gleichungen. *Prüfstein* ergänzt feste Datensätze durch **aktive Messpunktwahl im Nahbereich** (`probe_system`) sowie zahlentheoretische und zustandsbehaftete Aufgabenklassen mit Fernbereichsprüfung.

---

## 3. Benchmark-Aufbau: Packing-Vorversuch und *Prüfstein*-Gesetzesklassen

### 3.1 Vorversuch: Online-3D-Container-Packing (Null-Ergebnis)
Vor den Experimenten zur Gesetzes-Entdeckung prüften wir Heuristiken beim Online-3D-Vektor-Packing über $N = 30$ synthetische Auftragsströme mit je 120 Aufträgen (`engine/pruefstein_v1.py`). Jeder Auftrag besaß drei Ressourcenbedarfe $(r_0, r_1, r_2)$ und eine Lastphase $\phi \in [0, 1)$, die bei gleichphasiger Belegung im selben Container einen nichtlinearen Aufschlag ($\propto \cos^2(\pi \Delta\phi)$) verursachte. Die beste 36-zeilige Heuristik aus Gruppe C benötigte im Mittel 41,13 Container gegenüber 41,30 für *First-Fit*, 41,33 für *Best-Fit L2*, je 41,37 für *Best-Fit L1*, Gruppe A und Gruppe B sowie 42,10 für die *Dot-Product*-Heuristik nach Panigrahy et al. (2011) (theoretische Untergrenze im Nachhinein: 40,93). Bei nur 0,4 % Abstand zu *First-Fit* und $p = 0,414$ (gepaarter Wilcoxon-Test) lag ein klares **Null-Ergebnis** vor, weil alle Verfahren bereits weniger als 1 % über der geometrischen Untergrenze arbeiteten.

### 3.2 Der *Prüfstein*-Benchmark: Gesetzesklassen I–IV und Fernbereichsprüfung
Jede Aufgabe wird deterministisch über getrennte ganzzahlige Seed-Bereiche (`random.Random(seed)`) erzeugt: Übungsaufgaben (`700.001–700.006`), Hilfsaufgaben (`300.000–499.999`) sowie drei Blind-Testserien (`950.001–950.016` für Serie 1, `960.001–960.020` für Serie 2, `970.001–970.016` für Serie 3). Alle Variablen tragen neutrale Namen (`u, v, w` oder `seq`). Jede der vier Klassen umfasst fünf zufällig parametrisierte Sub-Templates (alle 20 Gleichungen stehen in Anhang B):

1. **Klasse I — Kontinuierliche nichtlineare & rationale Funktionen (`uvw_float`):** Wurzeln, Brüche, Logarithmen und Kosinus-Terme; Nahbereich $u, v, w \in [0, 25]$, Fernbereich $u \in [45, 320],\; v \in [35, 300],\; w \in [30, 280]$ (z. B. Template `I.1`: $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$).
2. **Klasse II — Diskrete zahlentheoretische Funktionen (`uvw_int`):** Exakte ganzzahlige Verknüpfungen aus $\gcd(u,v)$, $\operatorname{lcm}(u,v)$, Teileranzahl $\tau(n)$, Primfaktor-Vielfachheit $\Omega(n)$, Anzahl verschiedener Primteiler $\omega(n)$, Primfaktorsumme $\operatorname{sopfr}(n)$, Eulerscher $\varphi$-Funktion und Modulo-Resten; Nahbereich $\{1, \dots, 30\}^3$, Fernbereich $\{150, \dots, 3200\}^3$ (z. B. Template `II.0`: $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$).
3. **Klasse III — Zustandsbehaftete Sequenz-Automaten (`seq_int` / `seq_float`):** Rekursionen mit Schwellenwerten, Vorzeichenwechsel, gedämpfter Schwingung oder Modulo-Übertrag über Listen `seq`; Nahbereichslänge $1 \dots 10$, Fernbereichslänge $13 \dots 20$ bei größerem Wertebereich (z. B. Template `III.0`: $s_0 = 0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ falls $x_t > \theta$, sonst $s_{t-1} + c x_t$).
4. **Klasse IV — Zweistufige zusammengesetzte Funktionen (`uvw_float` / `uvw_int` / `seq_u_int`):** Verschachtelte Funktionen $y = G(I_1, I_2)$ über zwei gekoppelte Zwischenterme (z. B. Template `IV.0`: $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$).

**Ablauf, Bestehenskriterium und Gegenprobe mit Polynom-Anpassung.** Jeder Lauf beginnt mit 14 Punkten aus dem Nahbereich. Die Verfahren können per `probe_system` jeweils bis zu 16 eigene Messpunkte im Nahbereich abfragen und Kandidaten (`def run(inputs, state):`) an 40 festen Validierungspunkten im Nahbereich testen (ausgeführt in einem AST-geprüften Wrapper ohne `import`/I/O und mit Schleifengrenze 20.000 gegen versehentliche Endlosschleifen; dies ist keine Sicherheits-Sandbox gegen gezielte Angriffe). Nach Laufende wird der beste Kandidat **einmalig** auf 1.000 ungesehenen Fernbereichspunkten ausgewertet: Ganzzahl-Gesetze verlangen 1.000/1.000 exakte Treffer; Gleitkomma-Gesetze verlangen einen maximalen normierten Relativfehler $\max_i |\hat{y}_i - y_i| / \max(1, |y_i|) < 10^{-4}$ auf allen 1.000 Punkten. Um zu prüfen, dass bloße lokale Kurvenanpassung diesen Test nicht besteht, wurden kubische Polynome mit 20 Termen per Kleinste-Quadrate-Methode an alle 54 Nahbereichspunkte angepasst: Sie lösten **0 von 21 kontinuierlichen `uvw_float`-Gesetzen (0,0 %)** und wichen im Fernbereich mindestens um das $20,9$-Fache ab (Median $610,4\times$).

---

## 4. Verglichene Verfahren und Versuchsablauf

![Abbildung 1: Versuchsaufbau und Fernbereichsprüfung](figures/fig1_setup_and_cliff_de.svg)

Alle drei Gruppen nutzten dieselben acht eingefrorenen API-Modelle (unterteilt in teurere „deep“- und günstigere „fast“-Modelle): Google (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`), Anthropic (`claude-sonnet-4-6` / `claude-haiku-4-5-20251001`), OpenAI (`gpt-5.2` / `gpt-5-mini`) und xAI (`grok-4.20-0309-reasoning` / `grok-4.20-0309-non-reasoning`). Pro Gesetz und Gruppe lief genau ein Durchgang ($k = 1$, Temperaturen $0,25\text{–}0,48$).

- **Gruppe A (`Solo-Pool mit Neustarts`):** Führt unabhängige 3-Schritt-Sitzungen aus (2 `fast`-Messrunden + 1 `deep`-Formelabgabe) und wechselt reihum über alle vier Anbieter, bis 40/40 Nahbereichstreffer erreicht sind oder das nominelle Aufgabenbudget verbraucht ist. Zwischen Neustarts wird kein Zustand übernommen.
- **Gruppe B (`Schrittweise Mutation einer Linie`):** Eine ans Budget angepasste Einzellinien-Variante nach dem Vorbild von *FunSearch*. Ein fest zugewiesener Anbieter pro Gesetz (`law_index mod 4`) wechselt bis zu 18 Schritte zwischen Messung und Abgabe auf Basis des besten bisherigen Programms und konkreter Gegenbeispiele. Da ab Schritt 9 nur noch günstige `fast`-Aufrufe genutzt wurden, stieß Gruppe B meist an die 18-Schritt-Grenze, bevor das Kostenbudget ausgeschöpft war, und verbrauchte direkt nur das **0,60-Fache von Gruppe A**.
- **Gruppe C (`Zweistufige Residuen-Pipeline über zwei Anbieter + Hilfsskripte`):** Verbindet vier Bausteine: (1) vorab erzeugte Python-Diagnoseskripte (3 in Serie 1; 4 in Serie 2; zusätzlich bis zu 3 Gauß-Jordan-Gleichungslöser in Serie 3); (2) **Stufe-1-Schnittanpassung** durch Anbieter $p_1$ ($f_1$); (3) **Stufe-2-Residuenanpassung** durch einen zweiten Anbieter $p_2 \neq p_1$ auf den Restfehlern $\delta y_i = y_i - f_1(x_i)$ ($f_2$); sowie (4) **Stufe-3-Kritik & Zusammenführung** (in Serie 3 ergänzt um optionale `# WORKBENCH`-Skriptaufrufe).

**Gesamtkostenrechnung und Anpassungen zwischen den Serien.** Gemessen an den direkten Suchkosten von Gruppe A (`1,00×`) verbrauchte Gruppe C direkt **0,97×**, **einschließlich des Vorlaufs zur Erzeugung der Diagnoseskripte (auf den 6 Übungsaufgaben sowie 12 Schritten auf separaten Hilfsaufgaben `300.000–499.999` vor Serie 3) jedoch das 1,25-Fache von Gruppe A** — Vorarbeit, die den Gruppen A und B nicht zur Verfügung stand. Zudem liefen die drei Serien nacheinander — **Serie 1 (`1,00×` Budget, $N=16$) $\to$ Serie 2 (`1,67×` Budget, $N=20$) $\to$ Serie 3 (`1,33×` Budget, $N=16$)** — mit Änderungen zwischen den Serien (Ausbau von Gruppe A von 2 auf 3 Schritte vor Serie 2, Erweiterung von Gruppe C sowie Anhebung von `_safe_range` von 1.024 auf 10.000 nach Welle 1 von Serie 3) und ohne externe Vorregistrierung.

---

## 5. Ergebnisse und Überprüfung der Nebenmetriken

### 5.1 Lösungsraten nach Serien und Aufgabenklassen ($N = 52$)

Tabelle 1 zeigt alle drei Serien in zeitlicher Reihenfolge mit 95-%-Wilson-Konfidenzintervallen; Tabelle 2 schlüsselt die Ergebnisse nach den Klassen I–IV auf.

| Serie (zeitliche Reihenfolge) | Gesetze ($N$) | Nominelles Budget | Gruppe A (Solo-Pool)<br>Gelöst [95-%-Wilson-KI] | Gruppe B (Mutation)<br>Gelöst [95-%-Wilson-KI] | Gruppe C (Pipeline)<br>Gelöst [95-%-Wilson-KI] | Kosten ggü. Gruppe A<br>A : B : C [Inkl. Vorlauf] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Serie 1 (3 Skripte, 1-Zug) | 16 | 1,00× | 3/16 (18,8 %)<br>`[6,6 %, 43,0 %]` | 3/16 (18,8 %)<br>`[6,6 %, 43,0 %]` | 4/16 (25,0 %)<br>`[10,2 %, 49,5 %]` | 1,00 : 0,61 : 1,04 `[1,09]` |
| Serie 2 (4 Skripte, 2-Zug) | 20 | 1,67× | 5/20 (25,0 %)<br>`[11,2 %, 46,9 %]` | 6/20 (30,0 %)<br>`[14,5 %, 51,9 %]` | 8/20 (40,0 %)<br>`[21,9 %, 61,3 %]` | 1,00 : 0,54 : 0,95 `[0,98]` |
| Serie 3 (+Löser, `# WORKBENCH`) | 16 | 1,33× | 5/16 (31,2 %)<br>`[14,2 %, 55,6 %]` | 4/16 (25,0 % / 31,2 %*)<br>`[10,2 %, 49,5 %]` | 5/16 (31,2 %)<br>`[14,2 %, 55,6 %]` | 1,00 : 0,68 : 0,94 `[1,81]` |
| **Gesamt** | **52** | — | **13/52 (25,0 %)**<br>`[15,2 %, 38,2 %]` | **13/52 (25,0 % / 26,9 %*)**<br>`[15,2 %, 38,2 %]` / `[16,8 %, 40,3 %]*` | **17/52 (32,7 %)**<br>`[21,5 %, 46,2 %]` | **1,00 : 0,60 : 0,97 `[1,25]`** |

*Fußnote zu `S22-II-01`: In Welle 1 von Serie 3 fand Gruppe B (`google`) die exakte Formel $2\tau(u)w + (v \bmod 5) + 3\gcd(u,v)^2$ (40/40 Nahbereichstreffer), nutzte aber `range(1, u + 1)`, was für Fernpunkte $u > 1024$ am damaligen Limit `_safe_range(1024)` abbrach (266/1.000 Treffer). Nach Anhebung auf 10.000 ab Welle 2 ergab die Prüfung aller 156 Einreichungen, dass nur dieser eine Lauf betroffen war.*

| Aufgabenklasse (Gesamt $N = 52$, je $n = 13$) | Serie 1 ($n=4$)<br>A / B / C | Serie 2 ($n=5$)<br>A / B / C | Serie 3 ($n=4$)<br>A / B / C | Gesamt ($n=13$)<br>Gruppe A | Gesamt ($n=13$)<br>Gruppe B | Gesamt ($n=13$)<br>Gruppe C |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Klasse I · Kontinuierlich-nichtlinear | 2 / 1 / 3 | 2 / 3 / 4 | 3 / 2 / 3 | 7/13 (53,8 %) | 6/13 (46,2 %) | 10/13 (76,9 %) |
| Klasse II · Diskrete Zahlentheorie | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0* / 0 | 0/13 (0,0 %) | 0/13 (1/13*) | 0/13 (0,0 %) |
| Klasse III · Zustands-Automaten | 1 / 2 / 1 | 3 / 3 / 3 | 2 / 2 / 2 | 6/13 (46,2 %) | 7/13 (53,8 %) | 6/13 (46,2 %) |
| Klasse IV · Zweistufig zusammengesetzt | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 0 | 0/13 (0,0 %) | 0/13 (0,0 %) | 1/13 (7,7 %) |

**Statistische Prüfung des Hauptkriteriums.** Über alle 52 Gesetze löste Gruppe C vier Aufgaben mehr als Gruppe A (5 nur von C gelöst, 1 nur von A gelöst, 12 von beiden). Der exakte zweiseitige McNemar-Test ergibt $p = 0,2188$ (gegenüber Gruppe B: $p = 0,2891$ protokolliert bzw. $p = 0,5078$ bereinigt bei 6:3 abweichenden Paaren). **Ein statistisch signifikanter Vorteil bei der Gesamtlösungsrate liegt damit nicht vor.** Der Vorsprung von Gruppe C stammt fast vollständig aus Klasse I (10/13 vs. 7/13) sowie einer einzelnen Aufgabe in Klasse IV (`S21-IV-01`, $y = \frac{4(u^2 + 4v^2)}{1 + (v - 2w)^2} + 2(v - 2w)$), während Klasse III ausgeglichen war (6, 7, 6) und die Klassen II und IV für alle Gruppen nahezu unlösbar blieben.

### 5.2 Nebenmetriken: Warum weniger Messpunkte auf frühere Budgeterschöpfung zurückgehen

![Abbildung 2: Ergebnisse nach Klassen und Messpunktzahlen auf gelösten vs. ungelösten Aufgaben](figures/fig2_results_and_artifact_de.svg)

**Getrennte Auswertung gelöster und ungelöster Aufgaben.** Über alle 52 Gesetze fragte Gruppe C im Mittel 62,9 Messpunkte ab, gegenüber 80,4 (Gruppe B) und 109,4 (Gruppe A; Wilcoxon $p < 10^{-6}$). Trennt man gelöste und ungelöste Aufgaben (Tabelle 3), zeigt sich, dass dies kein Zeichen sparsamerer Messungen ist:

| Gruppe | Ø Messpunkte<br>(Alle $N=52$) | Ø Messpunkte<br>(Nur Gelöste) | Ø Messpunkte<br>(Nur Ungelöste) | Ø Messpunkte auf gemeinsam<br>Gelösten A∩C ($n=12$) | Ø Codezeilen<br>(Alle Gelösten) | Ø Codezeilen auf gemeinsam<br>Gelösten A∩B∩C ($n=9$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Gruppe A (Solo-Pool) | 109,4 | 53,1 ($n=13$) | 128,2 ($n=39$) | 52,2 | 10,31 (`134/13`) | 10,67 LOC |
| Gruppe B (Mutation) | 80,4 | 23,7 ($n=13$) | 99,3 ($n=39$) | — | 9,15 (`119/13`) | 9,89 LOC |
| Gruppe C (Pipeline) | 62,9 | 43,6 ($n=17$) | 72,2 ($n=35$) | 40,0 | 7,29 (`124/17`) | 8,44 LOC |

Auf tatsächlich gelösten Gesetzen brauchte Gruppe B die wenigsten Messpunkte (23,7), und auf den $n = 12$ gemeinsam von A und C gelösten Aufgaben schrumpft der Abstand auf 52,2 vs. 40,0. Der große Gesamtabstand entsteht allein bei den **ungelösten** Aufgaben: Findet Gruppe A keine Lösung, startet sie weitere günstige `fast`-Messrunden bis zur Budgetgrenze (128,2 Punkte), während Gruppe C rund 70 % des Budgets für mehrstufige `deep`-Synthese- und Kritik-Aufrufe ausgibt und das Limit schon nach 72,2 Punkten erreicht.

**Vergleich der Codelänge (`LOC`) auf denselben Aufgaben.** Um Verzerrungen durch unterschiedlich schwere Teilmengen zu vermeiden, vergleichen wir die gemeinsam gelösten Gesetze: Auf $A \cap C$ ($n = 12$) ergeben sich 10,58 vs. 7,92 Zeilen (gepaarter Wilcoxon $p = 0,218$, nicht signifikant), auf $A \cap B \cap C$ ($n = 9$) 10,67 (A), 9,89 (B) und 8,44 (C) Zeilen.

### 5.3 Budgetspielraum zwischen den Serien
In Serie 3 (`1,33×` Budget) führten zusätzliche `# WORKBENCH`-Aufrufe bei vier Aufgaben dazu, dass das Aufgabenbudget unmittelbar vor der letzten Formelabgabe erschöpft war. Das deutet darauf hin, dass mehrstufige Pipelines genügend Budgetspielraum brauchen, um ihre Vorlaufkosten zu decken — **ein festes Schwellengesetz belegen diese Daten jedoch nicht**: Zwischen den Serien wechselten sowohl die Aufgaben (Gruppe A schnitt bei `1,33×` mit 31,2 % besser ab als bei `1,67×` mit 25,0 %) als auch die Pipeline-Details, und die Konfidenzintervalle in Tabelle 1 überlappen stark.

---

## 6. Diskussion: Grenzen und Anforderungen an Bestätigungsstudien

Aus dieser Untersuchung ergeben sich sechs Anforderungen für belastbare Folgestudien:
1. **Einzeltests statt gebündelter Pakete:** Um Ursachen sauber zuzuordnen, müssen Einzelanbieter, wechselnder Solo-Pool, zweistufige Residuenanpassung (gleicher vs. zweiter Anbieter), **unabhängige Kreuzung zweier Vorschläge** (beide Modelle suchen *ohne* Kenntnis der Residuen des anderen, erst danach folgt die Zusammenführung) sowie Diagnoseskripte und Kritiker-Prompt getrennt geprüft werden.
2. **Gleicher tatsächlicher Kostenaufwand:** Zwei Asymmetrien beeinflussten den Vergleich: Gruppe C nutzte einschließlich Skript-Vorlauf das `1,25-Fache` von Gruppe A, während Gruppe B durch ihre 18-Schritt-Grenze bei `0,60×` von Gruppe A gestoppt wurde — und damit pro direkt eingesetzter Kosteneinheit sogar die höchste Lösungsrate erzielte (`25,0 %` bzw. `26,9 %*` bei `0,60×` Kosten). Folgestudien müssen frühe Schrittgrenzen aufheben und Vorlaufkosten für Werkzeuge gleichmäßig einrechnen.
3. **Abgestufte Schwierigkeit und klassische Vergleichsverfahren ohne LLM:** Da Klasse II (`0/13` bei A/C; `1/13*` bei B) und Klasse IV (`1/39` insgesamt) unter diesem Budget fast unlösbar waren, **trugen effektiv nur 26 der 52 Gesetze (Klassen I und III) zur Unterscheidung bei**, was die Teststärke halbierte. Künftige Versionen sollten mittelschwere diskrete und zusammengesetzte Aufgaben ergänzen und klassische symbolische Regression ohne Sprachmodell — etwa *PySR* (Cranmer, 2023) — einbeziehen.
4. **Fallzahlplanung und Mehrfachläufe:** Um einen Unterschied von 8–10 Prozentpunkten mit 80 % Teststärke (zweiseitig $\alpha = 0,05$) abzusichern, werden $N \ge 120\text{–}200$ trennscharfe Aufgaben benötigt — **ausgehend von rund 12 % abweichenden Paaren** (wie den hier beobachteten $6/52 = 11,5\%$ zwischen A und C) sowie mehreren Wiederholungen ($k \ge 3\text{–}5$) pro Aufgabe.
5. **Kostenkurven mit eingefrorenem Code:** Verschiedene Budgetstufen (`1×, 2×, 3×`) müssen mit unverändertem Programmcode auf denselben Aufgaben verglichen werden.
6. **Öffentliche Vorregistrierung:** Code, Prompts, Seed-Bereiche und Hauptkriterium sollten vor dem ersten Testlauf mit Zeitstempel festgelegt werden.

---

## 7. Reproduzierbarkeit und Offenlegung des KI-Einsatzes

**Code- und Datenverfügbarkeit.** Ein eigenständig ausführbares Open-Source-Paket (`v1.0.0`) — mit allen Generatoren (`engine/pruefstein_v1.py`, `engine/pruefstein_stage2.py`), Suchverfahren (`engine/pruefstein_stage2_study.py`), Unit-Tests (`tests/`), den Python-Diagnoseskripten aus Gruppe C, den normierten Ergebnisdateien aller 52 Gesetze (`data/`) sowie einem deterministischen Prüftool (`scripts/verify_paper_results.py`) — steht unter Apache-2.0 (Code) und CC-BY-4.0 (Daten/Text) unter `https://luminea-research.org` (sowie auf GitHub und Zenodo) bereit. Die Anhänge A und B enthalten die Prompt-Strukturen und alle 20 Funktions-Templates.

**Autorenverantwortung und KI-Einsatz (gemäß COPE / ICMJE).** Martin Schweizer ist alleiniger Autor dieser Arbeit und trägt die volle Verantwortung für Konzeption, Durchführung, Auswertung und Gültigkeit. Gemäß den Richtlinien von COPE, ICMJE und arXiv — wonach KI-Werkzeuge keine Autorenschaft übernehmen können — wird deren Einsatz hier offengelegt: Die Umsetzung des Python-Codes, der Prüfskripte und der Textentwürfe wurde durch **Antigravity** unterstützt, Googles Entwicklungsumgebung auf Basis von Gemini-Modellen. Zu beachten ist dabei die **Überschneidung der Modellfamilie:** Google Gemini (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`) diente sowohl als Basismodell der Entwicklungsumgebung als auch als eine der vier getesteten Modellfamilien neben Anthropic Claude, OpenAI GPT und xAI Grok; die Zuteilung auf die Aufgaben erfolgte fest per Index-Rotation (`law_index mod 4`).

---

## Anhang A: Übersicht der Prompt-Strukturen aller Vergleichsgruppen

Alle Gruppen erhielten identische Typbeschreibungen (`public_hint_schema`), die bisherigen Messpunkte `[{'point': ..., 'y': ...}]` sowie denselben Regelblock (`LAB_RULES_BLOCK`: reine Funktion `def run(inputs, state):` ohne `import`, `lambda`, `try/except` oder `_dunder`-Zugriffe; `math`, `statistics`, `divmod` verfügbar; Hinweis auf die einmalige 1.000-Punkte-Fernprüfung; pro Zug entweder JSON `{"tool": "probe_system", "points": [...]}` mit bis zu 16 Punkten oder ein Python-Codeblock mit `def run(inputs, state):`).
- **Gruppe A (`Solo-Pool`):** Schritt 1 fordert 14–16 1D-Rand-/Prim-/Impulspunkte an; Schritt 2 fordert 14–16 Kopplungs-/Modulo-/Übergangspunkte an (oder frühe Abgabe); Schritt 3 verlangt `submit_law`.
- **Gruppe B (`Schrittweise Mutation`):** Schritt 1 fordert 12–16 Isolationspunkte an; jeder gerade Schritt (bzw. ab 68 % Budgetverbrauch oder 72 Messpunkten) verlangt `submit_law` unter Angabe des besten bisherigen Codes, der `near_exact_matches / 40`-Trefferquote und bis zu 3 Gegenbeispielen.
- **Gruppe C (`Zweistufige Residuen-Pipeline`):** Fügt vorab die JSON-Ausgaben der Python-Diagnoseskripte ein (`run_microscope_sensors`). Stufe 1 ($p_1$) führt je einen Mess- (`M1`) und Abgabezug (`M2`) für Randschnitte aus; Stufe 2 ($p_2 \neq p_1$) erhält den Code aus Stufe 1 samt Restfehlern `delta_y = true_y - pred_1` und führt je einen ergänzenden Mess- (`V1`) und Abgabezug (`V2`) aus; Stufe 3 nutzt in Runde 1 und 3 einen kurzen `fast`-Kritiker-Prompt, gefolgt von wechselnden `deep`/`fast`-Synthese-Aufrufen (in Serie 3 optional mit `# WORKBENCH`). Der genaue Wortlaut steht in `engine/pruefstein_stage2_study.py`.

---

## Anhang B: Vollständige Spezifikation aller 20 Generator-Sub-Templates (`engine/pruefstein_stage2.py`)

Für jedes Gesetz `(law_id, law_class, sub_variant, seed)` werden die Parameter deterministisch per SHA-256-geseedetem `random.Random` gezogen (`v = sub_variant mod 5`):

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
