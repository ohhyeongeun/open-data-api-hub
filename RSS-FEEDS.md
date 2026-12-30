# 금융·경제 RSS/Atom 피드

[195개 피드 일괄 구독 OPML](financial_feeds.opml) · [금융위 유관기관 추가 피드](FSC-INSTITUTIONS.md) · [피드 목록 JSON](financial_feeds.json) · [CLI 조회 점검](financial_feed_checks.json) · [전체 사용법](README.md) · [접근 방식 안내](ACCESS.md)

**개인 API 키 없이 읽는 공식 피드 195개**를 등록했습니다. 아시아·유럽·아프리카·북미·남미·오세아니아와 국제기구의 **발표 메타데이터 191개, 발표 달력 1개, 구조화된 환율 피드 3개**입니다. RSS 리더에서는 OPML 파일로 한 번에 구독하고, Python CLI에서는 발표 목록과 실제 환율 수치를 각각 조회할 수 있습니다.

등록 범위: 뉴욕연은 공개시장운영 피드는 조사 당시 HTTP 503을 반환해 참고 항목으로 남겼으며 활성 목록과 OPML에서 제외했습니다. **KDI Economic Bulletin은 HTTP 200이어도 RSS/Atom이 아닌 자체 `<response>` XML**이어서 이번 일반 피드 목록에 포함하지 않았습니다. 구체적인 근거는 [등록 정보](financial_feeds.json)에 있습니다.

## 1. 바로 구독하거나 조회하기

### RSS 리더에서 일괄 구독

1. [financial_feeds.opml](financial_feeds.opml)을 내려받습니다.
2. 사용하는 RSS 리더의 가져오기 기능에서 OPML/XML 파일을 선택합니다.
3. 필요한 기관만 남기거나, 아래 표의 공식 피드 주소를 개별 구독합니다.

OPML에는 활성 피드 **195개**만 들어 있습니다. 외부 RSS 리더는 공급자가 피드에 담은 설명·요약을 자체 방식으로 표시할 수 있습니다. 이 저장소의 CLI가 반환하는 내용은 아래에서 설명하는 메타데이터 또는 명시된 환율 필드입니다.

### CLI에서 바로 실행

저장소 디렉터리에서 실행합니다. Python 3.10 이상과 인터넷 연결이 필요합니다.

```sh
# 저장된 실호출 점검에서 성공한 피드 목록
python datahub.py feeds --verified

# 한국은행 경제통계 발표 3개
python datahub.py finance-rss bok-stats --limit 3

# 미국 고용상황 발표 3개
python datahub.py finance-rss bls-employment --limit 3

# ECB 피드가 제공하는 EUR 1단위당 USD 기준환율
python datahub.py rss-rates ecb-fx-usd

# 캐나다은행 피드의 외화 1단위당 CAD 환율
python datahub.py rss-rates boc-fx
```

`feeds`는 등록 정보와 저장된 점검 결과를 읽으며 새 네트워크 요청을 보내지 않습니다. `finance-rss`와 `rss-rates`는 선택한 공식 피드를 실제로 조회합니다. 두 조회 명령으로 구독 주소 195개에 접근할 수 있습니다.

## 2. 최초 등록 피드 21개 (추가 목록은 7~11절)

아래 피드는 모두 **개인 키·로그인 설정 없이** 조회하도록 등록돼 있습니다. 구독 열은 실제 공식 RSS/Atom 주소로 연결됩니다. 분류 문자열은 `feeds --category`에서 그대로 사용할 수 있습니다. 점검 행 수는 **2026-12-28 15:33:35 KST에 갱신한 최종 RSS 검사 보고서** 기준입니다. 발표·일정은 `--limit 3`, 환율은 현재 피드 전체를 조회했으며 제공자가 담은 전체 항목 수와는 다를 수 있습니다.

