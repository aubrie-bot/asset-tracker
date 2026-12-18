# Household Asset Tracker

**Live site:** https://aubrie-bot.github.io/asset-tracker/

A personal-finance dashboard that answers two questions for a household with assets in several
currencies: *Is our defensive / growth allocation where we want it?* and *What happens to it if markets
or exchange rates move?*

All figures in the repo and on the site are **sample values**. On the live site, everything runs in the
browser: numbers you type stay in your own browser, and uploaded statements never leave your device.

## Features

- **Allocation view.** Cash (TWD / USD / JPY), insurance policies, bonds, gold, private funds and
  equities, grouped into defensive and growth assets, with a 70 / 30 target and rebalancing alerts.
- **Stress test.** Sliders for a US equity drawdown and for TWD appreciation against USD, applied to
  every USD-denominated holding, so FX exposure is visible alongside market risk.
- **Liquidity runway.** Months of planned investing that available cash can fund.
- **Brokerage statement parsing.** Drop in Taiwanese brokerage CSV exports (TW equities and US
  sub-brokerage, Big5 or UTF-8). Holdings are cleaned, converted to TWD and shown as a treemap
  (area = market value, colour = unrealized return) and a sortable table.

## Run it

- **Static site:** open the live link above (source on the `gh-pages` branch).
- **Streamlit version:** `pip install -r requirements.txt && streamlit run app.py`

## Limitations

- Exchange rates are entered by hand, not fetched.
- The stress test is a simple shock to current values, not a scenario model with correlations.
- Statement parsing expects the column names of one Taiwanese broker's exports.

## How this was built (AI assistance)

- **My work:** what the dashboard should answer, the asset categories and the 70 / 30 defensive
  framework, the stress-test scenarios, and the statement formats it must read.
- **AI-assisted:** the Streamlit code was drafted with an AI coding assistant and revised by me. The
  static browser-only version was ported with Claude (Anthropic).
