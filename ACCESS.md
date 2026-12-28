# 개인 키 없이 조회하기와 개인 설정이 필요한 API

[처음으로](README.md) · [접근 방식 정의](access_profiles.json) · [저장된 조회 점검](access_checks.json) · [전체 출처](sources.json) · [검증 이력](VERIFICATION.md)

이 안내는 **실행 명령이 있는지**, **개인 키나 상품 설정이 필요한지**, **대표 요청에서 실제 데이터가 돌아왔는지**를 구분합니다. 문서가 열리거나 로그인한 사이트에서 예시가 보인다는 사실만으로 API 조회 성공을 표시하지 않습니다.

## 1. 필요한 목록만 보기

저장된 점검에서 대표 요청이 모두 성공한, 개인 키 없는 금융·경제 조회 명령:

```sh
python datahub.py catalog --access no-key --scope finance --verified
```

개인 설정, 참고 출처, 로컬 자료는 각각 따로 볼 수 있습니다.

```sh
python datahub.py catalog --access personal-setup
python datahub.py catalog --access reference
python datahub.py catalog --access local
```

이 명령들은 [저장된 점검 보고서](access_checks.json)를 읽습니다. 실행할 때 공급자에게 새 요청을 보내지는 않습니다. `--verified`를 빼면 아직 성공이 확인되지 않은 개인 키 없는 클라이언트도 표시합니다. 필터 결과의 `availability`에는 접근 그룹, 분야, 검사 상태, 검사 시각, 필요한 환경변수, 이전 실패 여부인 `prior_failure`가 포함됩니다.

현재 **39개 실행 명령**의 구성은 다음과 같습니다. [출처 목록의 82개 참고 항목](sources.json)은 이 수에 포함하지 않습니다.

| 구분 | 명령 수 | 의미 |
|---|---:|---|
| 개인 키 없는 금융·경제 원격 조회 | 23 | 기존 금융 수집기 22개와 RSS 환율 수집기 1개. 저장된 대표 요청은 기존 23개 + RSS 환율 3개 |
| 공식 발표·일정 메타데이터 | 1 | `finance-rss` 명령이 RSS·Atom 18개 피드를 조회. 수치 자료와 별도 분류 |
| 개인 설정이 필요한 금융·공시 조회 | 11 | 본인 키와 서비스별 이용 권한을 설정한 후 실행 |
| 로컬 국가채무 사건 자료 | 1 | 저장소에 들어 있는 선별된 과거 사례를 읽음 |
| 뉴스 RSS | 1 | 기사 제목·링크·발행 시각·분류 조회 |
| 컴퓨팅 자료 | 2 | Azure VM 정가와 BLS 하드웨어 생산자물가지수 조회 |

위 수는 [접근 프로필](access_profiles.json)의 분류입니다. 서로 다른 명령이 같은 공급자를 이용할 수도 있습니다. 예를 들어 `sovereign`은 기존 국제기구 자료를 조합하고, `bls`와 `hardware-ppi`는 모두 BLS를 이용합니다.

## 2. 개인 키 없는 금융·경제 조회 결과

RSS 확장에서는 `rss-rates`의 3개 환율 피드에서 **49개 수치값**, `finance-rss`의 18개 발표·일정 피드에서 **50개 메타데이터 행**을 추가 확인했습니다. 최종 RSS 확인 시각은 2026-12-28 15:33:35 KST이며, [RSS 안내](RSS-FEEDS.md)와 [RSS 실호출 기록](financial_feed_checks.json)에 상세 결과가 있습니다. `catalog --scope releases`로 발표·일정 수집기를 별도로 선택할 수 있습니다.

### 기존 22개 일반 금융 수집기의 점검

<!-- ACCESS_CHECK_RESULTS_START -->
**최종 확인: 2026-12-28 15:20:30 KST(Asia/Seoul).** [저장된 보고서](access_checks.json)에서 개인 키 없는 금융·경제 **22개 명령의 23개 대표 요청**이 최종적으로 성공했고, 수치값이 있는 **146행**을 확인했습니다. 첫 전수 점검은 15:20:07에 끝났으며, 그때는 21개 명령이 성공했습니다. 노르웨이 중앙은행의 `norges`는 연결 실패 후 **한 차례 재검에서 성공**했습니다. 모든 요청이 처음부터 성공한 것은 아닙니다.

