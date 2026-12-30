# Open Data API Hub

[Korean guide and examples](README.md) · [Access and live-check guide](ACCESS.md) · [Source catalog](sources.json) · [简体中文](README.zh-CN.md)

A Python 3.10+ read-only CLI for Korean macroeconomic statistics and filings (ECOS, OpenDART), US rates and statistics (NY Fed, BLS), country indicators (World Bank), and Binance USDⓈ-M futures tickers. No packages to install.

```sh
python datahub.py catalog
python datahub.py --format csv worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python -m unittest -v
```

ECOS and OpenDART require your own local environment variables `ECOS_API_KEY` and `DART_API_KEY`. Never put keys in a public repository, browser app, or exported dataset. The MIT license covers the client code, not upstream data or redistribution rights. Futures are not cash equities. This project provides no trading or investment advice.

[Institution guide](INSTITUTIONS.md) · [90 feeds](financial_feeds.opml)

Global coverage includes see the [189-entry CSV catalog](sources.csv) and [global-source guide](GLOBAL-SOURCES.md). The CLI has 50 client commands, including authenticated services that require your own data entitlements and credentials.

Access is classified separately from successful retrieval: 23 remote financial/macro clients need no personal key; 11 clients require personal setup; official release/calendar metadata (1), news (1), computing (2), and a local historical registry (1) are separate. The [saved live-check report](access_checks.json) records bounded example commands, status, row counts and observation periods without storing returned market data. Empty responses and failures are not verified successes. Reference entries are not executable APIs, and a missing `auth` field in a reference does not prove keyless access.

The initial 2026-12-28 15:20 KST check returned numeric data for the 22 pre-RSS financial clients across 23 example requests. Twenty-one clients succeeded on the first attempt; Norges Bank succeeded on one bounded recheck after a connection failure or timeout. The initial failure remains in the report and `availability.prior_failure`. Personal-setup clients were not authenticated or called.

```sh
python datahub.py catalog --access no-key --scope finance --verified
python datahub.py catalog --access personal-setup
python datahub.py catalog --access reference
python check_access.py
python check_access.py --live --scope finance --output access_checks.local.json
```

Catalog filters and `check_access.py` without `--live` use the saved snapshot without networking. Live checks only run keyless remote examples and strip known credential variables from child processes. Saved verification is specific to its date, sample and execution environment; CLI access does not establish browser CORS compatibility or complete market coverage. See [profiles and required settings](access_profiles.json).

WAISOD/Waiker clients: `waisod-security TICKER`, `waisod-prices TICKER`, and `waisod-financials TICKER`. Set `WAISOD_PRODUCT_KEY` and the exact provider-issued Authorization header value in `WAISOD_AUTHORIZATION`; no Bearer prefix is added automatically. Prices expose the provider-returned window, not a guaranteed full history. Authenticated live calls remain unverified. See [configuration and data semantics](WAISOD.md) and the [143-document catalog index](WAISOD-CATALOG.md). Ticker-history remains a reference because its actual request route was not visible in the reviewed guide.

## Official financial RSS and Atom

The [feed guide](RSS-FEEDS.md) adds 21 public feeds from 11 institutions: three structured FX feeds and 18 release, policy, regulatory, schedule and data-registration feeds. Live CLI checks returned 49 numeric FX observations and 50 metadata rows. RSS 1.0/RDF, RSS 2.0 and Atom 1.0 are detected from XML. The RBA release feed's initial minute-precision timestamp failure and successful check after parser correction are retained in [the report](financial_feed_checks.json).

```sh
python datahub.py feeds --verified
python datahub.py finance-rss bok-stats --limit 3
python datahub.py finance-rss bls-cpi --limit 3
python datahub.py rss-rates boc-fx
python datahub.py rss-rates rba-fx
python datahub.py rss-rates ecb-fx-usd
```

Import [financial_feeds.opml](financial_feeds.opml) into an RSS reader for direct subscriptions. Metadata rows contain no article bodies or inferred numerical values. BIS calendar dates may be future schedules, and IMF SDMX notifications are registration events, not macroeconomic observations. BoC and RBA quote conventions are mapped separately. NYFed POMO remains a reference after HTTP 503 and is excluded from OPML. `catalog --scope releases` separates release metadata from numeric finance.
