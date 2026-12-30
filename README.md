# Open Data API Hub

[RSS 미제공 27곳 조회 안내](INSTITUTIONS.md) · [전체 215개 일괄 구독](all_financial_feeds.opml) · [세계 금융기관 조회 안내](INSTITUTIONS.md) · [금융위 16개 업권](fsc_sectors.json) · [공식 피드 195개](financial_feeds.opml) · [DART 회사별 20개](dart_companies.opml)

```sh
python datahub.py kr-disclosures non-rss --days 365 --limit 3
python datahub.py financial-register FR nonlife
python datahub.py co-supervised
python datahub.py tw-brokers
python datahub.py kr-disclosures 00111722 --limit 3
python datahub.py sec-edgar-api SCHW --prompt-contact --limit 3
python datahub.py open-finance BR --search SICOOB
python datahub.py institutions --market KR --sector insurance
python datahub.py tw-financials broker
python datahub.py au-products teachers-mutual-bank --limit 25
python datahub.py finance-rss chubb-ir --limit 3
```

[English](README.en.md) · [简体中文](README.zh-CN.md) · [RSS·Atom 금융 피드](RSS-FEEDS.md) · [금융위 유관기관 API·RSS](FSC-INSTITUTIONS.md) · [인증·실제 조회 분류](ACCESS.md) · [출처 CSV](sources.csv) · [출처 JSON](sources.json) · [채권·거래소 가이드](GLOBAL-SOURCES.md) · [국가 재정·채무 가이드](SOVEREIGN.md) · [WAEDGE 연동](WAEDGE.md) · [WAISOD API 연동](WAISOD.md) · [시장·컴퓨팅 데이터](MARKET-COMPUTE.md)

금리·물가·GDP·공시·파생상품 시세를 원하는 프로젝트에서 가져오는 읽기 전용 Python CLI입니다. Python 3.10 이상과 인터넷 연결 외에는 설치할 것이 없습니다. 수집 결과는 JSON 또는 CSV로 내보냅니다. 등록 항목 195개 중 56개에 실행 가능한 클라이언트가 있습니다. 금융위원회 유관기관(국내·해외) API 54개와 검증된 RSS 피드 11개 통합 내역은 [금융위 유관기관 API·RSS](FSC-INSTITUTIONS.md)에서 확인할 수 있습니다. 인증이 필요한 서비스는 본인의 데이터 이용 권한과 키를 설정해야 합니다.

WAISOD/Waiker의 종목 기본정보·종가·재무제표 조회 클라이언트를 추가했습니다. [9개 분류·143개 카탈로그 문서 목록](WAISOD-CATALOG.md)도 제공합니다. 공식 API Viewer와 합성 응답으로 구현을 검증했으며, 개인 인증키를 사용한 실서버 호출은 미검증입니다. 원래 요청한 티커 변경 이력은 스키마를 확인했지만 실제 요청 경로를 확인하지 못해 참고 항목으로 유지합니다. [설정과 조회 범위](WAISOD.md)를 확인하세요.

## 개인 키 없이 시작하기

현재 구현을 **개인 키 없이 조회하는 금융·거시경제 수집기 23개**, **개인 설정이 필요한 수집기 11개**, 공식 발표·일정 수집기 1개, 뉴스 1개, 컴퓨팅 2개, 로컬 사례 자료 1개로 나눴습니다. 키가 필요 없다는 사실과 실제 조회에 성공했다는 사실은 별도로 기록합니다. [접근 분류와 확인 결과](ACCESS.md), [실제 조회 기록](access_checks.json), [실행 예제·설정 목록](access_profiles.json)을 확인하세요.

**2026-12-28 15:20 한국시간 점검:** 금융 수집기 22개에서 대표 요청 23개가 실제 수치를 반환했습니다. 21개 수집기는 첫 시도에 성공했고, 노르웨이 중앙은행 1개는 연결 실패·시간 초과 후 한 차례 재확인에서 성공했습니다. 최초 실패도 보고서에 보존했으며, 필터 출력의 `prior_failure`로 확인할 수 있습니다. 개인 설정 11개는 인증 조회를 하지 않았습니다.

```sh
# 저장된 점검에서 실제 수치가 반환된 무인증 금융 수집기만 보기
python datahub.py catalog --access no-key --scope finance --verified
python datahub.py --format csv catalog --access no-key --scope finance --verified

# 개인 키·계정·이용권한 설정이 필요한 수집기 / 문서 참조 / 로컬 자료
python datahub.py catalog --access personal-setup
python datahub.py catalog --access reference
python datahub.py catalog --access local

# 저장된 점검 결과 보기 (네트워크 요청 없음)
python check_access.py
# 현재 환경에서 무인증 금융 예제를 다시 호출하고 별도 파일로 저장
python check_access.py --live --scope finance --output access_checks.local.json
```

