# Ember Ledger — strategy

## The game
Start with 1 BTC of paper money. Every 15 minutes each of ETH, SOL and RAY
sends one candle quoted in BTC (open/high/low/close). Answer each line with
hold, or buy/sell a whole percent (20–100) of total holdings. Orders fill at
the next candle's open with a 0.3% fee. Score = final BTC × (1 − worst
drawdown). At least one filled trade is needed to take a prize; a bot that
only holds ranks below every bot that traded.

## What the practice window taught us
On the practice window (1–4 Dec 2026) all three assets rose 7–10% against
BTC with shallow drawdowns (1.8–4.7%), yet the kit's 1-candle momentum
baseline finished at 0.79 BTC: 440 trades × 0.3% fee, buying tops and selling
dips. Fees punish frequent trading, so the winning shape here is the
opposite: trade rarely, only into an established trend, and hold.

## The bot
Per asset, two fixed-point EMAs of the BTC-quoted closes: fast 12 candles
(3h) and slow 192 candles (48h). All arithmetic is integer pBTC — no floats,
no randomness — so the two grading runs answer identically.

- **Buy** 33% of total holdings when the fast EMA crosses above the slow one
  and the bot holds none of that asset. 33% is the equal split: three assets
  × 33% ≈ fully invested, and no single asset can sink the entry.
- **Sell** 100% when the fast EMA crosses back below the slow one.
- **Stop-loss**: sell 100% if the close falls 5% below the entry fill price.
- **Trailing stop**: sell 100% if the close falls 5% below the highest close
  since entry.
- **State tracking**: the bot mirrors its own ledger — pending orders, fills
  (an order fills at the next candle's open only if the asset's next line is
  exactly one step later), BTC balance and positions — so it never issues an
  order the replay would reject (insufficient BTC, no position) and never
  counts a rejected order as a holding.
- **No trade** until the slow EMA has 192 closes of history; malformed lines
  are answered hold.

## Practice result (kit practice window, 288 steps)
- Score **1.0547 BTC**, final **1.0757 BTC**, worst drawdown **1.96%**,
  **3 filled trades** (one buy per asset, held to the end).
- The same bot run twice gives byte-identical decisions.
- Baseline for comparison: 1-candle momentum scores 0.6209 on the same data.

## Risks
The final window (11–14 Dec 2026) is a different three days. If alts fall
against BTC there, the EMA cross-down and the 5% stops are the protection:
they exit a broken trend instead of riding it down. The trade-off is
deliberate: this bot gives up fast reversals to avoid fee bleed, and it can
only lose what the stops allow once a trend turns.
