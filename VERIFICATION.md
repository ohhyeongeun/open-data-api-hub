# Verification

- 12 offline tests: all six adapters and catalog, nulls and precision, period validation, API error masking, missing credentials, partial-response rejection and OpenDART pagination.
- Live examples checked: World Bank (3 rows), BLS (24), NY Fed (7), Binance (1). Results are not included in this repository. Counts reflect the example requests at the time of testing, not provider guarantees.
- ECOS and OpenDART: tested against synthetic API responses. No private credential was used and live authenticated access is unverified.
- Published source code contains no API keys or fetched market datasets.
