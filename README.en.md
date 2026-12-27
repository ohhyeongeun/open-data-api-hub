# Open Data API Hub

[Korean guide and examples](README.md) · [Source catalog](sources.json) · [简体中文](README.zh-CN.md)

A Python 3.10+ read-only CLI for Korean macroeconomic statistics and filings (ECOS, OpenDART), US rates and statistics (NY Fed, BLS), country indicators (World Bank), and Binance USDⓈ-M futures tickers. No packages to install.

```sh
python datahub.py catalog
python datahub.py --format csv worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python -m unittest -v
```

ECOS and OpenDART require your own local environment variables `ECOS_API_KEY` and `DART_API_KEY`. Never put keys in a public repository, browser app, or exported dataset. The MIT license covers the client code, not upstream data or redistribution rights. Futures are not cash equities. This project provides no trading or investment advice.

Global coverage: see the [102-source CSV catalog](sources.csv) and [global-source guide](GLOBAL-SOURCES.md). The local CLI supports BIS policy rates, IMF DataMapper, central-bank FX and policy series, Treasury auctions and debt stock, US/ECB/Japanese yields, and key-based Korean/Japanese equities.