각 명령의 모든 대표 요청이 `verified_live`여야 `catalog --verified` 목록에 포함됩니다. 현재 금융 조회의 최신 결과에는 실패·빈 응답·미검증 항목이 없지만, Norges의 첫 실패는 `previous_checks`에 보존하고 필터 결과에도 `prior_failure: true`로 표시합니다. 이후 점검에서 일부 요청만 성공한 `partial`, 실패·빈 응답·미검증 항목은 성공 목록에 포함하지 않습니다.

### 첫 검사에서 성공한 21개 명령

미국 재무부의 채무·입찰은 각각 검사하므로 아래 표는 **22개 대표 요청, 139행**입니다. 행 수는 이 예시 요청에서 반환된 수이며, 제공 가능한 전체 이력이나 최대 조회량이 아닙니다.

| 명령 | 확인한 대표 자료 | 수치 행 수 | 반환된 관측 기간·시각 |
|---|---|---:|---|
| `bls` | 미국 CPI `CUUR0000SA0` | 12 | 2024-01 ~ 2024-12 |
| `nyfed` | 실효 연방기금금리(EFFR) | 7 | 2024-01-02 ~ 2024-01-10 |
| `binance` | BTCUSDT 선물 24시간 티커 | 1 | 2026-12-28 15:19:24.648 KST 스냅샷 |
| `worldbank` | 한국 명목 GDP, 현재 USD | 3 | 2022 ~ 2024 |
| `bis` | 한국 월말 정책금리 | 1 | 2024-01 |
| `imf` | 한국 실질 GDP 성장률 | 3 | 2022 ~ 2024 |
| `ecb` | 1 EUR당 USD 기준환율 | 7 | 2024-01-02 ~ 2024-01-10 |
| `boj` | 단칸 대기업 제조업 업황 판단 DI | 4 | 2024-Q1 ~ 2024-Q4 |
| `boc` | 1 USD당 CAD 기준환율 | 3 | 2024-01-02 ~ 2024-01-04 |
| `bcb` | 432번 Selic 목표금리 | 9 | 2024-01-02 ~ 2024-01-10 |
| `bcra` | 1번 통화·금융 변수 | 7 | 2024-01-02 ~ 2024-01-10 |
| `nbp` | 1 USD당 PLN 평균환율 | 7 | 2024-01-02 ~ 2024-01-10 |
| `nbu` | 1 USD당 UAH 공시환율 | 9 | 2024-01-02 ~ 2024-01-10 |
| `rba` | 호주 현금금리 목표 | 7 | 2024-01-02 ~ 2024-01-10 |
| `treasury debt` | 미국 총연방채무 잔액 | 7 | 2024-01-02 ~ 2024-01-10 |
| `treasury auctions` | 미국 국채 입찰 발행 제시액 | 12 | 2024-01-02 ~ 2024-01-10 |
| `us-yield` | 미국 국채 10년 명목 파수익률 | 7 | 2024-01-02 ~ 2024-01-10 |
| `ecb-yield` | 유로권 AAA 국채 10년 모형 현물수익률 | 7 | 2024-01-02 ~ 2024-01-10 |
| `jgb` | 일본 국채 10년 수익률 | 4 | 2024-01-04 ~ 2024-01-10 |
| `sovereign` | 한국 금 포함 총보유액(World Bank) | 3 | 2022 ~ 2024 |
| `deribit` | ETH 선물 계약별 평가가격 | 14 | 2026-12-28 15:20:04.011 KST 스냅샷 |
| `cftc-cot` | WTI 선물 주간 미결제약정 | 5 | 2024-01-02 ~ 2024-01-30 |

### 첫 실패 후 재검에서 성공한 1개 명령

