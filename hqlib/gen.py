"""Seeded synthetic market generators (all parameters hand-written; no third-party data).

Every function takes an explicit numpy Generator so a (task, seed) pair fully determines the
output. Stylised facts we reproduce on purpose: fat tails (Student-t innovations), volatility
clustering (GARCH(1,1)-like recursion), regime drifts, and funding that co-moves with trend.
"""
import numpy as np
import pandas as pd


def garch_returns(rng, n, daily_vol=0.035, nu=4.0, alpha=0.08, beta=0.90, drift=0.0):
    """Fat-tailed, volatility-clustered log returns with unconditional vol ~= daily_vol."""
    omega = daily_vol ** 2 * (1 - alpha - beta)
    t = rng.standard_t(nu, size=n) / np.sqrt(nu / (nu - 2))
    r = np.empty(n)
    var = daily_vol ** 2
    for i in range(n):
        r[i] = np.sqrt(var) * t[i]
        var = omega + alpha * r[i] ** 2 + beta * var
    return r + drift


def ohlc_from_close(rng, close, intrabar_vol):
    """Build plausible open/high/low around a close path (daily bars)."""
    n = len(close)
    prev = np.concatenate([[close[0]], close[:-1]])
    open_ = prev * np.exp(rng.normal(0, intrabar_vol * 0.15, n))
    hi_ext = np.abs(rng.normal(0, intrabar_vol * 0.5, n))
    lo_ext = np.abs(rng.normal(0, intrabar_vol * 0.5, n))
    high = np.maximum(open_, close) * np.exp(hi_ext)
    low = np.minimum(open_, close) * np.exp(-lo_ext)
    return open_, high, low


def daily_dates(n, start="2020-01-01"):
    return pd.date_range(start, periods=n, freq="D")


def substep_path(rng, n_steps, step_vol, start_price, vol_regime_len=None):
    """Fine-grained log-price path with slowly varying volatility; returns prices."""
    if vol_regime_len:
        n_reg = int(np.ceil(n_steps / vol_regime_len))
        regime = np.exp(rng.normal(0, 0.35, n_reg))
        vols = np.repeat(regime, vol_regime_len)[:n_steps] * step_vol
    else:
        vols = np.full(n_steps, step_vol)
    steps = rng.standard_t(5, size=n_steps) / np.sqrt(5 / 3) * vols
    return start_price * np.exp(np.cumsum(steps))


def aggregate_ohlc(prices, group):
    """Aggregate a price path into OHLC bars of `group` consecutive samples."""
    n = len(prices) // group
    p = prices[: n * group].reshape(n, group)
    return p[:, 0], p.max(axis=1), p.min(axis=1), p[:, -1]
