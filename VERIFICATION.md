# Verification

- 12 offline tests: all six adapters and catalog, nulls and precision, period validation, API error masking, missing credentials, partial-response rejection and OpenDART pagination.
- Live examples checked: World Bank (3 rows), BLS (24), NY Fed (7), Binance (1). Results are not included in this repository. Counts reflect the example requests at the time of testing, not provider guarantees.
- ECOS and OpenDART: tested against synthetic API responses. No private credential was used and live authenticated access is unverified.
- Published source code contains no API keys or fetched market datasets.

## Global expansion

- 33 offline tests passed (original 12 + 21 expansion tests). Tests cover policy-rate bulk ZIP filtering, date ranges, real-time vintages, FX quote direction, 100-unit normalization, provider result paging, missing yields, and catalog CSV/JSON parity.
- 15 newly enabled source clients successfully queried live: BIS, IMF, BOJ, ECB FX, BoC, BCB, BCRA, NBP, NBU, Norges Bank, RBA, US Treasury Fiscal Data (both debt and auctions), US Treasury par yields, ECB AAA yields, and Japan MOF JGB yields.
- BIS historical sample: 78 monthly rows across 39 series for Jan–Feb 2024. That sample does not represent the maximum available coverage. BIS REST returned 503 during testing, but the official CSV ZIP returned 200 and parsed successfully.
- New key-authenticated clients (FRED, J-Quants, FSC/KRX and KOSIS) were tested with synthetic response shapes; no user tokens were obtained or used. No provider dataset or live credentials are published.
- Official reference URLs describe access choices; reference listings do not promise that their endpoints were live-tested.

## Sovereign public finance

- 41 offline tests passed. Eight new tests cover point missingness, blocking partial exports on provider error, scope and aggregate checks, separation of approved arrangements from amounts made available, and CSV reproducibility.
- Live 2020–2024 profile requests: Ghana and Sri Lanka reported all 60 metric-year values each. Korea reported 35 of 60, with the remaining 25 explicitly emitted as unreported; no zeros were imputed. These are checks of provider responses, not an assessment of sovereign risk.
- Seven selected event rows cite public announcements from the relevant government, central bank or IMF; no row asserts a disbursement was received when the source states only that it was made available.

## WAEDGE NEWS

- Live RSS check: 50 items returned with UTC timestamps and links on the publisher host. The CLI excludes article bodies, descriptions and market numbers; no returned records were committed.
- Official Waiker security-master endpoint returned HTTP 401 without a key. Authenticated data access and rights were not verified. No private website endpoint, session cookie or API key was used.

- 46 offline tests passed, including five RSS checks for stable ordering, provenance, filters, input bounds and rejecting unsupported XML declarations.

## Market and compute expansion

- 53 offline tests passed. Six new commands: Azure GPU VM-hour retail pricing, BLS computer hardware PPI, Deribit, CFTC COT positions, EIA oil spot, Twelve Data global-equity OHLCV.
- Live CLI checks: Azure eastus T4 hourly variants, BLS storage PPI (24 months), Deribit BTC options and ETH futures, CFTC WTI weekly positioning, and Twelve Data's documented AAPL demo key. EIA v2 personal key was not used; the web snapshot was separately verified against official public EIA pages. Other Twelve Data exchanges are plan-dependent and were not authenticated.
- Web stored values were sourced at deploy time: 45 recent EIA observations each for WTI, Brent and Henry Hub, 24 US and 24 Japan 10-year yield observations, and three Microsoft Azure public retail VM prices. These are labeled observations, not auto-refreshed or execution quotes.