`--verified`는 **저장된 점검 시점과 예제 범위**를 기준으로 한 필터입니다. 새로운 호출이나 실시간 시세 보장을 뜻하지 않습니다. 재점검은 개인 설정이 필요한 API를 건너뛰고, 알려진 인증 환경변수를 제거한 별도 프로세스에서 실행합니다. 응답 행 수, 실제 수치가 있는 행 수, 데이터 기간, 성공·실패 상태만 기록합니다. 상세 목록의 `reference`와 WAISOD 문서 143개는 조회 성공 목록에 포함하지 않습니다.

## RSS·Atom으로 받는 금융 자료

**공식 피드 195개**를 [OPML](financial_feeds.opml)로 구독하거나 `python datahub.py feeds --verified`로 확인할 수 있습니다. 2026-12-30에 [개발은행·중앙은행 등 24개](RSS-FEEDS.md)와 기존 추가분 11개를 CLI로 조회했습니다. 예를 들어 `python datahub.py finance-rss adb-approved --limit 3`은 아시아개발은행 승인 사업의 제목·날짜·원문 링크를 최대 3건 반환합니다.

최초 등록한 피드 21개는 다음 기관에서 제공합니다. 한국은행·연준·BLS·BEA·SEC·ECB·일본은행·호주중앙은행·캐나다은행·BIS·IMF의 공식 피드를 사용합니다. 2026-12-28 15:33 KST까지 새 CLI로 **환율 피드 3개에서 수치 49행**, **발표·일정 피드 18개에서 메타데이터 50행**을 확인했습니다. 호주 발표 피드의 첫 파싱 실패와 날짜 형식 지원 후 재확인 결과도 보존했습니다.

[피드별 설명과 실제 결과](RSS-FEEDS.md) · [피드 목록 JSON](financial_feeds.json) · [RSS 리더용 OPML](financial_feeds.opml) · [조회 기록](financial_feed_checks.json)

```sh
python datahub.py feeds --verified
python datahub.py feeds --region KR
python datahub.py feeds --kind fx_rates
python datahub.py finance-rss bok-stats --limit 3
python datahub.py finance-rss bls-cpi --limit 3
python datahub.py rss-rates rba-fx
python datahub.py rss-rates boc-fx
python datahub.py rss-rates ecb-fx-usd
```

`finance-rss`는 제목·링크·날짜·분류를 반환하며 `value`는 `null`입니다. `rss-rates`는 명시된 RSS-CB 필드에서만 환율 숫자를 읽습니다. BIS의 미래 발표 일정은 `calendar_metadata`로 표시하며, IMF 피드는 SDMX 등록 변경 알림입니다. 정상 조회를 확인하지 못한 NYFed POMO 피드는 참고 항목으로 남기고 OPML에서 제외했습니다. 기존 개인 인증 API와의 설정 구분은 유지됩니다.

## 전체 실행 명령

| 실행 명령 | 데이터 | 인증 |
|---|---|---|
| `fdic-bankfind` | 미국 FDIC 은행 기본·재무(Call Report) 자산·예금·ROA·ROE | 없음 |
| `bundesbank-sdmx` | 독일 연방은행(Bundesbank) SDMX-CSV 시계열(국채 수익률 등) | 없음 |
| `bnm-open-api` | 말레이시아 중앙은행(BNM) 기준금리(OPR)·링깃(MYR) 환율 | 없음 |
| `finance-rss`, `rss-rates` | 공식 RSS·Atom 발표·일정 메타데이터, RSS-CB 환율 수치 | 없음. 숫자와 발표 메타데이터를 분리 |
| `waisod-security`, `waisod-prices`, `waisod-financials` | 종목 기본정보, 제공자 반환 범위의 OHLCV, 재무제표 계정값 | `WAISOD_PRODUCT_KEY`, `WAISOD_AUTHORIZATION` |
| `azure-gpu`, `hardware-ppi` | Azure GPU VM 정가 스냅샷과 미국 생산자물가지수 | 없음 |
| `deribit`, `cftc-cot` | BTC/ETH 옵션·선물 스냅샷과 미국 상품 포지션 | 없음 |
| `eia-oil`, `twelve-equity` | WTI·브렌트 현물, 거래소별 주식 일봉 | 본인 키 |
| `waedge-news` | WAEDGE NEWS 공식 RSS: 제목·링크·시각·분류 | 없음 |
| `sovereign`, `sovereign-events` | 국가 재정·외채 지표 및 지급중단/IMF/채무조정 공개 사례 | 없음 |
| `bis` | 40개 이상 경제권의 중앙은행 정책금리 일별·월말 | 없음, BIS 공식 ZIP |
| `imf` | IMF DataMapper v2 연간 경제 지표(전망 포함 가능) | 없음 |
| `fred` | 미국 거시·금융 통계, 선택한 ALFRED 빈티지 | `FRED_API_KEY` |
| `boj` | 일본은행 단칸·금리·환율 등 | 없음 |
| `ecb`, `boc`, `bcb`, `bcra`, `nbp`, `nbu`, `norges`, `rba` | ECB·캐나다·브라질·아르헨티나·폴란드·우크라이나·노르웨이·호주 공식 통계 | 없음 |
| `treasury` | 미국 재무부 국가채무 잔액·국채 입찰 | 없음 |
| `us-yield`, `ecb-yield`, `jgb` | 미국·유로권·일본 국채 수익률 | 없음 |
| `kr-stocks`, `jquants` | 국내·일본 주식 일봉 | `DATA_GO_KR_API_KEY`, `JQUANTS_API_KEY` |
| `kosis` | 이용자가 등록한 국가통계포털 통계표 | `KOSIS_API_KEY` |
| `worldbank` | 국가별 GDP·인구 등 World Bank 지표 | 없음 |
| `bls` | 미국 BLS 월별 물가·고용 | 없음, 1회 3개 연도 이내 |
| `nyfed` | 뉴욕연은 실효 연방기금금리(EFFR) | 없음 |
| `binance` | Binance USDⓈ-M 선물 24시간 티커 | 없음, 서비스 지역 제한 적용 |
| `ecos` | 한국은행 기준금리·국고채·물가 등 | `ECOS_API_KEY` |
| `dart` | 기업별 공시 제목·접수번호·공시 링크 | `DART_API_KEY` |

