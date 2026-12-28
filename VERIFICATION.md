# Verification

## RSS and Atom expansion (2026-12-28, 15:33 KST)

- The fixed [feed catalog](financial_feeds.json) lists **21 active official feeds from 11 institutions** and one reference-only feed. The [OPML subscription file](financial_feeds.opml) contains only the 21 active URLs. Formats are detected from XML: RSS 1.0/RDF, RSS 2.0 and Atom 1.0, including BLS Atom feeds whose filenames end in `.rss`.
- [financial_feed_checks.json](financial_feed_checks.json) records live requests made through the actual CLI without personal credentials. All 21 latest results succeeded: three structured FX probes returned **49 numeric observations** (ECB USD five, RBA 20 currency observations, BoC 24), while 18 release/calendar probes returned **50 metadata rows**. Metadata probes request at most three rows each; these counts are sample results, not the complete upstream feed size.
- RBA's release feed initially failed parsing because `dc:date` used timezone-aware ISO minute precision, without seconds. After supporting that valid precision, one bounded recheck returned its single item at `2026-12-28T06:33:35Z`. The first failure and the correction are retained in `previous_checks` and the report's follow-up note. This was a parser compatibility issue, not an observed provider outage.
- Structured values come only from verified RSS-CB numeric elements. RBA is quoted as target currency per AUD; BoC is CAD per foreign currency despite opposite source field labels; ECB USD is USD per EUR. Source dimensions, units and date basis remain in metadata. RBA's `XXX` trade-weighted index is excluded and counted; XDR remains an SDR observation. ECB `dc:date` is a feed date, not an asserted transaction or valuation timestamp.
- Release rows carry titles, links, IDs, categories and reported dates, with no article bodies or inferred prose numbers. BIS data dates include scheduled future releases and are labeled `calendar_metadata`; the sample includes May 2027 events. IMF SDMX messages concern data/structure registration, and SEC press releases are not EDGAR filing records. An ambiguous bare-host BEA item link is skipped rather than reconstructed as a guessed URL.
- NYFed POMO returned HTTP 503 during discovery and remains reference-only, outside the executable probes and OPML. KDI's Economic Bulletin returned custom `<response>` XML rather than RSS/Atom and is documented as excluded. These cases are not reclassified as requiring personal keys.
- All **127 offline tests passed** (93 existing plus 34 feed tests). New tests cover formats, date precision, exact currency dimensions and quote direction, calendar event identity, numeric/prose separation, bounded fixed fetches, malformed XML/DTD handling, no partial output on errors, evidence provenance and OPML/catalog parity.
- The main catalog now has **121 sources / 39 client commands / 82 references**. `rss-rates` is classified under numeric finance; `finance-rss` has a separate `releases` scope. The merged [access report](access_checks.json) retains each earlier provider's original check time; older API clients were not all re-requested during this expansion. See [RSS-FEEDS.md](RSS-FEEDS.md) for commands, direct subscription links and interpretation.

## Initial access audit (2026-12-28, 15:20 KST)

The authoritative bounded-request evidence is [access_checks.json](access_checks.json); the access requirements and exact examples are in [access_profiles.json](access_profiles.json). Human-readable groups, row counts and settings are in [ACCESS.md](ACCESS.md). The older sections below record checks from earlier releases and are not a substitute for this dated report.

- The 37 command profiles separate 22 remote keyless financial/macro clients, 11 personal-setup clients, one news feed, two compute clients and one local historical registry. All 82 reference entries remain outside the executable checks. The separate 143-document WAISOD index is navigation metadata.
- The full live batch completed at `2026-12-28T06:20:07Z` (15:20:07 KST). It executed 26 representative remote probes: 25 succeeded and Norges Bank failed with a connection/timeout diagnostic. No personal API credential was used; all known credential environment variables were removed from the child-process environment, and personal-setup/local profiles were skipped.
- One bounded Norges Bank recheck succeeded at `2026-12-28T06:20:30Z` (15:20:30 KST), returning seven numeric rows. Its initial failure is retained under `previous_checks`, and catalog output exposes `prior_failure: true`. No other provider was retried. This preserves the observed transient failure instead of reporting uninterrupted availability.
- Latest successful financial examples cover **22 clients / 23 probes / 146 numeric rows**. Treasury debt and auctions are separate probes. These requests verify the specified historical sample or current snapshot, not all series, complete histories, freshness guarantees, real-time trading data or browser CORS support. The sovereign example checks only Korea's official reserves for 2022–2024.
- Separately, WAEDGE RSS returned three metadata rows; Azure T4 eastus returned nine hourly retail tariff rows; BLS storage PPI returned 12 monthly values. These are excluded from financial success counts. The local `sovereign-events` registry was not treated as a remote request. Eleven personal-setup commands remain unverified for authenticated live access.
- `catalog --access no-key --scope finance --verified` and the default `check_access.py` use saved evidence without network calls. `check_access.py --live` explicitly reruns curated examples; empty, all-null and failed financial responses cannot become `verified_live`. The committed report contains status/count/period metadata, no returned observation values or personal credentials.
- All **93 offline tests passed** (72 existing plus 21 access-audit tests). New coverage verifies credential stripping, fixed bounded subprocess commands, numeric/metadata/empty distinctions, no raw-data exports, prior-failure preservation, exact-argument evidence matching, multi-probe filtering and exclusion of personal/local/reference items from verified remote results. These offline tests do not replace the live checks above.