| 피드 ID | 지역 | 분류 | 담긴 내용 | 공식 구독 주소 | CLI 점검 행 수 |
|---|---|---|---|---|---:|
| `bok-stats` | KR | `statistics` | 한국은행 경제통계 발표 제목·원문 링크 | [RSS](https://www.bok.or.kr/portal/bbs/B0000501/news.rss?menuNo=201264) | 3 |
| `bok-policy` | KR | `monetary_policy` | 한국은행 통화정책 관련 발표 | [RSS](https://www.bok.or.kr/portal/bbs/P0000559/news.rss?menuNo=200690) | 3 |
| `bok-minutes` | KR | `monetary_policy` | 금융통화위원회 의사록 게시 알림 | [RSS](https://www.bok.or.kr/portal/bbs/B0000245/news.rss?menuNo=200789) | 3 |
| `fed-monetary` | US | `monetary_policy` | 미 연준 통화정책 발표 | [RSS](https://www.federalreserve.gov/feeds/press_monetary.xml) | 3 |
| `fed-press` | US | `institutional_news` | 미 연준 보도자료 | [RSS](https://www.federalreserve.gov/feeds/press_all.xml) | 3 |
| `bls-cpi` | US | `statistics` | 미국 소비자물가지수 발표 | [Atom](https://www.bls.gov/feed/cpi.rss) | 3 |
| `bls-employment` | US | `statistics` | 미국 고용상황 발표 | [Atom](https://www.bls.gov/feed/empsit.rss) | 3 |
| `bls-latest` | US | `statistics` | 미국 주요 경제지표 발표 알림 | [RSS](https://www.bls.gov/feed/bls_latest.rss) | 1 |
| `bea-news` | US | `statistics` | 미국 GDP·소득·무역 등 발표 | [RSS](https://apps.bea.gov/rss/rss.xml) | 3 |
| `sec-press` | US | `regulation` | 미국 SEC의 규제·집행 등 기관 보도자료 | [RSS](https://www.sec.gov/news/pressreleases.rss) | 3 |
| `ecb-press` | EU | `institutional_news` | ECB 발표·연설·인터뷰 | [RSS](https://www.ecb.europa.eu/rss/press.html) | 3 |
| `ecb-statistics` | EU | `statistics` | ECB 통계 발표 | [RSS](https://www.ecb.europa.eu/rss/statpress.html) | 3 |
| `ecb-fx-usd` | EU | `fx` | EUR 1단위당 USD 기준환율 수치 | [RSS](https://www.ecb.europa.eu/rss/fxref-usd.html) | 5 |
| `boj-stats` | JP | `statistics` | 일본은행 통계 발표 | [RSS](https://www.boj.or.jp/en/rss/statistics.xml) | 3 |
| `boj-news` | JP | `institutional_news` | 일본은행 새 소식 | [RSS](https://www.boj.or.jp/en/rss/whatsnew.xml) | 3 |
| `rba-policy` | AU | `monetary_policy` | 호주중앙은행 정책·보도자료 | [RSS](https://www.rba.gov.au/rss/rss-cb-media-releases.xml) | 1 (재검 성공) |
| `rba-fx` | AU | `fx` | AUD 1단위당 외화 환율 수치 | [RSS](https://www.rba.gov.au/rss/rss-cb-exchange-rates.xml) | 20 |
| `boc-fx` | CA | `fx` | 외화 1단위당 CAD 환율 수치 | [RSS](https://www.bankofcanada.ca/valet/fx_rss/) | 24 |
| `bis-press` | international | `institutional_news` | BIS 국제금융 보도자료 | [RSS](https://www.bis.org/doclist/all_pressrels.rss) | 3 |
| `bis-statistics` | international | `release_calendar` | BIS의 과거·미래 통계 발표 일정 | [RSS](https://data.bis.org/feed.xml) | 3 |
| `imf-sdmx-updates` | international | `data_updates` | IMF SDMX 데이터·구조 등록, 변경, 삭제 알림 | [RSS](https://sdmxcentral.imf.org/rss.xml) | 3 |

주소는 각 기관의 공식 안내에서 확인했습니다: [한국은행](https://www.bok.or.kr/static/view/popup/rss_popup.html), [미 연준](https://www.federalreserve.gov/feeds/feeds.htm), [BLS](https://www.bls.gov/feed/), [BEA 공식 홈페이지의 RSS 링크](https://www.bea.gov/), [SEC](https://www.sec.gov/newsroom/press-releases), [ECB](https://www.ecb.europa.eu/home/html/rss.en.html), [일본은행](https://www.boj.or.jp/en/tips.htm), [호주중앙은행](https://www.rba.gov.au/updates/rss-feeds.html), [캐나다은행](https://www.bankofcanada.ca/rss-feeds/), [BIS 보도자료](https://www.bis.org/rss), [BIS 발표 달력](https://data.bis.org/help/tools), [IMF SDMX Central 매뉴얼](https://dsbb.imf.org/content/pdfs/IMFSDMXCentralUserGuide.pdf).

## 3. 발표·일정·환율을 구분해서 쓰기

| `data_kind` | 피드 수 | 명령 | 반환 내용과 의미 |
|---|---:|---|---|
| `release_metadata` | 17 | `finance-rss` | 제목, 원문 링크, 항목 ID, 게시·갱신 시각, 분류. `value`와 `unit`은 `null` |
| `calendar_metadata` | 1 | `finance-rss` | 통계 발표 일정. 날짜는 발표 예정 시각이며 미래 항목도 포함 |
| `fx_rates` | 3 | `rss-rates` | 문서화된 RSS-CB 구조의 환율 값, 통화 방향, 단위, 제공자 날짜 정보 |

일반 피드 파서는 **RSS 2.0, RSS 1.0/RDF, Atom 1.0을 XML 구조로 판별**합니다. URL의 확장자에 기대지 않습니다. 예를 들어 BLS의 `cpi.rss`와 `empsit.rss`는 실제로 Atom입니다.

### 발표 메타데이터

`finance-rss`는 제목·링크·식별자·날짜·분류를 반환합니다. 기사·보고서 전문을 따라가서 수집하지 않으며, 피드의 `description`·`content`나 그 안의 숫자를 결과에 넣지 않습니다. 따라서 다음과 같이 해석해야 합니다.

- 한국은행 통계 발표 목록은 ECOS의 수치 시계열이 아닙니다.
- BLS의 CPI·고용 발표 피드는 발표 확인용입니다. 지수·고용 수치 시계열은 기존 `bls` 명령 등 해당 통계 API를 사용합니다.
- BEA의 자체 `data`, `current`, `previous`, `percentChange` 확장 필드는 일반 뉴스 파서에서 경제지표 값으로 해석하지 않습니다. 오래된 발표도 들어 있을 수 있습니다.
- SEC 피드는 **기관 보도자료**입니다. 개별 기업의 EDGAR 제출 공시 피드가 아닙니다.
- IMF 피드는 **SDMX 등록·구조 변경 알림**입니다. IMF 보도자료나 경제지표 관측값 자체가 아닙니다.

잘못된 날짜·링크를 보완해 만들지 않습니다. 사용할 수 없는 항목과 중복 항목의 제외 건수는 `metadata.skipped_entries`에 남깁니다. 예를 들어 BEA 조사에서는 scheme이 없는 모호한 링크가 관찰됐으며, 이를 임의 주소로 바꾸는 대신 해당 항목을 제외합니다.

### BIS 발표 달력

`bis-statistics`에는 과거 일정과 미래 예정일이 함께 있습니다. 출력의 `data_kind="calendar_metadata"`, `timestamp_semantics="scheduled_release"`, `scheduled_at`을 확인하세요. 미래 날짜가 있다는 사실은 해당 통계가 이미 발표됐다는 뜻이 아닙니다.

날짜 내림차순으로 정렬하므로 `--limit 3`이 “지금부터 가장 가까운 다음 세 일정”을 뜻하지는 않습니다. 서로 다른 일정이 같은 데이터셋 URL을 사용할 수 있어, 제공자의 GUID를 우선 식별자로 보존합니다. [공식 달력 설명](https://data.bis.org/help/tools)도 예정일과 지난 발표를 구분합니다.

### 실제 환율 수치

```sh
python datahub.py rss-rates ecb-fx-usd
python datahub.py rss-rates rba-fx
python datahub.py rss-rates boc-fx
python datahub.py --format csv rss-rates boc-fx
```

| 피드 | 값의 방향 | 출력 단위 | `period`의 근거 |
|---|---|---|---|
| `ecb-fx-usd` | EUR 1단위당 USD | `USD/EUR` | 피드 `dc:date`. `date_basis="feed_dc_date"`이며 별도의 거래·평가 시각으로 단정하지 않음 |
| `rba-fx` | AUD 1단위당 대상 외화 | 예: `USD/AUD` | `cb:observationPeriod/cb:period`의 날짜. 날짜에 없는 시각·시간대를 추가하지 않음 |
| `boc-fx` | 대상 외화 1단위당 CAD | 예: `CAD/USD` | `cb:observationPeriod`에 명시된 관측 기간. 별도의 피드 게시 시각과 구분 |

호주와 캐나다의 원문 필드 이름이 비슷해도 환율 방향은 다릅니다. 캐나다는 [공식 환율 정의](https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/)에 맞춰 외화 1단위당 CAD로 표시하며 숫자를 임의로 역수 변환하지 않습니다. 출력의 `base_currency`, `quote_currency`, `unit`을 함께 확인하세요.

RBA의 `targetCurrency="XXX"`는 무역가중지수(TWI)여서 통화쌍 출력에서 제외하고 `skipped_non_currency_count`에 기록합니다. `XDR`은 특별인출권입니다. 실제 CLI 점검에서 RBA는 통화쌍 20개를 반환하고 TWI 1개를 제외했으며, BoC는 24개, ECB는 5개의 수치값을 반환했습니다. 세 피드 합계 49개 수치값을 확인했고, 실행 조건과 기간은 아래 점검 표에 있습니다.

세 피드는 제공자가 현재 피드에 담은 범위를 반환합니다. 과거 전체 이력이나 거래 가능한 매수·매도 호가를 보장하지 않습니다. 환율 값은 정밀도를 보존하는 숫자 문자열이며, 제공자 단위·기간이 명확하지 않으면 다른 숫자로 추정하지 않습니다.

## 4. 목록·기간·분류 필터

```sh
# 실제 환율 피드만 보기
python datahub.py feeds --kind fx_rates

# 한국의 통계 발표 피드만 보기
python datahub.py feeds --region KR --category statistics

# 검증된 통화정책 발표 피드만 보기
python datahub.py feeds --category monetary_policy --verified

# 2026년 12월 이후 피드 항목 중 최근 10개
python datahub.py finance-rss fed-monetary --since 2026-12-01 --limit 10

# 항목 자체의 분류에 Monetary가 들어 있는 발표
python datahub.py finance-rss fed-press --category Monetary --limit 10

# 반환된 환율 관측 기간에 날짜 필터 적용
python datahub.py rss-rates ecb-fx-usd --since 2026-12-01
```

`feeds --category`는 표에 있는 **등록 분류의 정확한 일치**를 확인합니다. `finance-rss --category`는 공급자가 개별 항목에 붙인 분류를 대소문자 구분 없이 **부분 검색**합니다. 공급자가 항목 분류를 제공하지 않으면 이 필터의 결과가 비어 있을 수 있습니다. 제목이나 본문 검색 옵션은 아닙니다.

`finance-rss --limit`의 기본값은 20이며 허용 범위는 1~100입니다. `--since YYYY-MM-DD`는 출력 `period`의 날짜를 기준으로 해당 날짜를 포함해 걸러냅니다. 시간대가 있는 값은 UTC 정규화 후의 날짜를 쓰고, 날짜만 있는 값은 원본 날짜를 씁니다. 이미 받은 피드에서 걸러낼 뿐, 서버에서 더 오래된 이력을 추가로 요청하지 않습니다. 필터 결과가 비어 있는 것과 연결 실패는 구분합니다.

`feeds --region`에 사용하는 지역은 `KR`, `US`, `JP`, `EU`, `AU`, `CA`, `international`입니다. `feeds --verified`는 저장된 동일 피드·동일 인수의 점검 결과를 사용하며, 다음 호출의 성공을 보장하지는 않습니다.

## 5. 날짜와 실호출 점검 읽기

시각에 시간대가 있으면 출력에서 UTC로 정규화하고, 날짜만 있는 값은 날짜 정밀도를 유지합니다. 분 단위 시각은 초를 추가하지 않고 `date_precision="minute"`으로 보존합니다. RSS의 `pubDate`·`dc:date`, Atom의 `published`·`updated`, 환율의 관측 기간은 서로 다른 의미일 수 있습니다.

Atom은 유효한 `published`·`updated` 중 더 늦은 시각을 정렬·필터 기준으로 쓰며, 두 시각이 있으면 메타데이터에 각각 보존합니다. `period`가 최초 게시일이라고 가정하지 말고 `date_basis`, `published_at`, `updated_at`, `date_precision`, `timestamp_semantics`를 함께 확인하세요. 환율 피드는 위 표의 제공자별 기간 근거를 사용합니다.

<!-- RSS_FEED_CHECK_RESULTS_START -->
**최초 21개 RSS CLI 점검: 2026-12-28 15:33:35 KST.** [실행 보고서](financial_feed_checks.json)에서 **21개 피드 모두** 정상화된 결과를 반환했습니다. 첫 전수 점검은 15:32:13에 끝났으며 20개가 성공했습니다. 나머지 `rba-policy`는 분 단위 날짜 형식을 지원하도록 파서를 보완한 뒤 한 차례 재검에서 성공했습니다.

이번 표의 범위는 RSS 피드 21개입니다. 개별 검사 시각을 보존하므로, 보고서의 최종 갱신 시각을 모든 피드나 기존 API의 동시 실행 시각으로 읽지 않습니다.

| 종류 | 성공 / 대상 | 반환 행 수 | 검사 조건 |
|---|---:|---:|---|
| 발표·변경 알림 메타데이터 | 17 / 17 | 47 | 피드마다 `finance-rss FEED_ID --limit 3` |
| BIS 발표 달력 | 1 / 1 | 3 | `finance-rss bis-statistics --limit 3` |
| 구조화된 환율 | 3 / 3 | 49 | `rss-rates FEED_ID`, 날짜 필터 없이 현재 피드 조회 |

발표·일정의 성공 결과 **50행은 수치값이 없는 메타데이터**이며, 환율의 성공 결과 **49행은 실제 수치 관측값**입니다. `bls-latest`와 `rba-policy`는 각각 1행을 반환했고, 나머지 메타데이터 피드는 지정한 최대 3행을 반환했습니다.

| 환율 피드 | 수치 행 수 | 반환된 `period` 범위 | 검사 시각(KST) |
|---|---:|---|---|
| `ecb-fx-usd` | 5 | `2026-12-18T13:15:00+00:00` ~ `2026-12-24T13:15:00+00:00` | 2026-12-28 15:32:09 |
| `rba-fx` | 20 | `2026-12-24` | 2026-12-28 15:32:10 |
| `boc-fx` | 24 | `2026-12-24T21:30:00+00:00` | 2026-12-28 15:32:13 |

위 `period`는 반환값 그대로이며, 시간대가 있는 값은 UTC입니다. RBA처럼 날짜만 있는 값에 시각을 추가하지 않습니다. BIS 달력의 검사 결과 3행은 모두 **2027-05-27 19:00 KST의 예정 일정**입니다. 이를 2026년의 최신 발표 뉴스로 세지 않습니다.

`rba-policy`의 첫 실패는 제공자 장애가 아니라 **초가 없는 유효한 ISO 분 단위 시각을 초기 파서가 지원하지 못한 문제**였습니다. 해당 정밀도를 보존하도록 수정했고 다음 기록을 남겼습니다.

| 검사 시각(KST) | 결과 | 기록 |
|---|---|---|
| 2026-12-28 15:32:04 | 첫 CLI 파싱 실패 | HTTP 200인 공식 피드의 분 단위 날짜 형식을 처리하지 못함 |
| 2026-12-28 15:33:35 | 한 차례 재검 성공, 1행 | 반환 `period`: `2026-12-10T05:45+00:00`, 분 단위 정밀도 유지 |

이전 실패는 보고서의 `previous_checks`에 보존하고 `feeds` 출력에도 `prior_failure: true`로 표시합니다. 개인 키를 추가하거나 원문 날짜에 임의의 초를 넣어 해결한 것이 아닙니다.
<!-- RSS_FEED_CHECK_RESULTS_END -->

점검 시각은 데이터를 확인한 시각이고, 반환된 `period`는 제공자의 게시·갱신·관측·예정 시점입니다. 최신 접속이 성공했다고 피드의 모든 항목이 최신 자료이거나 일정이 이미 실현됐다고 해석하지 않습니다. 현재 실행 환경에서의 접속 성공은 다른 지역·브라우저의 접속 정책이나 CORS 허용 여부와도 별개입니다.

### 직접 다시 점검하기

발표·일정 메타데이터는 새 `releases` 범위에서, 실제 환율은 `finance` 범위에서 점검합니다.

```sh
# 발표·일정 피드만 실제 조회
python check_access.py --live --scope releases --provider finance-rss --output rss_checks.local.json

# 수치 환율 피드만 실제 조회
python check_access.py --live --scope finance --provider rss-rates --output rss_rate_checks.local.json

# 두 종류를 함께 실제 조회
python check_access.py --live --scope all --provider finance-rss --provider rss-rates --output rss_checks.local.json
```

위 명령은 새 요청을 보내며 결과를 개인 점검 파일에 기록합니다. 일부 피드만 점검한 파일로 공유 기준인 `access_checks.json`을 덮어쓰면 다른 클라이언트의 저장된 근거가 빠질 수 있으므로 별도 파일을 사용하세요. `python check_access.py --scope releases --provider finance-rss`처럼 `--live` 없이 실행하면 저장된 결과만 읽습니다.

## 6. 참고·제외 항목과 사용 범위

| 항목 | 상태 | 이유 |
|---|---|---|
| `nyfed-pomo` | 참고 전용, 실행·OPML 제외 | [공식 공개시장운영 안내](https://www.newyorkfed.org/markets/pomo_landing.html)의 피드 링크는 확인했으나 실제 요청은 HTTP 503. 이를 인증키가 필요하다는 뜻으로 분류하지 않음 |
| KDI Economic Bulletin | 일반 피드 등록에서 제외 | [공식 자료 목록](https://www.kdi.re.kr/eng/research/reportList?pub_cd=P&pub_cd=R)의 응답이 RSS/Atom이 아닌 자체 XML. 별도 어댑터가 필요 |

개인 키가 필요 없다는 사실은 원문·데이터의 무제한 재배포 권한을 뜻하지 않습니다. 이 저장소는 고정된 공식 주소의 읽기 전용 조회와 메타데이터·명시된 환율 필드의 해석을 제공합니다. 코드의 MIT 라이선스와 기관별 자료 이용 조건은 구분해야 합니다. SEC 기업 공시를 별도로 연동할 경우에는 [공식 EDGAR 자동 접근 안내](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)의 User-Agent·요청 빈도 정책을 확인하세요.

공유하는 검증 보고서는 피드 ID·실행 인수·상태·검사 시각·행 수·기간 등 요약입니다. 실제 환율 관측값, 피드 기사 본문, 개인 키·연락처를 검증 자료에 추가하지 않습니다. 파서·목록의 자동 테스트 이력은 [VERIFICATION.md](VERIFICATION.md), 다른 데이터의 인증 설정은 [ACCESS.md](ACCESS.md), WAISOD 상품 권한은 [WAISOD.md](WAISOD.md)를 참조하세요.

## 7. 금융위원회(FSC) 국내·해외 유관기관 추가 피드 (+11개 활성 / +6개 참고)

금융위원회 유관기관 디렉터리(`pa070101`~`pa070204`) 조사 결과를 바탕으로 **CLI 실파싱을 통과한 활성 피드 11개**를 `financial_feeds.json`과 `financial_feeds.opml`(당시 총 32개)에 추가했습니다. HTTP 503 또는 CLI 표준 날짜 메타데이터가 없는 6개 피드(`fsc-press`, `amf-all`, `amf-releases`, `amf-warnings`, `fsa-jp-news`, `msit-photo`)는 `reference`로 분류해 OPML에서 제외했습니다. 상세 목록과 API 매핑은 [FSC-INSTITUTIONS.md](FSC-INSTITUTIONS.md)를 참고하세요.

| 피드 ID | 지역 | 분류 | 기관·피드명 | 공식 구독 주소 |
|---|---|---|---|---|
| `occ-news` | US | `regulatory` | 미국 통화감독청(OCC) 보도자료 | [RSS/Atom](https://www.occ.gov/rss/occ_news.xml) |
| `occ-bulletins` | US | `regulatory` | 미국 통화감독청(OCC) 감독 회람 | [RSS/Atom](https://www.occ.gov/rss/occ_bulletins.xml) |
| `cftc-press` | US | `regulatory` | 미국 CFTC 보도자료 | [RSS/Atom](https://www.cftc.gov/RSS/RSSGP/rssgp.xml) |
| `cftc-enforcement` | US | `regulatory` | 미국 CFTC 집행·제재 발표 | [RSS/Atom](https://www.cftc.gov/RSS/RSSENF/rssenf.xml) |
| `nyfed-tsy` | US | `market_operations` | 뉴욕연은 미 국채 운용 피드 | [RSS/Atom](https://markets.newyorkfed.org/rss/feeds/tsy) |
| `boe-insights` | GB | `policy` | 영란은행(BoE) Bank Insights | [RSS/Atom](https://www.bankofengland.co.uk/rss/bank-insights) |
| `riksbank-press` | SE | `policy` | 스웨덴 중앙은행(Riksbank) 보도자료 | [RSS/Atom](https://www.riksbank.se/en-gb/rss/press-releases/) |
| `osc-headlines` | CA | `regulatory` | 캐나다 온타리오증권위(OSC) 주요 뉴스 | [RSS/Atom](https://feeds.feedburner.com/rss_osc_headlines_en) |
| `osc-alerts` | CA | `regulatory` | 캐나다 온타리오증권위(OSC) 투자자 경보 | [RSS/Atom](https://feeds.feedburner.com/rss_osc_investor_alerts_en) |
| `mof-jp-news` | JP | `policy` | 일본 재무성(MOF) 영문 소식 | [RSS/Atom](https://www.mof.go.jp/english/news.rss) |
| `hk-ia-news` | HK | `regulatory` | 홍콩 보험감독청(IA) 영문 뉴스 | [RSS/Atom](https://www.ia.org.hk/en/rss/rss_news_en.xml) |

## 8. 개발은행·중앙은행·금융안정기구 추가 피드 24개

2026-12-30에 아래 24개와 7절의 11개를 각 3건까지 조회해 총 103건을 확인했습니다. 2절의 21개는 12월 28일 점검 기록을 유지합니다. 아래 피드는 발표 제목, 원문 링크와 날짜를 제공합니다. 사업 금액이나 입찰 마감일은 원문에서 확인하세요.

```sh
python datahub.py feeds --verified --region KR
python datahub.py finance-rss adb-approved --limit 3
python datahub.py finance-rss aiib-procurement --limit 3
python datahub.py finance-rss bok-press --limit 3
```

한국은행 전체 보도자료는 분야별 구독과 겹칠 수 있습니다. AIIB 뉴스와 조달 공고는 영문 날짜를 일 단위로 표시합니다. AIIB 승인·제안·특별기금 피드는 사업 게시일이 1970-01-01로 표시돼 제외했습니다.

| ID | 기관 및 내용 | 분류 | 공식 링크 |
|---|---|---|---|
| `adb-news` | 아시아개발은행 보도자료 | `press` | [피드](https://feeds.feedburner.com/adb_news) · [기관](https://www.adb.org/rss) |
| `adb-approved` | 아시아개발은행 승인 사업 | `projects` | [피드](https://feeds.feedburner.com/approved-projects) · [기관](https://www.adb.org/rss) |
| `adb-publications` | 아시아개발은행 발간물 | `research` | [피드](https://feeds.feedburner.com/adb_publications) · [기관](https://www.adb.org/rss) |
| `adb-research` | 아시아개발은행 연구 보고서 | `research` | [피드](https://feeds.feedburner.com/research-publications) · [기관](https://www.adb.org/rss) |
| `aiib-news` | 아시아인프라투자은행 뉴스 | `press` | [피드](https://www.aiib.org/en/rss/aiib-news-rss.xml) · [기관](https://www.aiib.org/en/rss/index.html) |
| `aiib-procurement` | 아시아인프라투자은행 사업 조달 공고 | `procurement` | [피드](https://www.aiib.org/en/rss/aiib-project-procurements-rss.xml) · [기관](https://www.aiib.org/en/rss/index.html) |
| `bok-press` | 한국은행 전체 보도자료 | `press` | [피드](https://www.bok.or.kr/portal/bbs/B0000552/news.rss?menuNo=200690) · [기관](https://www.bok.or.kr/static/view/popup/rss_popup.html) |
| `bok-weekly` | 한국은행 주간보도계획 | `press` | [피드](https://www.bok.or.kr/portal/bbs/P0001726/news.rss?menuNo=200039) · [기관](https://www.bok.or.kr/static/view/popup/rss_popup.html) |
| `bok-clarifications` | 한국은행 언론보도 해명자료 | `press` | [피드](https://www.bok.or.kr/portal/bbs/P0000560/news.rss?menuNo=200040) · [기관](https://www.bok.or.kr/static/view/popup/rss_popup.html) |
| `bok-notices` | 한국은행 공지사항 | `announcements` | [피드](https://www.bok.or.kr/portal/bbs/P0000561/news.rss?menuNo=200037) · [기관](https://www.bok.or.kr/static/view/popup/rss_popup.html) |
| `bok-speeches` | 한국은행 주요연설문 | `speeches` | [피드](https://www.bok.or.kr/portal/bbs/P0002575/news.rss?menuNo=200041) · [기관](https://www.bok.or.kr/static/view/popup/rss_popup.html) |
| `bbk-research` | 독일연방은행 토론 논문 | `research` | [피드](https://www.bundesbank.de/service/rss/en/633292/feed.rss) · [기관](https://www.bundesbank.de/en/homepage/rss) |
| `bbk-latest` | 독일연방은행 최신 소식 | `news` | [피드](https://www.bundesbank.de/service/rss/en/633306/feed.rss) · [기관](https://www.bundesbank.de/en/homepage/rss) |
| `bbk-operations` | 독일연방은행 공개시장운영 잔액 공지 | `market_operations` | [피드](https://www.bundesbank.de/service/rss/en/878806/feed.rss) · [기관](https://www.bundesbank.de/en/homepage/rss) |
| `bbk-topics` | 독일연방은행 주요 주제 | `news` | [피드](https://www.bundesbank.de/service/rss/en/633312/feed.rss) · [기관](https://www.bundesbank.de/en/homepage/rss) |
| `bbk-speeches` | 독일연방은행 연설 | `speeches` | [피드](https://www.bundesbank.de/service/rss/en/633296/feed.rss) · [기관](https://www.bundesbank.de/en/homepage/rss) |
| `boe-news` | 영란은행 뉴스 | `news` | [피드](https://www.bankofengland.co.uk/rss/news) · [기관](https://www.bankofengland.co.uk/rss) |
| `boe-speeches` | 영란은행 연설 | `speeches` | [피드](https://www.bankofengland.co.uk/rss/speeches) · [기관](https://www.bankofengland.co.uk/rss) |
| `boe-statistics` | 영란은행 통계 발표 | `statistics` | [피드](https://www.bankofengland.co.uk/rss/statistics) · [기관](https://www.bankofengland.co.uk/rss) |
| `boe-prudential` | 영란은행 건전성 규제 자료 | `regulatory` | [피드](https://www.bankofengland.co.uk/rss/prudential-regulation-publications) · [기관](https://www.bankofengland.co.uk/rss) |
| `bis-speeches` | 국제결제은행 각국 중앙은행 연설 | `speeches` | [피드](https://www.bis.org/doclist/cbspeeches.rss) · [기관](https://www.bis.org/rss/index.htm) |
| `bis-fsi` | 국제결제은행 금융안정연구소 발간물 | `regulatory` | [피드](https://www.bis.org/doclist/bis_fsi_publs.rss) · [기관](https://www.bis.org/rss/index.htm) |
| `cbc-press` | 대만 중앙은행 중문 보도자료 | `press` | [피드](https://www.cbc.gov.tw/tw/rss-302-1.xml) · [기관](https://www.cbc.gov.tw/tw/) |
| `fsb-updates` | 금융안정위원회 최신 발표 | `regulatory` | [피드](https://www.fsb.org/feed/) · [기관](https://www.fsb.org/) |

## 9. 세계 금융기관 및 협회·감독기관 피드 34개

2026-12-30에 피드별로 3건씩 조회했습니다. [기관별 조회 가이드](INSTITUTIONS.md)에 별도 DART 구독 목록과 인증 조건을 정리했습니다.

| ID | 지역 | 분류 | 공식 피드 |
|---|---|---|---|
| `finra-notices` | US | `securities` | [미국 금융산업규제기구 공지](https://www.finra.org/rules-guidance/notices/rss) |
| `finra-news` | US | `securities` | [미국 금융산업규제기구 보도자료](https://www.finra.org/media-center/newsreleases/rss) |
| `ici-news` | US | `asset` | [미국 투자회사협회](https://www.ici.org/rss.xml) |
| `cffim-news` | CA | `securities` | [캐나다 금융시장 포럼](https://www.iiac.ca/feed/) |
| `cgap-news` | international | `inclusion` | [금융포용 연구](https://www.cgap.org/rss.xml) |
| `cuscal-news` | AU | `payments` | [호주 결제 인프라](https://www.cuscal.com/feed/) |
| `jse-news` | ZA | `exchange` | [요하네스버그 증권거래소](https://www.jse.co.za/rss.xml) |
| `ngx-news` | NG | `exchange` | [나이지리아 거래소 그룹](https://ngxgroup.com/feed/) |
| `sasra-news` | KE | `mutual` | [케냐 저축신용협동조합 감독청](https://www.sasra.go.ke/feed/) |
| `sec-gh` | GH | `securities` | [가나 증권위원회](https://sec.gov.gh/feed/) |
| `dfsa-news` | AE | `regulatory` | [두바이 금융감독청](https://www.dfsa.ae/rss) |
| `hkex-news` | HK | `exchange` | [홍콩거래소 보도자료](https://www.hkex.com.hk/Services/RSS-Feeds/News-Releases?sc_lang=en) |
| `apra-news` | AU | `insurance` | [호주 건전성감독청 은행·보험·연금](https://www.apra.gov.au/rss.xml) |
| `bcb-news` | BR | `policy` | [브라질 중앙은행 보도자료](https://www.bcb.gov.br/api/feed/sitebcb/sitefeeds/notasImprensa) |
| `banrep-news` | CO | `policy` | [콜롬비아 중앙은행](https://www.banrep.gov.co/es/rss.xml) |
| `boc-press` | CA | `policy` | [캐나다 중앙은행 보도자료](https://www.bankofcanada.ca/content_type/press-releases/feed/) |
| `cdic-news` | CA | `insurance` | [캐나다 예금보험공사](https://www.cdic.ca/feed/) |
| `finma-news` | CH | `regulatory` | [스위스 금융시장감독청](https://www.finma.ch/en/rss/news/) |
| `eba-news` | EU | `regulatory` | [유럽은행감독청](https://www.eba.europa.eu/rss.xml) |
| `coba-news` | AU | `mutual` | [호주 고객소유은행협회](https://www.customerownedbanking.asn.au/feed/) |
| `aflac-ir` | US | `insurance` | [애플랙 투자자 공지](https://investors.aflac.com/rss/pressrelease.aspx) |
| `chubb-ir` | CH | `insurance` | [처브 투자자 공지](https://investors.chubb.com/rss/pressrelease.aspx) |
| `progressive-ir` | US | `insurance` | [프로그레시브 투자자 공지](https://investors.progressive.com/rss/pressrelease.aspx) |
| `equitable-ir` | US | `insurance` | [에퀴터블 투자자 공지](https://ir.equitableholdings.com/rss/pressrelease.aspx) |
| `moodys-ir` | US | `ratings` | [무디스 투자자 공지](https://ir.moodys.com/rss/pressrelease.aspx) |
| `blackrock-ir` | US | `asset` | [블랙록 투자자 공지](https://ir.blackrock.com/rss/pressrelease.aspx) |
| `ice-ir` | US | `exchange` | [인터컨티넨털 익스체인지 투자자 공지](https://ir.theice.com/rss/pressrelease.aspx) |
| `cboe-ir` | US | `exchange` | [시카고옵션거래소 그룹 투자자 공지](https://ir.cboe.com/rss/pressrelease.aspx) |
| `mastercard-ir` | US | `payments` | [마스터카드 투자자 공지](https://investor.mastercard.com/rss/pressrelease.aspx) |
| `visa-ir` | US | `payments` | [비자 투자자 공지](https://investor.visa.com/rss/pressrelease.aspx) |
| `amex-ir` | US | `credit` | [아메리칸 익스프레스 투자자 공지](https://ir.americanexpress.com/rss/pressrelease.aspx) |
| `sofi-ir` | US | `banking` | [소파이 투자자 공지](https://investors.sofi.com/rss/pressrelease.aspx) |
| `block-ir` | US | `payments` | [블록 투자자 공지](https://investors.block.xyz/rss/pressrelease.aspx) |
| `statestreet-ir` | US | `asset` | [스테이트 스트리트 투자자 공지](https://investors.statestreet.com/rss/pressrelease.aspx) |

## 10. 거래소·청산기관·금융회사 및 감독기관 62개 추가

2026-12-30에 62개 피드에서 최대 3건씩 총 184건을 확인했습니다. 이전 90개는 개별 점검일을 유지합니다. 회사별 공시는 [DART 별도 구독 파일](dart_companies.opml)과 [기관 조회 안내](INSTITUTIONS.md)를 참고하세요.

| ID | 지역 | 분류 | 기관 안내 | RSS |
|---|---|---|---|---|
| `bbk-auctions` | DE | market_operations | [독일연방은행 국채 입찰 공지](https://www.bundesbank.de/en/homepage/rss) | [구독](https://www.bundesbank.de/service/rss/en/951438/feed.rss) |
| `jpx-markets` | JP | exchange | [일본거래소 시장 공지](https://www.jpx.co.jp/english/rss/index.html) | [구독](https://www.jpx.co.jp/english/rss/markets_news.xml) |
| `jpx-news` | JP | exchange | [일본거래소 보도자료](https://www.jpx.co.jp/english/rss/index.html) | [구독](https://www.jpx.co.jp/english/rss/jpx-news.xml) |
| `jpx-halts` | JP | exchange | [일본거래소 주식 거래정지](https://www.jpx.co.jp/english/rss/index.html) | [구독](https://www.jpx.co.jp/english/rss/equities-suspended.xml) |
| `jpx-updates` | JP | exchange | [일본거래소 규정·통계 업데이트](https://www.jpx.co.jp/english/rss/index.html) | [구독](https://www.jpx.co.jp/english/rss/site-updates.xml) |
| `hkex-regulatory` | HK | regulatory | [홍콩거래소 감독 공지](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/regulatory-announcements?sc_lang=en) |
| `hkex-market` | HK | exchange | [홍콩거래소 시장 참여자 안내](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/market-communications?sc_lang=en) |
| `hkex-sehk-rules` | HK | regulatory | [홍콩 증권거래 규정](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Updates-to-Trading-Rules-of-SEHK?sc_lang=en) |
| `hkex-hkscc-rules` | HK | clearing | [홍콩 증권결제 규정](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Updates-to-the-Rules-of-HKSCC?sc_lang=en) |
| `hkex-seoch-rules` | HK | clearing | [홍콩 옵션청산 규정](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Updates-to-the-Rules-of-SEOCH?sc_lang=en) |
| `hkex-otc-rules` | HK | clearing | [홍콩 장외청산 규정](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Updates-to-the-Rules-of-OTC-Clear?sc_lang=en) |
| `hkex-sehk` | HK | exchange | [홍콩 증권거래소 참가자 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/The-Stock-Exchange-of-Hong-Kong-Limited?sc_lang=en) |
| `hkex-hkfe` | HK | futures | [홍콩 선물거래소 참가자 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Hong-Kong-Futures-Exchange-Limited?sc_lang=en) |
| `hkex-hkscc` | HK | clearing | [홍콩 증권결제회사 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/Hong-Kong-Securities-Clearing-Company-Limited?sc_lang=en) |
| `hkex-hkcc` | HK | clearing | [홍콩 선물청산회사 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/HKFE-Clearing-Corporation-Limited?sc_lang=en) |
| `hkex-seoch` | HK | clearing | [홍콩 옵션청산회사 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/The-SEHK-Options-Clearing-House-Limited?sc_lang=en) |
| `hkex-otc` | HK | clearing | [홍콩 장외청산 회원사 회람](https://www.hkex.com.hk/Services/RSS-Feeds?sc_lang=en) | [구독](https://www.hkex.com.hk/Services/RSS-Feeds/OTC-Clearing-Hong-Kong-Limited?sc_lang=en) |
| `bis-management` | international | speeches | [BIS 경영진 연설](https://www.bis.org/rss/) | [구독](https://www.bis.org/doclist/mgmtspeeches.rss) |
| `boe-knowledge` | GB | education | [영란은행 경제 해설](https://www.bankofengland.co.uk/rss) | [구독](https://www.bankofengland.co.uk/rss/knowledgebank) |
| `boe-publications` | GB | research | [영란은행 발간물](https://www.bankofengland.co.uk/rss) | [구독](https://www.bankofengland.co.uk/rss/publications) |
| `finma-sanctions` | CH | regulatory | [스위스 금융감독청 국제제재](https://www.finma.ch/en/rss/) | [구독](https://www.finma.ch/en/rss/sanktionen/) |
| `tokio-releases` | JP | insurance | [도쿄해상홀딩스 보도자료](https://www.tokiomarinehd.com/en/rss/) | [구독](https://www.tokiomarinehd.com/en/feed/release.xml) |
| `tokio-topics` | JP | insurance | [도쿄해상홀딩스 주요 소식](https://www.tokiomarinehd.com/en/rss/) | [구독](https://www.tokiomarinehd.com/en/feed/news.xml) |
| `tokio-ir` | JP | insurance | [도쿄해상홀딩스 투자자 공지](https://www.tokiomarinehd.com/en/rss/) | [구독](https://www.tokiomarinehd.com/en/feed/ir_release.xml) |
| `hk-sfc-releases` | HK | securities | [홍콩 증권선물위원회 보도자료](https://www.sfc.hk/en/RSS-Feeds) | [구독](https://www.sfc.hk/en/RSS-Feeds/Press-releases) |
| `hk-sfc-circulars` | HK | securities | [홍콩 증권선물위원회 회람](https://www.sfc.hk/en/RSS-Feeds) | [구독](https://www.sfc.hk/en/RSS-Feeds/Circulars) |
| `hk-sfc-consultations` | HK | regulatory | [홍콩 증권선물위원회 의견수렴·결론](https://www.sfc.hk/en/RSS-Feeds) | [구독](https://www.sfc.hk/en/RSS-Feeds/Consultations-and-Conclusions) |
| `norges-circulars` | NO | regulatory | [노르웨이 중앙은행 회람](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Circulars---Norges-Bank/) |
| `norges-stability` | NO | stability | [노르웨이 금융안정보고서](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Financial-Stability-report---Norges-Bank/) |
| `norges-policy` | NO | monetary_policy | [노르웨이 통화정책보고서](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Norges-Bank-Monetary-Policy-Report-with-financial-stability-assessment/) |
| `norges-balance` | NO | statistics | [노르웨이 중앙은행 월간 대차대조표](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Monthly-balance---Norges-Bank/) |
| `norges-papers` | NO | research | [노르웨이 중앙은행 연구자료](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Norges-Bank-Papers/) |
| `norges-system` | NO | stability | [노르웨이 금융시스템 보고서](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Norways-financial-system/) |
| `norges-press` | NO | press | [노르웨이 중앙은행 보도자료](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Press-releases---Norges-Bank/) |
| `norges-regions` | NO | research | [노르웨이 지역경제 보고서](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Regional-network-reports---Norges-Bank/) |
| `norges-speeches` | NO | speeches | [노르웨이 중앙은행 연설](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Speeches---Norges-Bank/) |
| `norges-memo` | NO | research | [노르웨이 중앙은행 직원 연구노트](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Staff-Memo---Norges-Bank/) |
| `norges-loans` | NO | credit | [노르웨이 은행 대출 설문](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Norges-Banks-Survey-of-Bank-Lending/) |
| `norges-working` | NO | research | [노르웨이 중앙은행 연구논문](https://www.norges-bank.no/en/rss-feeds/) | [구독](https://www.norges-bank.no/en/rss-feeds/Working-papers---Norges-Bank/) |
| `snb-latest` | CH | news | [스위스 국립은행 새 소식](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/news) |
| `snb-press` | CH | press | [스위스 국립은행 보도자료](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/pressrel) |
| `snb-speeches` | CH | speeches | [스위스 국립은행 연설](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/speeches) |
| `snb-interviews` | CH | speeches | [스위스 국립은행 인터뷰](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/interviews) |
| `snb-policy` | CH | monetary_policy | [스위스 통화정책](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/mopo) |
| `snb-quarterly` | CH | research | [스위스 국립은행 분기보](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/quartbul) |
| `snb-stats` | CH | statistics | [스위스 국립은행 통계 발간물](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/statistics) |
| `snb-annual` | CH | research | [스위스 국립은행 연차보고서](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/annrep) |
| `snb-research` | CH | research | [스위스 국립은행 연구보고서](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/researchreports) |
| `snb-papers` | CH | research | [스위스 국립은행 연구논문](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/papers) |
| `snb-adhoc` | CH | press | [스위스 국립은행 수시공시](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/adhoc) |
| `snb-cycle` | CH | research | [스위스 경기동향](https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds) | [구독](https://www.snb.ch/public/rss/en/buscycletrends) |
| `cbc-english` | TW | press | [대만 중앙은행 영문 보도자료](https://www.cbc.gov.tw/en/mp-2.html) | [구독](https://www.cbc.gov.tw/en/rss-448-2.xml) |
| `ameriprise-ir` | US | asset | [아메리프라이즈 금융그룹 투자자 공지](https://ir.ameriprise.com/) | [구독](https://ir.ameriprise.com/rss/pressrelease.aspx) |
| `westernunion-ir` | US | payments | [웨스턴유니언 송금·결제 공지](https://ir.westernunion.com/) | [구독](https://ir.westernunion.com/rss/pressrelease.aspx) |
| `public-storage-ir` | US | reit | [퍼블릭 스토리지 리츠 공지](https://investors.publicstorage.com/) | [구독](https://investors.publicstorage.com/rss/pressrelease.aspx) |
| `cma-ug-news` | UG | securities | [우간다 자본시장감독청](https://cmauganda.co.ug/) | [구독](https://cmauganda.co.ug/feed/) |
| `cbe-news` | SZ | policy | [에스와티니 중앙은행](https://www.centralbank.org.sz/) | [구독](https://www.centralbank.org.sz/feed/) |
| `boj-jm-news` | JM | monetary_policy | [자메이카 중앙은행](https://boj.org.jm/) | [구독](https://boj.org.jm/feed/) |
| `icnz-news` | NZ | insurance | [뉴질랜드 보험협회](https://www.icnz.org.nz/) | [구독](https://www.icnz.org.nz/feed/) |
| `aba-news` | AU | banking | [호주 은행협회](https://www.ausbanking.org.au/) | [구독](https://www.ausbanking.org.au/feed/) |
| `ibfed-news` | international | banking | [국제은행연맹](https://www.ibfed.org.uk/) | [구독](https://www.ibfed.org.uk/feed/) |
| `pse-news` | PH | exchange | [필리핀 증권거래소](https://www.pse.com.ph/) | [구독](https://www.pse.com.ph/feed/) |

## 11. 은행·상호보험·파생상품·지급결제 등 43개 피드 추가

2026-12-30에 각 피드에서 3건씩 총 129건을 확인했습니다. 기존 피드는 개별 점검 시각을 유지합니다. 연준 종합 보도자료와 세부 주제별 피드, 일본거래소의 영문·일문 피드는 같은 소식을 포함할 수 있습니다. [전체 OPML](all_financial_feeds.opml)에는 195개와 DART 회사별 주소 20개를 담았습니다. [RSS 미제공 회사의 공시 수집](INSTITUTIONS.md)은 별도입니다.

| ID | 지역 | 분류 | 기관 | 공식 피드 |
|---|---|---|---|---|
| `wsbi-esbg` | international | mutual | [세계저축소매은행협회·유럽저축소매은행그룹](https://www.wsbi-esbg.org/) | [구독](https://www.wsbi-esbg.org/feed/) |
| `epc` | EU | payments | [유럽지급결제위원회](https://www.europeanpaymentscouncil.eu/) | [구독](https://www.europeanpaymentscouncil.eu/rss.xml) |
| `eba-clearing` | EU | clearing | [유럽 EBA 청산기관](https://www.ebaclearing.eu/) | [구독](https://www.ebaclearing.eu/feed/) |
| `ssm-press` | EU | regulatory | [유럽중앙은행 은행감독 보도자료](https://www.bankingsupervision.europa.eu/) | [구독](https://www.bankingsupervision.europa.eu/rss/press.html) |
| `ssm-speeches` | EU | speeches | [유럽중앙은행 은행감독 연설](https://www.bankingsupervision.europa.eu/) | [구독](https://www.bankingsupervision.europa.eu/rss/speeches.html) |
| `ecb-blog` | EU | research | [유럽중앙은행 블로그](https://www.ecb.europa.eu/) | [구독](https://www.ecb.europa.eu/rss/blog.html) |
| `uk-ia` | GB | asset | [영국 투자운용협회](https://www.theia.org/) | [구독](https://www.theia.org/rss.xml) |
| `uk-openbanking` | GB | banking | [영국 오픈뱅킹](https://www.openbanking.org.uk/) | [구독](https://www.openbanking.org.uk/feed/) |
| `amice` | EU | mutual | [유럽 상호보험·보험협동조합협회](https://amice-eu.org/) | [구독](https://amice-eu.org/feed/) |
| `insurance-ie` | IE | insurance | [아일랜드 보험협회](https://insuranceireland.eu/) | [구독](https://insuranceireland.eu/feed/) |
| `bpfi` | IE | banking | [아일랜드 은행·결제연맹](https://bpfi.ie/) | [구독](https://bpfi.ie/feed/) |
| `finance-fi` | FI | banking | [핀란드 금융산업협회](https://www.finanssiala.fi/) | [구독](https://www.finanssiala.fi/en/feed/) |
| `france-assureurs` | FR | insurance | [프랑스 보험협회](https://www.franceassureurs.fr/) | [구독](https://www.franceassureurs.fr/feed/) |
| `ceca` | ES | mutual | [스페인 저축은행협회](https://www.ceca.es/) | [구독](https://www.ceca.es/feed/) |
| `bg-fsc` | BG | regulatory | [불가리아 금융감독위원회](https://www.fsc.bg/) | [구독](https://www.fsc.bg/en/feed/) |
| `nbs-sk` | SK | policy | [슬로바키아 중앙은행](https://nbs.sk/) | [구독](https://nbs.sk/en/feed/) |
| `asifma` | international | securities | [아시아 증권산업금융시장협회](https://www.asifma.org/) | [구독](https://www.asifma.org/feed/) |
| `asian-bankers` | international | banking | [아시아 은행협회](https://www.aba.org.tw/) | [구독](https://www.aba.org.tw/feed/) |
| `hkifa` | HK | asset | [홍콩 투자펀드협회](https://hkifa.org.hk/) | [구독](https://hkifa.org.hk/feed/) |
| `rbf-fj` | FJ | policy | [피지 중앙은행](https://www.rbf.gov.fj/) | [구독](https://www.rbf.gov.fj/feed/) |
| `nrb-np` | NP | policy | [네팔 중앙은행](https://www.nrb.org.np/) | [구독](https://www.nrb.org.np/feed/) |
| `jpx-markets-ja` | JP | exchange | [일본거래소 일본어 시장 공지](https://www.jpx.co.jp/) | [구독](https://www.jpx.co.jp/rss/markets_news.xml) |
| `jpx-news-ja` | JP | exchange | [일본거래소 일본어 보도자료](https://www.jpx.co.jp/) | [구독](https://www.jpx.co.jp/rss/jpx-news.xml) |
| `boj-news-ja` | JP | policy | [일본은행 일본어 소식](https://www.boj.or.jp/) | [구독](https://www.boj.or.jp/rss/whatsnew.xml) |
| `aba-journal` | US | banking | [미국 은행협회 저널](https://bankingjournal.aba.com/) | [구독](https://bankingjournal.aba.com/feed/) |
| `bpi-us` | US | banking | [미국 은행정책연구소](https://bpi.com/) | [구독](https://bpi.com/feed/) |
| `fed-speeches` | US | speeches | [연준 연설](https://www.federalreserve.gov/) | [구독](https://www.federalreserve.gov/feeds/speeches.xml) |
| `fed-regulation` | US | regulatory | [연준 은행·소비자 규정](https://www.federalreserve.gov/) | [구독](https://www.federalreserve.gov/feeds/press_bcreg.xml) |
| `fed-enforcement` | US | regulatory | [연준 제재 조치](https://www.federalreserve.gov/) | [구독](https://www.federalreserve.gov/feeds/press_enforcement.xml) |
| `fed-orders` | US | regulatory | [연준 은행 인허가 결정](https://www.federalreserve.gov/) | [구독](https://www.federalreserve.gov/feeds/press_orders.xml) |
| `fed-other` | US | news | [연준 기타 발표](https://www.federalreserve.gov/) | [구독](https://www.federalreserve.gov/feeds/press_other.xml) |
| `nacha` | US | payments | [미국 ACH 지급결제 네트워크](https://www.nacha.org/) | [구독](https://www.nacha.org/rss.xml) |
| `isda` | international | derivatives | [국제스왑파생상품협회](https://www.isda.org/) | [구독](https://www.isda.org/feed/) |
| `mfa-alts` | international | asset | [글로벌 대체투자협회](https://www.mfaalts.org/) | [구독](https://www.mfaalts.org/feed/) |
| `fia` | international | futures | [국제 선물산업협회](https://www.fia.org/) | [구독](https://www.fia.org/rss.xml) |
| `cfpb-news` | US | regulatory | [미국 소비자금융보호국 소식](https://www.consumerfinance.gov/) | [구독](https://www.consumerfinance.gov/about-us/newsroom/feed/) |
| `cfpb-enforcement` | US | regulatory | [미국 소비자금융보호국 제재 기록](https://www.consumerfinance.gov/) | [구독](https://www.consumerfinance.gov/enforcement/actions/feed/) |
| `fasecolda` | CO | insurance | [콜롬비아 보험협회](https://www.fasecolda.com/) | [구독](https://www.fasecolda.com/feed/) |
| `asobanca` | EC | banking | [에콰도르 은행협회](https://asobanca.org.ec/) | [구독](https://asobanca.org.ec/feed/) |
| `apeseg` | PE | insurance | [페루 보험협회](https://www.apeseg.org.pe/) | [구독](https://www.apeseg.org.pe/feed/) |
| `adeba` | AR | banking | [아르헨티나 은행협회](https://www.adeba.com.ar/) | [구독](https://www.adeba.com.ar/feed/) |
| `aba-do` | DO | banking | [도미니카공화국 은행협회](https://aba.org.do/) | [구독](https://aba.org.do/feed/) |
| `cayman-finance` | KY | finance | [케이맨 금융산업협회](https://caymanfinance.ky/) | [구독](https://caymanfinance.ky/feed/) |
