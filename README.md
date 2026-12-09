# ember-ledger

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/murphylaw3143/ember-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/murphylaw3143/ember-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Ember Ledger — a trading bot for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty ($50 in USDC).

The bot reads one BTC-quoted 15-minute candle per line on stdin (ETH, SOL, RAY) and answers each with hold, buy or sell. It follows the slow trend: fast EMA (12 candles) vs slow EMA (192 candles), buys 33% of holdings on an up-cross, sells everything on a down-cross, with a 5% stop-loss and a 5% trailing stop. All arithmetic is integer pBTC, so its two grading runs answer identically.

Practice window (1–4 Dec 2026, kit dataset): score **1.0547 BTC**, final **1.0757 BTC**, worst drawdown **1.96%**, 3 filled trades. See [STRATEGY.md](STRATEGY.md) for the full reasoning.

## Run it

```sh
python3 main.py < candles.ndjson
```

One JSON candle per line in, one JSON decision per line out. Python 3.13, standard library only, no network.