```sh
python datahub.py --format csv catalog > providers.csv
python datahub.py --format csv bis ALL M 2024-01 2024-12 > policy-rates.csv
python datahub.py --format csv jgb 10Y 2024-01-01 2024-01-31 > japan-bonds.csv
python datahub.py treasury auctions 2024-01-02 2024-01-10
python datahub.py imf NGDP_RPCH 2022 2025 --country KOR
python datahub.py worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python datahub.py --format csv bls CUUR0000SA0 2023 2024 > us-cpi.csv
python datahub.py nyfed 2024-01-02 2024-01-10
python datahub.py binance BTCUSDT
python datahub.py ecos 721Y001 M 5020000 202401 202412
python datahub.py dart 00126380 2024-01-01 2024-03-01
python -m unittest -v
```

ECOS와 OpenDART는 각 기관에서 발급한 **본인 키**를 로컬 환경변수로 설정한 뒤 실행합니다. PowerShell에서는 `$env:ECOS_API_KEY = '본인 키'`, bash에서는 `export ECOS_API_KEY='본인 키'` 형식입니다. 키를 커밋하거나 GitHub Pages 같은 브라우저 앱에 넣지 마세요. 결과를 화면에 붙일 때는 해당 데이터의 재사용 조건을 먼저 확인하세요.

### 시장·컴퓨팅 웹앱

[시장·컴퓨팅 관측소](https://ohhyeongeun.github.io/apps/data-observatory/) · [웹 소스](web/index.html) · [조회 범위와 단위](MARKET-COMPUTE.md)

## 어느 프로젝트에서 찾았나요?

- [nope2027/holiday-calendar](https://github.com/nope2027/holiday-calendar): BLS·뉴욕연은·Binance 등 출처를 파악했습니다. 공개 소스에 재사용 라이선스를 확인하지 못해 **소스·설정·스냅샷을 복사하지 않고** 제공자 사양에 맞춰 신규 구현했습니다. 가상자산 선물의 주식 연동 상품과 실제 주식·지수 현물 가격은 대체 관계가 아닙니다.
- [ECOS 재정 연구](https://github.com/ohhyeongeun/ecos-fiscal-research): 한국은행 ECOS 통계표·항목 선택의 참고 자료입니다.
- [주식·퀀트 허브](https://github.com/ohhyeongeun/stock-tools-hub)와 [나스닥100 실험실](https://github.com/nasdaq100-lab/nasdaq100-lab.github.io): 입력·데모·공개 데이터 의존성을 구분했습니다. 나스닥100 실험실의 세법 점검기는 공식 법령 페이지 확인 자동화이며, 종목 시세 API가 아닙니다. 이 저장소가 기존 사이트의 오프라인 브라우저 동작을 바꾸지는 않습니다.

### 출력 계약

각 행은 `source, series, period, value, unit, metadata` 필드를 씁니다. 숫자는 정밀도 손실을 피하려 문자열로 전달합니다. 미제공 값은 JSON `null` 또는 CSV 빈 칸입니다. 공시 제목·링크는 `metadata` 안에 들어가며 공시에는 수치값이 없습니다. 조회 실패를 0으로 채우거나 다른 제공자로 자동 전환하지 않습니다.

### 사용 범위

MIT는 이 저장소의 **코드**에만 적용됩니다. API 접근 가능 여부와 데이터를 재배포할 권리는 다릅니다. 제공자·개별 데이터셋 약관을 따르세요. 실시간 거래, 주문, 계좌 접근, 비공식 시세 스크래핑은 제공하지 않습니다. 자료는 투자 자문이 아닙니다.