`python datahub.py norges USD 2024-01-02 2024-01-10`의 두 검사 기록입니다. 실패 원인은 기록된 연결 오류·시간 초과 범위로만 설명하며, 개인 키가 필요하다는 뜻으로 해석하지 않습니다.

| 검사 시각(KST) | 상태 | 수치 행 수 | 결과 |
|---|---|---:|---|
| 2026-12-28 15:20:05 | 첫 검사 실패 | — | `norges: Provider connection failed or timed out.` |
| 2026-12-28 15:20:30 | 한 차례 재검 성공 | 7 | 2024-01-02 ~ 2024-01-10의 1 USD당 NOK 공시환율 |

보고서의 원본 시각은 UTC이며 위 표의 시각은 KST로 변환했습니다. 월·분기·연도 및 날짜만 있는 관측 기간은 원본 그대로입니다. `checked_at`은 실행 확인 시각이고, 표의 관측 기간은 `first_period`와 `last_period`입니다. 따라서 2026년에 조회한 2024년 자료를 2026년 최신 관측값으로 해석하지 않습니다.
<!-- ACCESS_CHECK_RESULTS_END -->

### 금융·경제 조회 예시 5개

저장소 디렉터리에서 실행합니다. 다음 5개는 위 점검에서 첫 검사에 성공한 요청과 같은 인수입니다. 날짜가 고정된 예시는 과거 관측값의 조회 동작을 확인하기 위한 것입니다.

```sh
# 뉴욕연은: 2024년 1월 초 실효 연방기금금리
python datahub.py nyfed 2024-01-02 2024-01-10

# 세계은행: 한국의 2022~2024년 명목 GDP, 현재 USD
python datahub.py worldbank NY.GDP.MKTP.CD 2022 2024 --country KOR

# BIS: 한국의 2024년 1월 말 정책금리
python datahub.py bis KR M 2024-01 2024-01

# ECB: 2024년 1월 초 유로 기준 USD 환율
python datahub.py ecb USD 2024-01-02 2024-01-10

# 미국 재무부: 2024년 1월 초 국채 10년 명목 파수익률
python datahub.py us-yield 10Y 2024-01-02 2024-01-10
```

CSV가 필요하면 `python datahub.py --format csv ...`처럼 형식 옵션을 조회 명령 앞에 둡니다. 출력의 `source`, `series`, `period`, `value`, `unit`, `metadata`를 함께 보세요. 수치는 정밀도 보존을 위해 문자열로 출력하며, 누락값은 `null`로 둡니다. 금리·공시환율·연간 GDP는 서로 다른 자료이고, 이 예시들의 성공이 실시간 거래 시세나 모든 계열·기간의 조회를 뜻하지는 않습니다. [데이터별 정의](GLOBAL-SOURCES.md)에서 단위와 범위를 확인할 수 있습니다.

## 3. 개인 설정 후 사용하는 11개 명령

아래 명령은 **개인 키 없는 실호출 점검에서 제외**합니다. 표의 환경변수를 로컬 실행 환경에 설정해야 하며, 키를 설정해도 계정의 상품 권한·요금제·허용 기간에 따라 조회가 제한될 수 있습니다. 예시 날짜와 종목은 본인 계정의 범위에 맞춰 바꾸세요.

