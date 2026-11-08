# Portfolio-Optimierung mit Python (XETRA / Yahoo Finance)

Dieses Projekt analysiert ein Portfolio aus mindestens zwei Aktien anhand historischer Tageskurse von Yahoo Finance. Es berechnet das **Minimum-Variance-Portfolio**, die **Efficient Frontier**, das **Maximum-Sharpe-Portfolio** und die **Capital Market Line (CML)**. Zusätzlich kann ein individuelles Portfolio aus dem Maximum-Sharpe-Portfolio und einer risikofreien Anlage zusammengestellt werden.

Die Berechnungen orientieren sich an der Markowitz-Portfoliotheorie. Die Ergebnisse sind historische Schätzungen und keine Renditegarantie oder Anlageempfehlung.

---

## Inhalt

1. [Projektüberblick](#projektüberblick)
2. [Voraussetzungen und Installation](#voraussetzungen-und-installation)
3. [Ausführung](#ausführung)
4. [XETRA-Ticker und Aktiennamen](#xetra-ticker-und-aktiennamen)
5. [Funktion 1: `analyze_portfolio()`](#funktion-1-analyze_portfolio)
6. [Berechnung unter der Haube](#berechnung-unter-der-haube)
7. [Ergebnisse von Funktion 1](#ergebnisse-von-funktion-1)
8. [Funktion 2: `calculate_individual_portfolio()`](#funktion-2-calculate_individual_portfolio)
9. [Grenzen und Annahmen](#grenzen-und-annahmen)
10. [Typische Fehler](#typische-fehler)

---

## Projektüberblick

Die Bibliothek liegt in:

```text
src/portfolio_optimizer_xetra.py
```

Sie stellt genau zwei öffentliche Funktionen bereit:

| Funktion | Zweck |
|---|---|
| `analyze_portfolio()` | Lädt historische Kurse, berechnet die Portfoliokennzahlen, optimiert MVP und Maximum Sharpe, erstellt Efficient Frontier und CML und gibt eine CML-Tabelle aus. |
| `calculate_individual_portfolio()` | Berechnet ein individuelles Portfolio aus dem Maximum-Sharpe-Portfolio und der risikofreien Anlage und markiert es in einer zweiten Grafik. |

Die zweite Funktion verwendet das Ergebnis der ersten Funktion. Die Aktienkurse und Optimierungen werden dadurch für das individuelle Portfolio nicht erneut heruntergeladen bzw. neu berechnet.

## Voraussetzungen und Installation

Das Projekt verwendet `uv` zur Verwaltung der Python-Umgebung und Abhängigkeiten.

Die Bibliothek benötigt:

- `numpy` – numerische Berechnungen und Matrizen
- `pandas` – Kursdaten, Renditereihen und Tabellen
- `matplotlib` – Efficient-Frontier-/CML-Grafiken
- `yfinance` – historische Kursdaten von Yahoo Finance
- `scipy` – numerische Portfoliooptimierung mit SLSQP
- `jupyterlab ipykernel` – für Ausführung im "run.ipynb"
- `IPython` – formatierte Tabellenausgabe in Jupyter (optional; ohne IPython wird die Tabelle als Text ausgegeben)

### Instalation

- Repository klonen und in den Projektordner wechseln:

```bash
git clone <REPOSITORY-URL>
cd <REPOSITORY-ORDNER>
```

- Die erwartete Projektstruktur ist:

```text
projektordner/
├── src/
│   └── portfolio_optimizer_xetra.py
├── run.ipynb
├── pyproject.toml
├── uv.lock
└── README.md
```

- Wenn die Abhängigkeiten bereits in `pyproject.toml` und `uv.lock` hinterlegt sind (sollte der Fall sein), reicht nach dem Klonen:

```bash
uv sync
```

- Falls die Projektabhängigkeiten  nicht eingetragen sind, können sie ergänzt werden mit:

```bash
uv add numpy pandas matplotlib yfinance scipy ipython
uv add --dev jupyterlab ipykernel
```

##  Ausführung

1. run.ipynb öffnen.

- Das Notebook muss aus dem Projektstamm heraus bzw. mit dem Projektstamm als Arbeitsverzeichnis ausgeführt werden, damit der Import `from src...` funktioniert.

2. Oben rechts auf Select Kernel klicken.
- Die Python-Umgebung .venv auswählen.

3. Gewollte Notebook-Zellen (s. unten) ausführen



### Import in `run.ipynb`

In der ersten Notebook-Zelle:

```python
from src.portfolio_optimizer_xetra import (
    analyze_portfolio,
    calculate_individual_portfolio,
)
```

---

## XETRA-Ticker und Aktiennamen

Die Funktion erwartet **vollständige Yahoo-Finance-Ticker mit dem Suffix `.DE`**. Sie ergänzt kein Suffix automatisch.

Beispiele:

```python
"SIE.DE"   # Siemens
"SAP.DE"   # SAP
"P911.DE"  # Porsche AG
"ALV.DE"   # Allianz
"BMW.DE"   # BMW
```

Andere Schreibweisen werden von der Eingabeprüfung abgelehnt, zum Beispiel:

```python
"SIE"      # unvollständig – kein .DE-Suffix
"SIE.F"    # anderes Yahoo-Finance-Suffix; nicht akzeptiert
```

**Wichtig zur Börsenplatz-/Währungsannahme:** Das Projekt ist für Yahoo-Finance-XETRA-Symbole (`.DE`) und deutsche Aktien gedacht. Die Bibliothek prüft technisch, ob der Ticker auf `.DE` endet und ob Yahoo Finance Kursdaten liefert. Sie ruft jedoch keine Börsenplatz- oder Währungsmetadaten ab und verifiziert deshalb nicht eigenständig, dass ein beliebiges `.DE`-Instrument tatsächlich eine gewöhnliche deutsche Aktie ist oder in EUR notiert. Vor der Analyse muss jedes Symbol auf Yahoo Finance geprüft werden. Für einen sinnvollen Vergleich sollten alle ausgewählten Wertpapiere XETRA-Notierungen derselben Währung (hier: EUR) sein.

### Beispiele für Aktien-Ticker

Die folgenden Symbole sind Beispiele und keine vollständige oder dauerhaft garantierte Liste. Die tatsächliche Verfügbarkeit und historische Datenabdeckung muss vor der Analyse auf Yahoo Finance geprüft werden.

| Unternehmen | Yahoo-Finance-Ticker |
|---|---|
| Siemens | `SIE.DE` |
| Porsche AG | `P911.DE` |
| SAP | `SAP.DE` |
| Allianz | `ALV.DE` |
| BMW | `BMW.DE` |
| Mercedes-Benz Group | `MBG.DE` |
| Volkswagen Vorzüge | `VOW3.DE` |
| BASF | `BAS.DE` |
| Bayer | `BAYN.DE` |
| Deutsche Telekom | `DTE.DE` |
| Deutsche Bank | `DBK.DE` |
| Deutsche Börse | `DB1.DE` |
| DHL Group | `DHL.DE` |
| adidas | `ADS.DE` |
| Infineon | `IFX.DE` |
| Rheinmetall | `RHM.DE` |
| Siemens Energy | `ENR.DE` |
| RWE | `RWE.DE` |
| E.ON | `EOAN.DE` |
| Münchener Rück | `MUV2.DE` |

### `tickers` und `asset_names`

- `tickers` enthält die vollständigen Yahoo-Finance-Symbole.
- `asset_names` enthält die frei wählbaren Anzeigenamen für Tabellen und Grafiken.
- Beide Listen müssen dieselbe Anzahl an Einträgen und dieselbe Reihenfolge haben.
- `asset_names` ist optional. Wenn es weggelassen wird, verwendet die Funktion den Ticker ohne `.DE` als Anzeigenamen.

Beispiel:

```python
tickers = ["SIE.DE", "P911.DE", "SAP.DE"]
asset_names = ["Siemens", "Porsche", "SAP"]
```

Es sind mindestens zwei verschiedene Ticker erforderlich. Eine feste maximale Anzahl ist im Code nicht vorgegeben. Mit zunehmender Anzahl von Aktien steigt jedoch die Rechenzeit; siehe [Grenzen und Annahmen](#grenzen-und-annahmen).

---

## Funktion 1: `analyze_portfolio()`

Diese Funktion führt die vollständige Portfolioanalyse durch. Sie lädt die Daten, berechnet die Kennzahlen und Optimierungen, zeigt die erste Grafik und gibt die Tabelle mit möglichen CML-Kombinationen aus.

### Aufruf in `run.ipynb`

```python
analysis = analyze_portfolio(
    tickers=[
        "SIE.DE",
        "P911.DE",
        "SAP.DE",
        "ALV.DE",
        "BMW.DE",
    ],
    asset_names=[
        "Siemens",
        "Porsche",
        "SAP",
        "Allianz",
        "BMW",
    ],
    start_date="2021-01-01",
    end_date="2026-01-01",
    risk_free_rate=0.03,
)
```

In diesem Beispiel werden Daten ab dem 1. Januar 2021 bis einschließlich 31. Dezember 2025 angefordert. `end_date` ist bei Yahoo Finance **exklusiv**. Um einen gewünschten letzten Kalendertag einzuschließen, muss daher der darauffolgende Tag als `end_date` angegeben werden.

### Eingabeparameter

| Parameter | Pflicht? | Standard | Bedeutung |
|---|---:|---:|---|
| `tickers` | Ja | – | Liste vollständiger Yahoo-Finance-XETRA-Symbole, jeweils mit `.DE`. Mindestens zwei verschiedene Symbole. |
| `start_date` | Ja | – | Beginn des historischen Betrachtungszeitraums, z. B. `"2021-01-01"`. |
| `end_date` | Ja | – | Ende des Datenabrufs; exklusiv. |
| `risk_free_rate` | Ja | – | Annualisierter risikofreier Zinssatz als Dezimalzahl, z. B. `0.03` für 3 % p. a. |
| `asset_names` | Nein | `None` | Anzeigenamen in derselben Reihenfolge wie `tickers`. |
| `trading_days` | Nein | `252` | Anzahl angenommener Handelstage pro Jahr für die Annualisierung. Muss positiv sein. |
| `frontier_points` | Nein | `100` | Anzahl der berechneten Punkte auf der Efficient Frontier; mindestens 2. |
| `table_points` | Nein | `11` | Anzahl der Zeilen in der CML-Tabelle; mindestens 2. Standardmäßig 11 Punkte von 0 % bis 100 % in 10-%-Schritten. |

Alle Renditeparameter werden als Dezimalzahlen angegeben, nicht als Prozentzahlen: `0.03` bedeutet 3 %, `0.10` bedeutet 10 %.

### Was Funktion 1 ausgibt

1. **Datenübersicht:** verwendete Ticker und Namen, erster und letzter gemeinsamer Handelstag, Anzahl täglicher Renditebeobachtungen und risikofreier Zinssatz.
2. **Minimum-Variance-Portfolio (MVP):** optimierte Aktiengewichte, annualisierte Rendite, Volatilität und Varianz.
3. **Maximum-Sharpe-Portfolio:** optimierte Aktiengewichte, annualisierte Rendite, Volatilität, Varianz und Sharpe Ratio.
4. **Grafik 1:** Efficient Frontier, MVP, Maximum-Sharpe-Portfolio, Capital Market Line und risikofreier Zinssatz.
5. **CML-Tabelle:** standardmäßig 11 mögliche Aufteilungen zwischen 100 % risikofrei und 100 % Maximum-Sharpe-Portfolio.

### Aufbau der CML-Tabelle

Die Tabelle enthält:

- `Maximum Sharpe`: Anteil des Maximum-Sharpe-Portfolios am Gesamtportfolio.
- `Risikofrei`: Anteil der risikofreien Anlage.
- `Rendite`: annualisierte erwartete Rendite des Gesamtportfolios.
- `Volatilität`: annualisierte Volatilität des Gesamtportfolios.
- `Varianz`: annualisierte Portfoliovarianz.
- eine zusätzliche Spalte für jede Aktie: deren Gewicht im **Gesamtportfolio**, nicht nur innerhalb des Maximum-Sharpe-Portfolios.

Bei den standardmäßigen 11 Punkten sind die Mischungen 0 %, 10 %, 20 %, ..., 100 % Maximum Sharpe. Die risikofreie Anlage bildet jeweils den Rest zu 100 %.

### Rückgabewert von Funktion 1

`analyze_portfolio()` gibt ein Dictionary namens `analysis` zurück. Dieses wird für den Aufruf von `calculate_individual_portfolio()` benötigt.

Es enthält unter anderem:

| Schlüssel | Inhalt |
|---|---|
| `tickers`, `assets` | Yahoo-Ticker und Anzeigenamen |
| `prices` | bereinigte, adjustierte Schlusskurse auf gemeinsamen Handelstagen |
| `daily_returns` | tägliche einfache Renditen |
| `expected_returns` | annualisierte erwartete Renditen der Einzelaktien |
| `volatilities` | annualisierte Volatilitäten der Einzelaktien |
| `correlation_matrix` | Korrelationsmatrix der täglichen Renditen |
| `covariance_matrix` | annualisierte Kovarianzmatrix |
| `mvp_weights`, `mvp_return`, `mvp_volatility` | Ergebnisse des Minimum-Variance-Portfolios |
| `frontier_returns`, `frontier_volatility`, `frontier_weights` | berechnete Punkte und Gewichte der Efficient Frontier |
| `optimal_sharpe_weights`, `optimal_sharpe_return`, `optimal_sharpe_volatility`, `optimal_sharpe_variance`, `optimal_sharpe` | Ergebnisse des Maximum-Sharpe-Portfolios |
| `portfolio_table` | numerische CML-Tabelle als DataFrame |
| `figure` | Matplotlib-Figur der ersten Grafik |

---

## Berechnung unter der Haube

### 1. Kursdaten

Die Bibliothek verwendet `yfinance.download()` mit:

- `interval="1d"` – tägliche Daten
- `auto_adjust=True` – adjustierte OHLC-Kurse von Yahoo Finance
- der `Close`-Spalte – adjustierter Schlusskurs bei aktivierter automatischer Anpassung

Die Kursreihen werden nach Datum sortiert. Anschließend bleiben ausschließlich Handelstage erhalten, für die **für alle ausgewählten Aktien** ein Kurs verfügbar ist (`dropna(how="any")`). Die Renditen und Matrizen beruhen also auf demselben gemeinsamen Beobachtungszeitraum.

### 2. Tägliche Renditen

Verwendet werden einfache tägliche Renditen:

\[
r_{i,t}=\frac{P_{i,t}}{P_{i,t-1}}-1
\]

`pct_change(fill_method=None)` berechnet die Renditen ohne automatische Auffüllung fehlender Kurse.

### 3. Annualisierung

Die Funktion annualisiert standardmäßig mit 252 Handelstagen pro Jahr. Die Kennzahlen beziehen sich daher auf ein Jahr – unabhängig davon, ob der historische Schätzzeitraum beispielsweise ein oder fünf Jahre umfasst.

**Erwartete Rendite einer Aktie (arithmetisch annualisiert):**

\[
\mu_i=\overline{r_i}\cdot 252
\]

**Volatilität einer Aktie:**

\[
\sigma_i=s(r_i)\cdot\sqrt{252}
\]

Dabei ist `s` die Stichproben-Standardabweichung (`ddof=1`).

**Kovarianzmatrix:**

\[
\Sigma_{\mathrm{annual}}=\operatorname{Cov}(r_{\mathrm{daily}})\cdot 252
\]

Die Korrelationsmatrix wird aus den täglichen Renditen berechnet. Korrelationen werden nicht mit 252 multipliziert.

Die erwartete Rendite wird mit dem arithmetischen Tagesmittel annualisiert. Sie ist deshalb nicht automatisch gleich einer geometrischen Jahresrendite (CAGR) oder der tatsächlich realisierten Rendite über den gesamten historischen Zeitraum.

### 4. Portfolio-Rendite und -Risiko

Für einen Gewichtsvektor `w` gilt:

\[
E(R_p)=w^T\mu
\]

\[
\operatorname{Var}(R_p)=w^T\Sigma w
\]

\[
\sigma_p=\sqrt{w^T\Sigma w}
\]

Die Gewichte der riskanten Anlagen summieren sich auf 100 %. Es sind keine negativen Aktiengewichte erlaubt.

### 5. Minimum-Variance-Portfolio

Das MVP wird mit `scipy.optimize.minimize(method="SLSQP")` bestimmt. Minimiert wird die Portfoliovarianz unter den Nebenbedingungen:

- Summe der Aktiengewichte = 1
- jedes Aktiengewicht zwischen 0 und 1

Der risikofreie Zinssatz spielt bei der MVP-Optimierung keine Rolle.

### 6. Maximum-Sharpe-Portfolio

Die Funktion maximiert die Sharpe Ratio:

\[
SR=\frac{E(R_p)-r_f}{\sigma_p}
\]

Dabei ist `r_f` der eingegebene **annualisierte** risikofreie Zinssatz. Auch diese Optimierung verwendet SLSQP und Long-only-Gewichte zwischen 0 und 1, deren Summe 1 ist. Zur Verbesserung der numerischen Zuverlässigkeit werden mehrere Startpunkte verwendet: Gleichgewichtung, MVP und – bei bis zu 12 Aktien – zusätzlich jede einzelne 100-%-Aktienposition. Bei mehr als 12 Aktien wird statt aller Einzelaktien-Startpunkte nur die Aktie mit der höchsten geschätzten Rendite ergänzt.

### 7. Efficient Frontier

Die Bibliothek berechnet standardmäßig 100 Zielrenditen zwischen der Rendite des MVP und der höchsten geschätzten Rendite einer Einzelaktie. Für jeden Zielwert wird die Varianz minimiert, während:

- die Gewichte zusammen 1 ergeben,
- jedes Gewicht zwischen 0 und 1 liegt,
- die Zielrendite eingehalten wird.

Damit wird die obere effiziente Long-only-Grenze vom MVP bis zur renditestärksten Einzelaktie angenähert. Die Kurve ist eine numerische Approximation mit endlich vielen Punkten, keine analytisch exakte kontinuierliche Kurve.

Wenn SLSQP für einen Frontier-Punkt keine formale Konvergenz meldet, prüft der Code, ob das Ergebnis numerisch dennoch zulässig ist. Falls nicht, verwendet er eine zulässige lineare Mischung als Ersatz und gibt eine Warnung aus. Bei solchen Warnungen sollte die betreffende Kurve vorsichtig interpretiert werden.

### 8. Capital Market Line (CML)

Die CML verbindet den risikofreien Zinssatz mit dem Maximum-Sharpe-Portfolio. Ihre Steigung entspricht dessen Sharpe Ratio:

\[
E(R)=r_f+SR_{\max}\cdot\sigma
\]

Die erste Grafik zeichnet die CML als theoretische Linie über den sichtbaren Risikobereich. Sie kann dadurch grafisch über das reine 0–100-%-Mischungsintervall hinausreichen. Die CML-Tabelle und Funktion 2 beschränken die tatsächlich berechnete Mischung dagegen auf 0 % bis 100 % Maximum Sharpe, also ohne Kreditaufnahme.

---

## Funktion 2: `calculate_individual_portfolio()`

Mit dieser Funktion kann ein persönliches Zielportfolio auf der CML festgelegt werden. Das Gesamtportfolio besteht aus:

1. einem Anteil am Maximum-Sharpe-Portfolio und
2. dem verbleibenden Anteil in der risikofreien Anlage.

Die Funktion führt **keine neue Aktienoptimierung** durch. Sie skaliert die bereits in `analysis` gespeicherten Gewichte des Maximum-Sharpe-Portfolios und ergänzt die risikofreie Anlage.

### Aufruf in `run.ipynb`

Die Funktion benötigt das Ergebnis von `analyze_portfolio()`.

**Variante A: gewünschte Rendite vorgeben**

```python
individual_portfolio = calculate_individual_portfolio(
    analysis,
    target_return=0.10,
)
```

`0.10` bedeutet 10 % annualisierte Rendite.

**Variante B: gewünschte Varianz vorgeben**

```python
individual_portfolio = calculate_individual_portfolio(
    analysis,
    target_variance=0.02,
)
```

`0.02` ist eine annualisierte Varianz. Das entspricht einer Volatilität von ungefähr 14,14 % pro Jahr, denn die Volatilität ist die Quadratwurzel der Varianz.

**Variante C: Rendite und Varianz gemeinsam vorgeben**

```python
individual_portfolio = calculate_individual_portfolio(
    analysis,
    target_return=0.10,
    target_variance=0.02,
)
```

Wenn beide Ziele angegeben werden, müssen sie denselben Punkt auf der CML beschreiben. Andernfalls gibt die Funktion einen `ValueError` aus.

### Eingabeparameter

| Parameter | Pflicht? | Bedeutung |
|---|---:|---|
| `analysis` | Ja | Dictionary, das von `analyze_portfolio()` zurückgegeben wurde. |
| `target_return` | Einer von beiden | Gewünschte annualisierte Rendite als Dezimalzahl, z. B. `0.10` für 10 %. |
| `target_variance` | Einer von beiden | Gewünschte annualisierte Varianz, z. B. `0.02`. Muss nicht-negativ sein. |

Mindestens einer der beiden Zielwerte muss angegeben werden.

### Berechnung der Aufteilung

Wenn eine Zielrendite vorgegeben wird, berechnet die Funktion den Anteil am Maximum-Sharpe-Portfolio:

\[
w_{MS}=\frac{R_{Ziel}-r_f}{R_{MS}-r_f}
\]

Wenn eine Zielvarianz vorgegeben wird:

\[
w_{MS}=\frac{\sqrt{\operatorname{Var}_{Ziel}}}{\sigma_{MS}}
\]

Der Anteil der risikofreien Anlage ist:

\[
w_{RF}=1-w_{MS}
\]

Die einzelnen Aktiengewichte im Gesamtportfolio ergeben sich durch Multiplikation der Gewichte im Maximum-Sharpe-Portfolio mit `w_MS`:

\[
w_{i,gesamt}=w_{MS}\cdot w_{i,MS}
\]

### Was Funktion 2 ausgibt

Die Funktion druckt eine Ergebnisübersicht, zum Beispiel in dieser Struktur:

```text
INDIVIDUELLES PORTFOLIO
=======================
Maximum Sharpe Portfolio: 69.05%
Risikofreie Anlage: 30.95%

Zusammensetzung:
Siemens: 39.20%
Porsche: 6.15%
SAP: 23.70%

Portfoliokennzahlen:
Rendite: 10.00%
Volatilität: 18.25%
Varianz: 0.033313

Position auf der Capital Market Line:
Maximum-Sharpe-Anteil: 69.05%
Risikofreier Anteil: 30.95%
```

Die Zahlen oben illustrieren nur das Ausgabeformat; die tatsächlichen Werte hängen von Tickern, Zeitraum, Kursdaten und risikofreiem Zinssatz ab.

Zusätzlich wird eine **zweite Grafik** erzeugt. Sie zeigt erneut Efficient Frontier, MVP, Maximum-Sharpe-Portfolio, CML und risikofreien Zinssatz. Das individuelle Portfolio wird als oranges X eingezeichnet.

Die Funktion gibt außerdem ein Dictionary `individual_portfolio` zurück, unter anderem mit:

- `weight_sharpe` und `weight_risk_free`
- `target_asset_weights`
- `target_portfolio_return`
- `target_portfolio_volatility`
- `target_portfolio_variance`
- `figure`

---

## Grenzen und Annahmen

### Daten und Börsenplatz

- Die Eingabe muss aus vollständigen Yahoo-Finance-Symbolen mit `.DE` bestehen. Das Projekt ist auf XETRA-Symbole ausgerichtet.
- Die Funktion prüft das Suffix und die Verfügbarkeit von Kursdaten, aber nicht die Börsenplatz- oder Währungsmetadaten eines Symbols. Die Auswahl von XETRA-Aktien in EUR muss daher durch den Nutzer sichergestellt werden.
- Alle Aktien sollten in derselben Währung notiert sein. Bei einer Mischung unterschiedlicher Währungen wären Wechselkursdaten und eine Währungsumrechnung nötig; diese führt die Bibliothek nicht durch.
- Die Daten stammen von Yahoo Finance. Verfügbarkeit, Historie, Datenqualität und Ticker-Schreibweise liegen außerhalb der Kontrolle der Bibliothek.
- Verwendet werden adjustierte tägliche Schlusskurse. Es gibt keine Intraday-Analyse.
- Es werden nur gemeinsame Handelstage verwendet. Sobald bei einem ausgewählten Titel an einem Tag ein Kurs fehlt, wird dieser Tag für das gesamte Portfolio entfernt.

### Anzahl Aktien und Beobachtungszeitraum

- Mindestens zwei unterschiedliche Ticker sind erforderlich.
- Es gibt keine fest codierte maximale Aktienanzahl. Die Berechnung kann mit steigender Anzahl an Aktien jedoch deutlich länger dauern.
- Die Maximum-Sharpe-Optimierung verwendet bei bis zu 12 Aktien mehr Startpunkte. Bei mehr als 12 Aktien wird die Anzahl der zusätzlichen Einzelaktien-Startpunkte reduziert. Das kann die Wahrscheinlichkeit erhöhen, dass ein numerischer Optimierer ein lokales statt des global besten Ergebnisses findet.
- Nach dem Abgleich der Kurse müssen mindestens vier gemeinsame Kursbeobachtungen und mindestens drei tägliche Renditebeobachtungen verfügbar sein. Für eine aussagekräftige Schätzung sind deutlich längere Zeiträume sinnvoll.
- Der gewählte historische Zeitraum beeinflusst die geschätzten Renditen, Volatilitäten, Korrelationen, Kovarianzen und damit alle Optimierungsergebnisse.

### Annualisierung und Zinssatz

- Renditen, Volatilitäten und Varianzen werden annualisiert ausgegeben.
- Standardmäßig gilt `trading_days=252`.
- `risk_free_rate` muss als jährlicher Zinssatz und als Dezimalzahl eingegeben werden (z. B. `0.03` für 3 % p. a.).
- Der risikofreie Zinssatz wird nicht automatisch von einer Quelle geladen. Er muss vom Nutzer festgelegt werden und sollte zur Währung der Aktien (bei diesem Anwendungsfall EUR) sowie zur jährlichen Annualisierung passen.
- Die erwartete Rendite ist das arithmetische Tagesmittel multipliziert mit 252; sie ist keine Prognose und keine geometrische CAGR.
- Die Varianz wird in annualisierten Varianzeinheiten ausgegeben. Sie ist nicht selbst ein Prozentwert. Die Volatilität ist die Quadratwurzel der Varianz.

### Optimierungsmodell

- Die riskanten Anlagen sind Long-only: keine Aktie darf negativ gewichtet werden.
- Die Aktiengewichte im MVP und Maximum-Sharpe-Portfolio summieren sich zu 100 %.
- Es werden keine Leerverkäufe, Kreditaufnahme, Hebelung oder Short-Positionen modelliert.
- Funktion 2 beschränkt den Anteil am Maximum-Sharpe-Portfolio auf 0–100 %. Zielwerte außerhalb dieses Bereichs werden abgelehnt.
- Bei gleichzeitiger Eingabe von Zielrendite und Zielvarianz müssen beide Werte auf derselben CML liegen. Das wird mit einer numerischen Toleranz geprüft.
- SLSQP ist ein numerisches Optimierungsverfahren. Es gibt keine mathematische Garantie, dass bei jeder Datenkonstellation das globale Optimum gefunden wird. Warnungen oder Optimierungsfehler sollten geprüft werden.
- Die Efficient Frontier wird durch eine endliche Zahl von Zielrenditen angenähert. Ihre Form hängt unter anderem von `frontier_points` ab.

### Was nicht berücksichtigt wird

Die Bibliothek modelliert keine Transaktionskosten, Steuern, Geld-Brief-Spannen, Slippage, Mindesthandelsgrößen, Liquiditätsrestriktionen, Kauf-/Verkaufskosten, Rebalancing-Kosten oder individuellen Anlagebeschränkungen. Sie berücksichtigt auch keine Prognosemodelle für zukünftige Renditen. Historische Kennzahlen sind keine Garantie für zukünftige Ergebnisse.

---

## Typische Fehler

| Fehlermeldung / Problem | Ursache und Lösung |
|---|---|
| `... ist kein vollständiger XETRA-Ticker` | Vollständigen Yahoo-Code mit `.DE` eingeben, z. B. `SIE.DE`. Die Bibliothek ergänzt das Suffix nicht selbst. |
| `Bitte mindestens zwei verschiedene Aktien angeben` | Mindestens zwei unterschiedliche Ticker übergeben. |
| `Doppelte Ticker sind nicht erlaubt` | Jeden Ticker nur einmal eintragen. |
| `Keine historischen Kursdaten ...` | Ticker auf Yahoo Finance prüfen, Schreibweise kontrollieren und Datenverfügbarkeit für den Zeitraum sicherstellen. |
| Nach dem Abgleich bleiben zu wenige Beobachtungen | Zeitraum verlängern oder Aktien mit unzureichender gemeinsamer Historie entfernen. |
| `asset_names muss ... genau einen Namen enthalten` | Für jeden Ticker genau einen Anzeigenamen in derselben Reihenfolge angeben. |
| `target_return oder target_variance angeben` | Mindestens einen Zielwert in Funktion 2 setzen. |
| Zielrendite und Zielvarianz passen nicht zusammen | Die beiden Eingaben liegen nicht auf derselben Capital Market Line. Einen Zielwert korrigieren oder nur einen Zielwert vorgeben. |
| Zielportfolio liegt außerhalb der CML | Zielrendite oder Zielvarianz erfordert mehr als 100 % im Maximum-Sharpe-Portfolio oder einen negativen Anteil. Funktion 2 erlaubt keine Kreditaufnahme. |
| Optimierungsfehler / Warnung | Daten, Beobachtungszeitraum, Kovarianzmatrix und ausgegebene Warnung prüfen. Numerische Optimierung kann bei problematischen Daten scheitern. |

---

## Reproduzierbarkeit und Interpretation

Für reproduzierbare Vergleiche sollten dieselben Ticker, derselbe historische Zeitraum, derselbe Annualisierungsfaktor und derselbe risikofreie Zinssatz verwendet werden. Yahoo-Finance-Daten können sich rückwirkend ändern oder zeitweise nicht verfügbar sein; deshalb können spätere Ausführungen geringfügig andere Ergebnisse liefern.

Die Bibliothek dient der quantitativen Analyse und dem Lernen der Markowitz-Portfoliotheorie. Sie ist keine Anlageberatung.
