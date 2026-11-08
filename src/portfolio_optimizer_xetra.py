"""Portfolio analysis for Yahoo Finance XETRA (.DE) tickers.

Public API
----------
analyze_portfolio(...)
    Downloads prices, estimates annualized returns/covariance, calculates the
    minimum-variance portfolio, efficient frontier and maximum-Sharpe portfolio,
    plots the efficient frontier + capital market line, and displays a CML table.

calculate_individual_portfolio(...)
    Calculates a risk-free / maximum-Sharpe mix for a target return and/or
    variance, prints the resulting allocation, and plots it on the same frontier.

All prices are requested using Yahoo Finance XETRA symbols (.DE), normally quoted
in EUR for the German shares this module targets. All returns, volatilities and
variances are annualized. The model is long-only
for the risky assets (no short selling). The individual CML mix is unlevered:
0% to 100% in the maximum-Sharpe portfolio, with the remainder in the risk-free
asset.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Union
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.optimize import minimize

try:
    from IPython.display import display as _ipython_display
except ImportError:  # Allows module use outside a Jupyter environment.
    _ipython_display = None


__all__ = ["analyze_portfolio", "calculate_individual_portfolio"]


def _normalize_xetra_tickers(tickers: Sequence[str]) -> list[str]:
    """Validate explicit Yahoo Finance XETRA symbols; never add a suffix."""
    if isinstance(tickers, str):
        raise TypeError(
            "tickers muss eine Liste vollständiger XETRA-Symbole sein, "
            "z. B. ['SIE.DE', 'P911.DE', 'SAP.DE']."
        )

    validated: list[str] = []
    for raw_ticker in tickers:
        if not isinstance(raw_ticker, str) or not raw_ticker.strip():
            raise ValueError(f"Ungültiger Ticker: {raw_ticker!r}")

        ticker = raw_ticker.strip().upper()
        if not ticker.endswith(".DE"):
            raise ValueError(
                f"{ticker} ist kein vollständiger XETRA-Ticker. "
                "Bitte den Yahoo-Finance-Code einschließlich .DE angeben, "
                "z. B. 'SIE.DE', 'P911.DE' oder 'SAP.DE'. "
                "Andere Börsen-Suffixe wie .F werden nicht akzeptiert."
            )
        validated.append(ticker)

    if len(validated) < 2:
        raise ValueError("Bitte mindestens zwei verschiedene Aktien angeben.")
    if len(set(validated)) != len(validated):
        raise ValueError("Doppelte Ticker sind nicht erlaubt.")

    return validated


def _extract_close_prices(data: pd.DataFrame, tickers: Sequence[str]) -> pd.DataFrame:
    """Extract adjusted Close prices across yfinance column-layout variants."""
    if data is None or data.empty:
        raise ValueError("Yahoo Finance hat keine Kursdaten zurückgegeben.")

    if isinstance(data.columns, pd.MultiIndex):
        level_0 = data.columns.get_level_values(0)
        level_1 = data.columns.get_level_values(1)

        if "Close" in level_0:
            close = data.xs("Close", axis=1, level=0)
        elif "Close" in level_1:
            close = data.xs("Close", axis=1, level=1)
        else:
            raise ValueError(
                "In den Yahoo-Finance-Daten wurde keine Close-Spalte gefunden."
            )
    else:
        if "Close" not in data.columns:
            raise ValueError(
                "In den Yahoo-Finance-Daten wurde keine Close-Spalte gefunden."
            )
        close = data["Close"]

    if isinstance(close, pd.Series):
        if len(tickers) != 1:
            raise ValueError("Unerwartetes Datenformat bei mehreren Tickern.")
        close = close.to_frame(name=tickers[0])

    missing = [
        ticker
        for ticker in tickers
        if ticker not in close.columns or close[ticker].notna().sum() == 0
    ]
    if missing:
        raise ValueError(
            "Keine historischen Kursdaten für folgende Yahoo-Finance-Ticker: "
            f"{missing}. Bitte die Symbole auf Yahoo Finance prüfen."
        )

    prices = close.loc[:, list(tickers)].copy()
    prices = prices.apply(pd.to_numeric, errors="coerce")
    prices = prices.sort_index().dropna(how="any")

    if len(prices) < 4:
        raise ValueError(
            "Nach dem Abgleich gemeinsamer Handelstage bleiben weniger als "
            "vier Kursbeobachtungen übrig. Prüfe Zeitraum und Ticker."
        )

    return prices


def _portfolio_variance(weights: np.ndarray, covariance: np.ndarray) -> float:
    return float(weights @ covariance @ weights)


def _portfolio_volatility(weights: np.ndarray, covariance: np.ndarray) -> float:
    variance = _portfolio_variance(weights, covariance)
    return float(np.sqrt(max(variance, 0.0)))


def _portfolio_return(weights: np.ndarray, expected_returns: np.ndarray) -> float:
    return float(weights @ expected_returns)


def _optimize_minimum_variance(
    expected_returns: np.ndarray,
    covariance: np.ndarray,
) -> np.ndarray:
    n_assets = len(expected_returns)
    bounds = tuple((0.0, 1.0) for _ in range(n_assets))
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    initial = np.full(n_assets, 1.0 / n_assets)

    result = minimize(
        _portfolio_variance,
        initial,
        args=(covariance,),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 2000, "ftol": 1e-12},
    )

    if not result.success:
        raise RuntimeError(
            "Minimum-Variance-Optimierung fehlgeschlagen: " + result.message
        )

    weights = np.clip(np.asarray(result.x, dtype=float), 0.0, 1.0)
    weights /= weights.sum()
    return weights


def _optimize_maximum_sharpe(
    expected_returns: np.ndarray,
    covariance: np.ndarray,
    risk_free_rate: float,
    mvp_weights: np.ndarray,
) -> np.ndarray:
    n_assets = len(expected_returns)
    bounds = tuple((0.0, 1.0) for _ in range(n_assets))
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

    def negative_sharpe(weights: np.ndarray) -> float:
        volatility = _portfolio_volatility(weights, covariance)
        if volatility <= 1e-14:
            return 1e12
        return -(
            _portfolio_return(weights, expected_returns) - risk_free_rate
        ) / volatility

    starts = [np.full(n_assets, 1.0 / n_assets), mvp_weights]

    # Multi-start improves reliability for the nonlinear Sharpe objective.
    if n_assets <= 12:
        starts.extend(np.eye(n_assets))
    else:
        starts.append(np.eye(n_assets)[int(np.argmax(expected_returns))])

    candidates: list[tuple[float, np.ndarray]] = []
    messages: list[str] = []

    for start in starts:
        result = minimize(
            negative_sharpe,
            start,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 2000, "ftol": 1e-12},
        )
        if not result.success:
            messages.append(result.message)

        candidate = np.asarray(result.x, dtype=float)
        if (
            candidate.shape == (n_assets,)
            and np.all(np.isfinite(candidate))
            and np.all(candidate >= -1e-6)
            and np.all(candidate <= 1.0 + 1e-6)
            and abs(float(candidate.sum()) - 1.0) <= 1e-5
        ):
            candidate = np.clip(candidate, 0.0, 1.0)
            candidate /= candidate.sum()
            score = -negative_sharpe(candidate)
            if np.isfinite(score):
                candidates.append((score, candidate))

    if not candidates:
        detail = messages[-1] if messages else "Keine gültige Lösung gefunden."
        raise RuntimeError("Maximum-Sharpe-Optimierung fehlgeschlagen: " + detail)

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _calculate_efficient_frontier(
    expected_returns: np.ndarray,
    covariance: np.ndarray,
    mvp_weights: np.ndarray,
    mvp_return: float,
    num_points: int,
) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    """Calculate the upper (efficient) long-only frontier from the MVP upward."""
    if num_points < 2:
        raise ValueError("frontier_points muss mindestens 2 sein.")

    max_asset_return = float(np.max(expected_returns))
    if max_asset_return < mvp_return - 1e-8:
        raise RuntimeError("Die Rendite des MVP liegt über der höchsten Einzelrendite.")

    target_returns = np.linspace(mvp_return, max_asset_return, num_points)
    max_return_index = int(np.argmax(expected_returns))
    max_return_weights = np.zeros(len(expected_returns), dtype=float)
    max_return_weights[max_return_index] = 1.0

    frontier_volatility: list[float] = []
    frontier_returns: list[float] = []
    frontier_weights: list[np.ndarray] = []

    for target in target_returns:
        if np.isclose(target, mvp_return, atol=1e-11, rtol=1e-9):
            weights = mvp_weights.copy()
        elif np.isclose(target, max_asset_return, atol=1e-11, rtol=1e-9):
            weights = max_return_weights.copy()
        else:
            # A convex blend of the MVP and the best-returning asset is a
            # feasible starting point that already satisfies the target return.
            span = max_asset_return - mvp_return
            alpha = (target - mvp_return) / span if span > 0 else 0.0
            initial = (1.0 - alpha) * mvp_weights + alpha * max_return_weights

            bounds = tuple((0.0, 1.0) for _ in range(len(expected_returns)))
            constraints = [
                {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
                {
                    "type": "eq",
                    "fun": lambda w, t=float(target): float(w @ expected_returns - t),
                },
            ]

            result = minimize(
                _portfolio_variance,
                initial,
                args=(covariance,),
                method="SLSQP",
                bounds=bounds,
                constraints=constraints,
                options={"maxiter": 2000, "ftol": 1e-12},
            )

            candidate = np.asarray(result.x, dtype=float)
            is_feasible = (
                candidate.shape == (len(expected_returns),)
                and np.all(np.isfinite(candidate))
                and np.all(candidate >= -1e-5)
                and np.all(candidate <= 1.0 + 1e-5)
                and abs(float(candidate.sum()) - 1.0) <= 1e-5
                and abs(_portfolio_return(candidate, expected_returns) - target) <= 1e-5
            )

            if result.success and is_feasible:
                weights = np.clip(candidate, 0.0, 1.0)
                weights /= weights.sum()
            elif is_feasible:
                # Keep a numerically feasible point, but warn that SLSQP did
                # not report formal convergence for this target.
                weights = np.clip(candidate, 0.0, 1.0)
                weights /= weights.sum()
                warnings.warn(
                    f"Efficient-Frontier-Punkt bei {target:.4%}: "
                    f"SLSQP meldete '{result.message}'.",
                    RuntimeWarning,
                )
            else:
                # The feasible starting point is preferable to silently
                # dropping the target return from the displayed curve.
                weights = initial
                warnings.warn(
                    f"Efficient-Frontier-Punkt bei {target:.4%} konnte nicht "
                    "vollständig optimiert werden; Startportfolio wird verwendet.",
                    RuntimeWarning,
                )

        frontier_returns.append(_portfolio_return(weights, expected_returns))
        frontier_volatility.append(_portfolio_volatility(weights, covariance))
        frontier_weights.append(weights.copy())

    return (
        np.asarray(frontier_volatility, dtype=float),
        np.asarray(frontier_returns, dtype=float),
        frontier_weights,
    )


def _make_cml_table(
    assets: Sequence[str],
    optimal_sharpe_weights: np.ndarray,
    optimal_sharpe_return: float,
    optimal_sharpe_volatility: float,
    risk_free_rate: float,
    num_points: int,
) -> pd.DataFrame:
    if num_points < 2:
        raise ValueError("table_points muss mindestens 2 sein.")

    sharpe_mix = np.linspace(0.0, 1.0, num_points)
    risk_free_mix = 1.0 - sharpe_mix
    returns = risk_free_rate + sharpe_mix * (optimal_sharpe_return - risk_free_rate)
    volatility = sharpe_mix * optimal_sharpe_volatility

    table = pd.DataFrame(
        {
            "Maximum Sharpe": sharpe_mix,
            "Risikofrei": risk_free_mix,
            "Rendite": returns,
            "Volatilität": volatility,
            "Varianz": volatility**2,
        }
    )

    for i, asset in enumerate(assets):
        table[asset] = sharpe_mix * optimal_sharpe_weights[i]

    return table


def _display_cml_table(table: pd.DataFrame, assets: Sequence[str]) -> None:
    """Display formatted strings; avoids pandas Styler/Jinja2 dependency."""
    formatted = table.copy()
    percent_columns = [
        "Maximum Sharpe",
        "Risikofrei",
        "Rendite",
        "Volatilität",
        *assets,
    ]
    for column in percent_columns:
        formatted[column] = formatted[column].map(lambda value: f"{value:.2%}")
    formatted["Varianz"] = formatted["Varianz"].map(lambda value: f"{value:.6f}")

    if _ipython_display is not None:
        _ipython_display(formatted)
    else:
        print(formatted.to_string(index=False))


def _plot_frontier_and_cml(
    analysis: Dict[str, Any],
    individual: Optional[Dict[str, Any]] = None,
) -> Any:
    frontier_volatility = analysis["frontier_volatility"]
    frontier_returns = analysis["frontier_returns"]
    mvp_volatility = analysis["mvp_volatility"]
    mvp_return = analysis["mvp_return"]
    optimal_sharpe_volatility = analysis["optimal_sharpe_volatility"]
    optimal_sharpe_return = analysis["optimal_sharpe_return"]
    optimal_sharpe = analysis["optimal_sharpe"]
    risk_free_rate = analysis["risk_free_rate"]

    fig, ax = plt.subplots(figsize=(12, 8))
    ax.plot(
        frontier_volatility,
        frontier_returns,
        linewidth=2.5,
        label="Efficient Frontier",
    )
    ax.scatter(
        mvp_volatility,
        mvp_return,
        color="red",
        marker="o",
        s=130,
        zorder=5,
        label="Minimum Variance Portfolio",
    )
    ax.scatter(
        optimal_sharpe_volatility,
        optimal_sharpe_return,
        color="green",
        marker="*",
        s=250,
        zorder=6,
        label="Maximum Sharpe Portfolio",
    )

    # Matches the plot range in the user's notebook. The line is theoretical;
    # the table and target function restrict the unlevered mix to 0–100%.
    max_volatility = max(
        float(np.max(frontier_volatility)),
        optimal_sharpe_volatility,
    ) * 1.1
    cml_volatility = np.linspace(0.0, max_volatility, 200)
    cml_returns = risk_free_rate + optimal_sharpe * cml_volatility
    ax.plot(
        cml_volatility,
        cml_returns,
        color="blue",
        linestyle="--",
        linewidth=2,
        label="Capital Market Line",
    )
    ax.scatter(
        0.0,
        risk_free_rate,
        color="blue",
        marker="D",
        s=80,
        zorder=7,
        label="Risk-Free Rate",
    )

    if individual is not None:
        x_value = individual["target_portfolio_volatility"]
        y_value = individual["target_portfolio_return"]
        ax.scatter(
            x_value,
            y_value,
            color="orange",
            marker="X",
            s=220,
            edgecolors="black",
            linewidths=1,
            zorder=10,
            label="Individuelles Portfolio",
        )
        ax.annotate(
            "Dein Portfolio\n"
            f"Rendite: {y_value:.2%}\n"
            f"Risiko: {x_value:.2%}",
            (x_value, y_value),
            xytext=(12, 15),
            textcoords="offset points",
            fontsize=9,
            bbox={"boxstyle": "round,pad=0.4", "fc": "white", "alpha": 0.8},
        )

    ax.set_xlabel("Volatilität (Risiko)", fontsize=12)
    ax.set_ylabel("Erwartete Rendite", fontsize=12)
    ax.set_title("Efficient Frontier und Capital Market Line", fontsize=15)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)
    ax.set_xlim(left=0)
    fig.tight_layout()
    plt.show()
    return fig


def analyze_portfolio(
    tickers: Sequence[str],
    start_date: Union[str, pd.Timestamp],
    end_date: Union[str, pd.Timestamp],
    risk_free_rate: float,
    *,
    asset_names: Optional[Sequence[str]] = None,
    trading_days: int = 252,
    frontier_points: int = 100,
    table_points: int = 11,
) -> Dict[str, Any]:
    """Analyze XETRA-listed shares and show the frontier, CML and CML table.

    Parameters
    ----------
    tickers:
        Complete Yahoo Finance XETRA symbols, including the .DE suffix.
        No suffix is added automatically. Example: ["SIE.DE", "P911.DE", "SAP.DE"].
    start_date, end_date:
        Historical period in YYYY-MM-DD format. Yahoo Finance treats end_date
        as exclusive, so use the following calendar day to include the last day.
    risk_free_rate:
        Annual risk-free return as decimal, e.g. 0.03 for 3 percent.
    asset_names:
        Optional display names in the same order as tickers, e.g.
        ["Siemens", "Porsche", "SAP"]. Defaults to ticker codes without the .DE suffix.
    trading_days:
        Annualization factor. Default 252 trading days per year.
    frontier_points:
        Number of efficient-frontier points. Default 100.
    table_points:
        Number of CML allocation rows. Default 11 (0%, 10%, ..., 100%).

    Returns
    -------
    dict
        Analysis data to pass to calculate_individual_portfolio().
    """
    symbols = _normalize_xetra_tickers(tickers)

    if not np.isfinite(risk_free_rate):
        raise ValueError("risk_free_rate muss eine endliche Zahl sein.")
    if trading_days <= 0:
        raise ValueError("trading_days muss positiv sein.")
    if frontier_points < 2 or table_points < 2:
        raise ValueError("frontier_points und table_points müssen mindestens 2 sein.")

    if asset_names is None:
        names = [symbol[:-3] for symbol in symbols]
    else:
        names = [str(name).strip() for name in asset_names]
        if len(names) != len(symbols) or any(not name for name in names):
            raise ValueError("asset_names muss für jeden Ticker genau einen Namen enthalten.")

    print("Lade historische Kursdaten von Yahoo Finance ...")
    data = yf.download(
        tickers=symbols,
        start=start_date,
        end=end_date,
        interval="1d",
        auto_adjust=True,
        group_by="column",
        multi_level_index=True,
        progress=False,
        threads=True,
    )
    prices = _extract_close_prices(data, symbols)
    prices.columns = names

    daily_returns = prices.pct_change(fill_method=None).dropna(how="any")
    if len(daily_returns) < 3:
        raise ValueError(
            "Zu wenige gemeinsame tägliche Renditebeobachtungen. "
            "Vergrößere den Zeitraum oder prüfe die Ticker."
        )

    # Same annualization approach as in the submitted notebook.
    expected_returns = daily_returns.mean().to_numpy(dtype=float) * trading_days
    volatilities = daily_returns.std(ddof=1).to_numpy(dtype=float) * np.sqrt(trading_days)
    correlation_matrix = daily_returns.corr().to_numpy(dtype=float)
    covariance_matrix = daily_returns.cov().to_numpy(dtype=float) * trading_days

    if not (
        np.all(np.isfinite(expected_returns))
        and np.all(np.isfinite(covariance_matrix))
    ):
        raise ValueError("Rendite- oder Kovarianzdaten enthalten ungültige Werte.")

    mvp_weights = _optimize_minimum_variance(expected_returns, covariance_matrix)
    mvp_return = _portfolio_return(mvp_weights, expected_returns)
    mvp_volatility = _portfolio_volatility(mvp_weights, covariance_matrix)

    optimal_sharpe_weights = _optimize_maximum_sharpe(
        expected_returns,
        covariance_matrix,
        float(risk_free_rate),
        mvp_weights,
    )
    optimal_sharpe_return = _portfolio_return(
        optimal_sharpe_weights, expected_returns
    )
    optimal_sharpe_volatility = _portfolio_volatility(
        optimal_sharpe_weights, covariance_matrix
    )
    if optimal_sharpe_volatility <= 1e-14:
        raise ValueError("Das Maximum-Sharpe-Portfolio hat keine positive Volatilität.")
    optimal_sharpe = (
        optimal_sharpe_return - float(risk_free_rate)
    ) / optimal_sharpe_volatility

    frontier_volatility, frontier_returns, frontier_weights = (
        _calculate_efficient_frontier(
            expected_returns,
            covariance_matrix,
            mvp_weights,
            mvp_return,
            frontier_points,
        )
    )

    portfolio_table = _make_cml_table(
        names,
        optimal_sharpe_weights,
        optimal_sharpe_return,
        optimal_sharpe_volatility,
        float(risk_free_rate),
        table_points,
    )

    print("\nPORTFOLIOANALYSE")
    print("================")
    print("Yahoo-Finance-Ticker:", symbols)
    print("Verwendete Aktien:", names)
    print("Erster gemeinsamer Handelstag:", prices.index.min().date())
    print("Letzter gemeinsamer Handelstag:", prices.index.max().date())
    print("Anzahl täglicher Renditebeobachtungen:", len(daily_returns))
    print(f"Risikofreier Zinssatz: {risk_free_rate:.2%}")

    print("\nMINIMUM VARIANCE PORTFOLIO")
    print("--------------------------")
    for name, weight in zip(names, mvp_weights):
        print(f"{name}: {weight:.2%}")
    print(f"Rendite: {mvp_return:.2%}")
    print(f"Volatilität: {mvp_volatility:.2%}")
    print(f"Varianz: {mvp_volatility**2:.6f}")

    print("\nMAXIMUM SHARPE PORTFOLIO")
    print("------------------------")
    for name, weight in zip(names, optimal_sharpe_weights):
        print(f"{name}: {weight:.2%}")
    print(f"Rendite: {optimal_sharpe_return:.2%}")
    print(f"Volatilität: {optimal_sharpe_volatility:.2%}")
    print(f"Varianz: {optimal_sharpe_volatility**2:.6f}")
    print(f"Sharpe Ratio: {optimal_sharpe:.3f}")

    analysis: Dict[str, Any] = {
        "tickers": symbols,
        "assets": names,
        "start_date": start_date,
        "end_date": end_date,
        "risk_free_rate": float(risk_free_rate),
        "trading_days": int(trading_days),
        "prices": prices,
        "daily_returns": daily_returns,
        "expected_returns": expected_returns,
        "volatilities": volatilities,
        "correlation_matrix": correlation_matrix,
        "covariance_matrix": covariance_matrix,
        "mvp_weights": mvp_weights,
        "mvp_return": mvp_return,
        "mvp_volatility": mvp_volatility,
        "frontier_returns": frontier_returns,
        "frontier_volatility": frontier_volatility,
        "frontier_weights": frontier_weights,
        "optimal_sharpe_weights": optimal_sharpe_weights,
        "optimal_sharpe_return": optimal_sharpe_return,
        "optimal_sharpe_volatility": optimal_sharpe_volatility,
        "optimal_sharpe_variance": optimal_sharpe_volatility**2,
        "optimal_sharpe": optimal_sharpe,
        "portfolio_table": portfolio_table,
    }

    analysis["figure"] = _plot_frontier_and_cml(analysis)

    print("\nMÖGLICHE KOMBINATIONEN AUF DER CAPITAL MARKET LINE")
    print("--------------------------------------------------")
    _display_cml_table(portfolio_table, names)

    return analysis


def calculate_individual_portfolio(
    analysis: Dict[str, Any],
    *,
    target_return: Optional[float] = None,
    target_variance: Optional[float] = None,
) -> Dict[str, Any]:
    """Calculate a target mix of the maximum-Sharpe portfolio and risk-free asset.

    Specify target_return (annual decimal), target_variance (annual variance),
    or both. If both are supplied, they must describe the same point on the CML.
    The mix is unlevered: maximum-Sharpe allocation must lie between 0 and 100%.
    Displays the allocation and a second frontier/CML figure with the target marked.
    """
    if target_return is None and target_variance is None:
        raise ValueError("Bitte target_return oder target_variance angeben.")

    required_keys = {
        "assets",
        "risk_free_rate",
        "optimal_sharpe_weights",
        "optimal_sharpe_return",
        "optimal_sharpe_volatility",
        "optimal_sharpe",
        "frontier_volatility",
        "frontier_returns",
        "mvp_volatility",
        "mvp_return",
    }
    missing_keys = required_keys.difference(analysis)
    if missing_keys:
        raise ValueError(
            "analysis ist kein Ergebnis von analyze_portfolio(); fehlend: "
            f"{sorted(missing_keys)}"
        )

    risk_free_rate = float(analysis["risk_free_rate"])
    tangency_return = float(analysis["optimal_sharpe_return"])
    tangency_volatility = float(analysis["optimal_sharpe_volatility"])

    if tangency_volatility <= 1e-14:
        raise ValueError("Das Maximum-Sharpe-Portfolio hat keine positive Volatilität.")
    if np.isclose(tangency_return, risk_free_rate):
        raise ValueError(
            "Die Rendite des Maximum-Sharpe-Portfolios entspricht dem risikofreien Zinssatz."
        )

    weight_from_return: Optional[float] = None
    weight_from_variance: Optional[float] = None

    if target_return is not None:
        if not np.isfinite(target_return):
            raise ValueError("target_return muss eine endliche Zahl sein.")
        weight_from_return = (
            float(target_return) - risk_free_rate
        ) / (tangency_return - risk_free_rate)

    if target_variance is not None:
        if not np.isfinite(target_variance) or target_variance < 0:
            raise ValueError("target_variance muss eine nicht-negative endliche Zahl sein.")
        weight_from_variance = np.sqrt(float(target_variance)) / tangency_volatility

    if weight_from_return is not None and weight_from_variance is not None:
        if not np.isclose(
            weight_from_return,
            weight_from_variance,
            rtol=1e-4,
            atol=1e-6,
        ):
            raise ValueError(
                "Zielrendite und Zielvarianz passen nicht zusammen. "
                "Beide Werte liegen nicht auf derselben Capital Market Line."
            )
        weight_sharpe = weight_from_return
    elif weight_from_return is not None:
        weight_sharpe = weight_from_return
    else:
        assert weight_from_variance is not None
        weight_sharpe = weight_from_variance

    tolerance = 1e-8
    if weight_sharpe < -tolerance or weight_sharpe > 1.0 + tolerance:
        raise ValueError(
            "Das gewünschte Portfolio liegt außerhalb des unverschuldeten Bereichs "
            "der Capital Market Line (0 % bis 100 % Maximum Sharpe)."
        )

    weight_sharpe = float(np.clip(weight_sharpe, 0.0, 1.0))
    weight_risk_free = 1.0 - weight_sharpe

    target_portfolio_return = (
        risk_free_rate
        + weight_sharpe * (tangency_return - risk_free_rate)
    )
    target_portfolio_volatility = weight_sharpe * tangency_volatility
    target_portfolio_variance = target_portfolio_volatility**2
    target_asset_weights = (
        weight_sharpe * np.asarray(analysis["optimal_sharpe_weights"], dtype=float)
    )

    individual: Dict[str, Any] = {
        "weight_sharpe": weight_sharpe,
        "weight_risk_free": weight_risk_free,
        "target_asset_weights": target_asset_weights,
        "target_portfolio_return": target_portfolio_return,
        "target_portfolio_volatility": target_portfolio_volatility,
        "target_portfolio_variance": target_portfolio_variance,
        "target_return_input": target_return,
        "target_variance_input": target_variance,
    }

    print("INDIVIDUELLES PORTFOLIO")
    print("=======================")
    print(f"Maximum Sharpe Portfolio: {weight_sharpe:.2%}")
    print(f"Risikofreie Anlage: {weight_risk_free:.2%}")
    print("\nZusammensetzung:")

    for asset, weight in zip(analysis["assets"], target_asset_weights):
        print(f"{asset}: {weight:.2%}")

    print("\nPortfoliokennzahlen:")
    print(f"Rendite: {target_portfolio_return:.2%}")
    print(f"Volatilität: {target_portfolio_volatility:.2%}")
    print(f"Varianz: {target_portfolio_variance:.6f}")

    print("\nPosition auf der Capital Market Line:")
    print(f"Maximum-Sharpe-Anteil: {weight_sharpe:.2%}")
    print(f"Risikofreier Anteil: {weight_risk_free:.2%}")

    individual["figure"] = _plot_frontier_and_cml(analysis, individual)
    return individual
