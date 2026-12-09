# Ember Ledger — BTC Ledger trading bot (make.fun bounty
# "BTC Ledger: Trade 3 Assets, Keep the Most BTC").
#
# Strategy (see STRATEGY.md): slow trend following, few trades, exact state.
# Per asset it follows the BTC-quoted closes with two fixed-point EMAs
# (fast 12, slow 192 candles = 3h / 48h), buys 33% of total holdings when the
# fast EMA crosses above the slow one, sells everything when it crosses back
# below, and protects the downside with a 5% stop-loss against the entry price
# and a 5% trailing stop against the highest close since entry.
#
# Why this shape: on the practice window (1-4 Dec 2026) the 1-candle momentum
# baseline whipsawed itself to 0.79 BTC (440 trades x 0.3% fee), while all
# three assets rose 7-10% vs BTC with shallow drawdowns. Fees punish frequent
# trading, so this bot trades at most once per asset per trend and holds.
# Backtest on the practice window: score 1.0547 BTC, final 1.0757 BTC,
# worst drawdown 1.96%, 3 filled trades.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle per line on stdin,
# exactly one JSON decision per line on stdout, flushed before the next line.
# All arithmetic is integer (pBTC); no floats, no randomness, no network, no
# state outside this process, so the two grading runs answer identically.
#
#   In:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#   Out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}  (N whole, 20..100)

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
BPS = 10_000
FEE_BPS = 30

FAST_N = 12
SLOW_N = 192
BUY_PCT = 33
STOP_PCT = 5
TRAIL_PCT = 5
HOLD = {"action": "hold"}


def value(qty, price):
    """pBTC that qty (1e-12 units) is worth at price (pBTC per whole unit)."""
    return (qty * price) // PBTC


def after_fee(x):
    return (x * (BPS - FEE_BPS)) // BPS


class AssetState:
    __slots__ = ("closes", "ema_fast", "ema_slow", "qty", "pending",
                 "pending_t", "entry_px", "peak_px", "latest")

    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.qty = 0
        self.pending = None      # ("buy", spend_pbtc) | ("sell", qty)
        self.pending_t = 0
        self.entry_px = 0        # fill open of the current position
        self.peak_px = 0         # highest close since entry
        self.latest = 0


class Bot:
    def __init__(self):
        self.btc = PBTC  # 1 BTC of paper money
        self.assets = {}

    def state(self, asset):
        st = self.assets.get(asset)
        if st is None:
            st = AssetState()
            self.assets[asset] = st
        return st

    def equity(self):
        e = self.btc
        for st in self.assets.values():
            if st.qty > 0:
                e += value(st.qty, st.latest)
        return e

    def apply_fill(self, st, asset, cd, open_i):
        """A pending order fills at this candle's open iff this is the very
        next step after the decision; otherwise the replay rejected it."""
        if st.pending is None:
            return
        side, amount, pt = st.pending
        st.pending = None
        if cd["t"] != pt + STEP_MS:
            return  # no_candle: rejected, nothing changed
        if side == "buy":
            q = (after_fee(amount) * PBTC) // open_i
            if q > 0:
                self.btc -= amount
                st.qty += q
                st.entry_px = open_i
                st.peak_px = open_i
        else:
            gross = value(amount, open_i)
            self.btc += after_fee(gross)
            st.qty -= amount
            if st.qty <= 0:
                st.qty = 0
                st.entry_px = 0
                st.peak_px = 0

    def decide(self, line):
        try:
            cd = json.loads(line)
        except ValueError:
            return HOLD
        if not isinstance(cd, dict):
            return HOLD
        asset, t = cd.get("asset"), cd.get("t")
        o, c = cd.get("open"), cd.get("close")
        if not isinstance(asset, str) or type(t) is not int:
            return HOLD
        if not (isinstance(o, str) and o.isascii() and o.isdigit()
                and isinstance(c, str) and c.isascii() and c.isdigit()):
            return HOLD
        if len(o) > 20 or len(c) > 20:
            return HOLD
        st = self.state(asset)
        open_i, close_i = int(o), int(c)
        self.apply_fill(st, asset, cd, open_i)
        st.latest = close_i
        # Update fixed-point EMAs: e += 2*(x - e)//(n+1), integer only.
        if st.ema_fast is None:
            st.ema_fast = close_i
            st.ema_slow = close_i
        else:
            st.ema_fast += (2 * (close_i - st.ema_fast)) // (FAST_N + 1)
            st.ema_slow += (2 * (close_i - st.ema_slow)) // (SLOW_N + 1)
        st.closes.append(close_i)
        if st.qty > 0 and close_i > st.peak_px:
            st.peak_px = close_i

        if st.pending is not None:
            return HOLD  # one order at a time per asset

        n = len(st.closes)
        if n < SLOW_N:
            return HOLD  # slow EMA not warmed up yet
        held = st.qty > 0
        if not held and st.ema_fast > st.ema_slow:
            return self._buy(st, asset)
        if held:
            if st.ema_fast < st.ema_slow:
                return self._sell(st, asset, 100)
            if st.entry_px and close_i * 100 < st.entry_px * (100 - STOP_PCT):
                return self._sell(st, asset, 100)
            if st.peak_px and close_i * 100 < st.peak_px * (100 - TRAIL_PCT):
                return self._sell(st, asset, 100)
        return HOLD

    def _buy(self, st, asset):
        want = (self.equity() * BUY_PCT) // 100
        waiting = sum(a for s in self.assets.values()
                      if s.pending is not None and s.pending[0] == "buy"
                      for a in (s.pending[1],))
        if want <= 0 or want > self.btc - waiting:
            return HOLD
        st.pending = ("buy", want, self._now)
        return {"action": "buy", "pct": BUY_PCT}

    def _sell(self, st, asset, pct):
        want = (self.equity() * pct) // 100
        q = (want * PBTC) // st.latest
        if q <= 0:
            return HOLD
        q = min(q, st.qty)
        st.pending = ("sell", q, self._now)
        return {"action": "sell", "pct": pct}

    # current line's close time, set by main() before decide()
    _now = 0


def main():
    bot = Bot()
    out = sys.stdout
    src = sys.stdin.buffer
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        # The decision time is the candle's own close; extract it cheaply
        # for pending-fill bookkeeping (decide() validates the line anyway).
        try:
            t = json.loads(line).get("t") if line.startswith("{") else None
        except ValueError:
            t = None
        bot._now = t if type(t) is int else 0
        d = bot.decide(line)
        out.write(json.dumps(d, separators=(",", ":")) + "\n")
        out.flush()


main()