| 명령 | 필요한 환경변수 | 실행 예시 | 추가 설정·확인 |
|---|---|---|---|
| `ecos` | `ECOS_API_KEY` | `python datahub.py ecos 721Y001 M 5020000 202401 202412` | [ECOS](https://ecos.bok.or.kr/api/) 인증키와 통계표·항목·주기 선택 |
| `dart` | `DART_API_KEY` | `python datahub.py dart 00126380 2024-01-02 2024-01-31` | [OpenDART](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001) 인증키와 8자리 기업 고유번호. 반환 내용은 공시 메타데이터 |
| `fred` | `FRED_API_KEY` | `python datahub.py fred FEDFUNDS 2024-01-01 2024-01-31` | [FRED API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) 키. 공개 웹페이지의 열람 가능 여부와 현재 CLI의 인증 요구를 구분 |
| `jquants` | `JQUANTS_API_KEY` | `python datahub.py jquants 8697 2024-01-02 2024-01-10` | [J-Quants](https://jpx-jquants.com/en/spec/quickstart) 계정의 키·요금제·허용 조회 기간. 로컬 이용과 재배포 권한 구분 |
| `kr-stocks` | `DATA_GO_KR_API_KEY` | `python datahub.py kr-stocks 005930 2024-01-02 2024-01-10` | [금융위 주식시세 서비스](https://www.data.go.kr/data/15094808/openapi.do)의 이용 승인·인증키. 다음 영업일 반영되는 비수정 일별 가격 |
| `kosis` | `KOSIS_API_KEY` | `python datahub.py kosis YOUR_USER_STATS_ID M 12` | [KOSIS](https://kosis.kr/openapi/devGuide/devGuide_0201List.do)에서 통계표·항목을 등록한 뒤 `YOUR_USER_STATS_ID`를 본인의 `userStatsId`로 교체 |
| `waisod-security` | `WAISOD_PRODUCT_KEY`, `WAISOD_AUTHORIZATION` | `python datahub.py waisod-security AAPL` | 종목 기본정보 상품 권한·등록 IP·유효한 인증값 |
| `waisod-prices` | `WAISOD_PRODUCT_KEY`, `WAISOD_AUTHORIZATION` | `python datahub.py waisod-prices AAPL` | 가격 상품 권한·등록 IP. 제공자가 반환한 기간의 데이터이며 전체 이력은 미확인 |
| `waisod-financials` | `WAISOD_PRODUCT_KEY`, `WAISOD_AUTHORIZATION` | `python datahub.py waisod-financials TSLA` | 재무 데이터 상품 권한·등록 IP. 검토한 Viewer 예시는 빈 배열이었고, 실제 계정값 조회는 미검증 |
| `eia-oil` | `EIA_API_KEY` | `python datahub.py eia-oil brent 2024-01-02 2024-01-10` | [EIA 원유 현물 API](https://www.eia.gov/opendata/browser/petroleum/pri/spt) 키. 웹앱에 기존 저장본이 있다는 사실은 이 API가 무인증이라는 뜻이 아님 |
| `twelve-equity` | `TWELVE_DATA_API_KEY` | `python datahub.py twelve-equity AAPL NASDAQ 2024-01-02 2024-01-10` | [Twelve Data](https://twelvedata.com/stocks/) 키와 거래소·상품 권한. 제한된 `demo` 예제 성공은 임의 종목의 무인증 조회를 입증하지 않음 |

예를 들어 bash에서 ECOS 키를 화면에 표시하지 않고 현재 세션에 설정하려면 다음과 같이 입력합니다.

```bash
read -r -s -p 'ECOS API key: ' ECOS_API_KEY
export ECOS_API_KEY
python datahub.py ecos 721Y001 M 5020000 202401 202412
```

키는 로컬 환경변수에만 설정하고 저장소·브라우저 코드·공유 데이터 파일에 넣지 않습니다. 다른 서비스는 표의 해당 환경변수를 사용합니다. 설정 예시는 본인 키가 필요하다는 뜻이며, 인증 실호출 성공 기록을 대신하지 않습니다.

### WAISOD 로그인과 데이터 조회 권한

WAISOD 사이트 로그인, 공식 Viewer의 예시, 개인 키를 이용한 API 조회는 각각 별도 단계입니다. 세 클라이언트의 **개인 인증키 실호출은 미검증**입니다. `WAISOD_AUTHORIZATION`에는 제공자 안내에 따라 준비한 Authorization 헤더 전체 값을 넣으며, 코드가 `Bearer ` 접두어를 자동 추가하지 않습니다. 키 발급·User Key 갱신·JWT 생성은 이 도구가 수행하지 않습니다. 필요한 상품 권한, 등록 IP, 두 환경변수의 설정법은 [WAISOD.md](WAISOD.md)를 따르세요.

원래 요청한 티커 변경 이력은 요청·응답 필드만 확인됐고 실제 HTTP 메서드·요청 경로가 보이지 않았으므로 `waisod-ticker-history`는 참고 항목입니다. 문서 URL에서 API 경로를 추정해 호출하지 않습니다.

## 4. 참고 출처 82개와 WAISOD 문서 143개

[전체 출처 목록](sources.json)의 `reference` **82개**는 공식 문서, 포털, 파일 다운로드, 계약형 피드 등을 안내하는 항목입니다. 조회 명령이 구현됐거나 현재 데이터가 반환된다는 뜻이 아닙니다. 이 중 **79개는 `auth`가 없거나 `null`**이므로, 이를 “개인 키 없음”으로 읽으면 안 됩니다. 인증 정보가 미기록된 항목은 `access`, 설명, 공식 문서에서 별도로 확인해야 합니다.

예를 들어 열린재정·GCP 가격 API는 키 설정 검토가 필요하고, Banxico 설명에는 사용자 토큰이 명시돼 있습니다. 거래소 피드에는 별도 계약·시장 라이선스가 적용될 수 있습니다. 공개 포털·PDF·다운로드 링크도 모두 실행 가능한 REST API로 취급하지 않습니다. [참고 출처 안내](GLOBAL-SOURCES.md)를 함께 보세요.

[WAISOD 카탈로그](WAISOD-CATALOG.md)의 **9개 분류·143개 항목은 문서 링크**입니다. 143개의 API가 활성화됐거나 개인 키 없이 호출된다는 뜻이 아니며, 허브의 37개 실행 명령 수와 별도로 집계합니다. 새 카탈로그의 각 문서와 기존 Viewer 기반 세 클라이언트의 계약이 같다고 가정하지 않습니다.

개인 키가 없어도 데이터의 이용 조건은 남습니다. 예를 들어 참고 출처인 [ExchangeRate-API Open Access 공식 문서](https://www.exchangerate-api.com/docs/free)는 API 키가 필요 없지만 출처 표시가 필요하고, 호출량이 제한되며, 재배포는 허용하지 않는다고 설명합니다. 이 문서 확인은 해당 서비스의 실제 호출 성공이나 이 저장소의 클라이언트 구현을 뜻하지 않습니다. 이 저장소의 MIT 라이선스도 공급자 데이터의 재배포 권한을 부여하지 않습니다.

## 5. 로컬 사례·뉴스·컴퓨팅은 별도 분류

| 명령 | 실행 예시 | 데이터와 확인 범위 |
|---|---|---|
| `sovereign-events` | `python datahub.py sovereign-events ALL` | 로컬 JSON에 수록한 선별된 과거 지급중단·IMF·채무조정 사례. 원격 조회나 자동 갱신이 아님. [설명](SOVEREIGN.md) |
| `waedge-news` | `python datahub.py waedge-news --limit 3` | 공식 RSS의 제목·링크·UTC 발행 시각·분류. 기사 본문·시세·재무값은 포함하지 않음. [설명](WAEDGE.md) |
| `azure-gpu` | `python datahub.py azure-gpu Standard_NC4as_T4_v3 eastus` | 현재 VM·시간 정가표. GPU 한 장의 가격, 일별 과거 이력 또는 실제 청구액이 아님. [설명](MARKET-COMPUTE.md) |
| `hardware-ppi` | `python datahub.py hardware-ppi storage 2024 2024` | BLS 저장장치 생산자물가지수. 개별 부품·GPU 판매가가 아님. [설명](MARKET-COMPUTE.md) |

뉴스·컴퓨팅 원격 조회의 검사 결과는 전체 범위 점검에 담되, 개인 키 없는 금융 API 성공 수에는 넣지 않습니다. 이번 [전체 범위 보고서](access_checks.json)의 결과는 다음과 같습니다. 모두 첫 검사에 성공했습니다.

| 명령 | 반환 행 수 | 반환된 관측 기간·시각 | 검사 시각(KST) |
|---|---:|---|---|
| `waedge-news --limit 3` | 3 | 2026-12-28 14:05:08 ~ 14:30:00 KST 발행 뉴스 메타데이터 | 2026-12-28 15:20:02 |
| `azure-gpu Standard_NC4as_T4_v3 eastus` | 9 | 2026-12-28 15:19:58 KST에 조회한 동일 SKU의 요금 항목 | 2026-12-28 15:20:02 |
| `hardware-ppi storage 2024 2024` | 12 | 2024-01 ~ 2024-12 | 2026-12-28 15:20:01 |

RSS 3행은 수치값이 없는 뉴스 메타데이터입니다. Azure 9행은 GPU 모델 9종이나 9개 날짜의 가격 이력이 아닙니다. 로컬 `sovereign-events`는 보고서에 `local_only`로 표시하며 원격 점검에서 제외했습니다. 로컬 자료를 읽을 수 있다는 사실을 실서버 조회 성공으로 세지 않습니다.

## 6. 저장된 결과 읽기와 직접 다시 확인하기

다음 명령은 저장된 보고서를 읽으며 네트워크 요청을 보내지 않습니다.

```sh
python check_access.py
```

현재 실행 환경에서 금융·경제 대표 요청을 다시 보내고, 개인 점검 파일로 저장하려면:

```sh
python check_access.py --live --scope finance --output access_checks.local.json
```

뉴스·컴퓨팅의 원격 조회와 로컬·개인 설정 항목의 분류까지 포함하는 전체 범위 점검:

```sh
python check_access.py --live --scope all --output access_checks.local.json
```

개인 점검은 `access_checks.local.json`처럼 별도 파일로 남기세요. 공유 기준 보고서인 `access_checks.json`을 바꾸면 `catalog --verified`의 판단 근거도 달라집니다. 범위를 좁힌 점검 결과를 전체 기준 보고서 위에 덮어쓰지 않습니다. 개인 설정이 필요한 11개 명령은 전체 범위 점검에서도 자동 인증 조회하지 않습니다.

점검은 [프로필](access_profiles.json)에 명시된 **기간·국가·계열·종목이 제한된 대표 요청**을 실행합니다. 응답 파싱과 반환 행·수치값을 확인하지만 다음 사항은 별도입니다.

- **현재 환경의 접근 성공:** 지역 제한, 공급자 차단, 네트워크 상태, 응답 변경으로 다른 환경이나 다음 실행에서는 실패할 수 있습니다. 실패를 임의로 인증 필요로 재분류하거나 다른 공급자 데이터로 채우지 않습니다.
- **조회 시각과 데이터 시점:** `checked_at`은 점검 시각이고 `period`는 반환된 관측 시점입니다. 과거 자료의 성공이 최신 자료, 모든 과거 기간, 실시간 시세를 보장하지 않습니다. 비어 있는 응답도 데이터 조회 성공으로 올리지 않습니다.
- **전송 방식:** BIS·일본 국채·호주 현금금리처럼 공식 파일을 내려받아 필터링하는 명령도 있습니다. 개인 키 없는 원격 조회 전체가 REST API인 것은 아닙니다.
- **브라우저와 CLI:** 이 보고서는 로컬 Python CLI의 점검입니다. 호스팅된 웹앱의 CORS, 브라우저 허용 출처, 저장본 갱신 여부는 별도로 확인해야 합니다.
- **공유하는 내용:** 접근성 보고서에는 검사 조건·상태·행 수 등 요약을 남기며, 조회한 원시 시장 데이터나 개인 키를 추가하지 않습니다. 기존 웹앱에 수록된 날짜 표시 저장본은 별도 자료이며, 이번 점검으로 갱신됐다고 보지 않습니다.

단위 테스트·합성 응답 검증과 실제 네트워크 조회 기록도 구분합니다. 상세 이력은 [VERIFICATION.md](VERIFICATION.md), 데이터별 해석과 이용 조건은 [GLOBAL-SOURCES.md](GLOBAL-SOURCES.md), [MARKET-COMPUTE.md](MARKET-COMPUTE.md), [WAISOD.md](WAISOD.md)에 있습니다.