## Initial implementation (historical)

- 12 offline tests: all six adapters and catalog, nulls and precision, period validation, API error masking, missing credentials, partial-response rejection and OpenDART pagination.
- Live examples checked: World Bank (3 rows), BLS (24), NY Fed (7), Binance (1). Results are not included in this repository. Counts reflect the example requests at the time of testing, not provider guarantees.
- ECOS and OpenDART: tested against synthetic API responses. No private credential was used and live authenticated access is unverified.
- Published source code contains no personal API keys. Early CLI checks did not commit their response datasets; later web examples contain explicitly dated public snapshots as described below.

## Global expansion

- 33 offline tests passed (original 12 + 21 expansion tests). Tests cover policy-rate bulk ZIP filtering, date ranges, real-time vintages, FX quote direction, 100-unit normalization, provider result paging, missing yields, and catalog CSV/JSON parity.
- 15 newly enabled source clients successfully queried live: BIS, IMF, BOJ, ECB FX, BoC, BCB, BCRA, NBP, NBU, Norges Bank, RBA, US Treasury Fiscal Data (both debt and auctions), US Treasury par yields, ECB AAA yields, and Japan MOF JGB yields.
- BIS historical sample: 78 monthly rows across 39 series for Jan–Feb 2024. That sample does not represent the maximum available coverage. BIS REST returned 503 during testing, but the official CSV ZIP returned 200 and parsed successfully.
- New key-authenticated clients (FRED, J-Quants, FSC/KRX and KOSIS) were tested with synthetic response shapes; no user tokens were obtained or used. Their authenticated response datasets and live credentials are not published.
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

## WAISOD/Waiker clients and catalog (2026-12-28)

- After user sign-in, the WAISOD developer center and official API Viewer were accessible. The Viewer explicitly displayed the `oapi.waiker.ai/v1/basic/common/security/master`, `close-price` and `financial-statement` request URLs with a `ticker` query. Implemented `waisod-security`, `waisod-prices` and `waisod-financials` for those three GET requests.
- Authentication follows the provider's documented Product Key and Authorization headers, supplied through local environment variables. The CLI does not issue/renew keys or generate JWTs. No personal credential was obtained or used for a live data API call; website sign-in and Viewer examples do not verify authenticated client access.
- The security and price Viewer data arrays informed the field mapping. The financial Viewer exposed field headings but its selected example returned an empty array; financial value types and nonempty results need authenticated follow-up. No Viewer observations or account information were committed.
- All 72 offline tests passed (53 existing + 19 new WAISOD tests). New tests cover exact host/path/query/header contracts, credential preflight and masking, response/error/partial-page validation, ticker matching, Decimal precision and nulls, price-field selection and local date filtering, snapshot/issued-date semantics, metadata whitelists, and JSON/CSV consistency. All test data and credentials are synthetic.
- Source registry: 119 entries, 37 client implementations, 82 references. Separately, `waisod_catalog.json` and `waisod_catalog.csv` contain 143 unique documentation links across nine categories from catalog v2.4.0. JSON/CSV rows, ordering, category counts and unique identifiers/URLs were checked. This is navigation metadata, not 143 verified callable APIs.
- The original ticker-history guide's query fields and response schema were reviewed. Its actual HTTP request URL/method was not shown, and the summary's identifiers differed from the query table. It remains a reference; no request route was inferred from a documentation slug. The Viewer-linked legacy security-master documentation page returned a page-not-found screen, so the visible Viewer request URL and field structure are cited instead.
- See [WAISOD.md](WAISOD.md) for configuration, provenance and data interpretation, and [WAISOD-CATALOG.md](WAISOD-CATALOG.md) for the catalog index. Unknown currency, account units and full-history coverage are not inferred.
