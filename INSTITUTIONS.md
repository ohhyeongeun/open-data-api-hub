# 세계 금융기관 조회

[기관·브랜드 목록](institutions.json) · [금융위 업권별 신청 링크](fsc_sectors.json) · [검증 피드 90개](financial_feeds.opml) · [DART 선택 구독 55개](dart_companies.opml)

Python 3.10 이상에서 저장소 최상위 폴더를 열고 실행합니다. 모든 명령은 기본 JSON입니다. CSV가 필요하면 `python datahub.py --format csv institutions --market KR`처럼 명령 앞에 형식을 넣으세요.

## 기관을 찾고 공시 읽기

```sh
python datahub.py institutions --market KR --sector securities
python datahub.py institutions --search 삼성
python datahub.py institutions --market SEC --sector insurance
python datahub.py institutions --market AU --sector mutual
python datahub.py kr-disclosures 00104856 --limit 3
python datahub.py gleif-search 삼성생명 --country KR
```

2026-12-30 기준 식별자 262개를 수록했습니다. `market`은 조회 경로입니다. 같은 그룹의 여러 브랜드나 다른 시장에 등록된 동일 기업이 포함될 수 있습니다. `period`는 목록 작성일입니다. 결과의 `metadata.command`에 나온 명령과 `series`에 나온 ID를 붙여 개별 조회합니다.

| 경로 | 수록 범위 | 확인한 내용 |
|---|---|---|
| KR | 국내 회사·중앙회 55곳 | [금감원 DART](https://dart.fss.or.kr/)의 회사명과 RSS를 대조했습니다. 최초 17곳에 항목이 있었고 38곳은 비어 있었습니다. CLI 재조회 때 연결이 끊겨 검증 목록과 분리했습니다. |
| SEC | 미국 제출사 131개 | [공식 티커 파일](https://www.sec.gov/files/company_tickers.json)로 CIK를 연결했습니다. 개별 요청에서 HTTP 403이 발생했고 연락처 설정 후 호출은 미검증입니다. |
| AU | 호주 금융 브랜드 76개 | [CDR 등록부](https://www.cdr.gov.au/for-providers/how-find-data-holders-product-data-request-service) 115개 후보 중 첫 페이지에 상품명·분류·변경일·상품 ID가 있는 주소를 수록했습니다. 명시적으로 신협 또는 상호은행임을 식별한 일부 브랜드에만 mutual을 붙였습니다. |

DART는 8자리 고유번호를 사용합니다. 주식 종목코드와 구분하세요. 신협중앙회·새마을금고중앙회·농협중앙회 공시는 개별 지점 자료를 포괄하지 않습니다. 일괄 구독 시 필요한 회사만 선택하고 요청 간격을 두세요. 등록되지 않은 회사도 고유번호로 조회할 수 있습니다.

[GLEIF](https://www.gleif.org/en/lei-data/gleif-api/) 검색은 목록 외의 법인까지 지원합니다. 국가 필터는 법적 주소에 적용합니다. 법인 상태와 LEI 등록 상태를 구분하며 표시 날짜는 데이터 공표일입니다. 인허가 여부는 해당 감독기관에서 확인하세요.

## 공개 API와 공식 피드

```sh
python datahub.py au-products teachers-mutual-bank --limit 25 --page 1
python datahub.py au-products credit-union-sa --limit 25
python datahub.py co-fogacoop
python datahub.py tw-financials broker
python datahub.py tw-financials insurance
python datahub.py tw-financials bank
python datahub.py feeds --verified --category mutual
python datahub.py finance-rss sasra-news --limit 3
python datahub.py finance-rss finra-notices --limit 3
python datahub.py finance-rss chubb-ir --limit 3
```

- 호주 CDR 상품 API v5는 공개 상품 목록과 변경 시각을 제공합니다. 다음 페이지는 결과의 `metadata.pages`를 확인한 후 요청하세요.
- [콜롬비아 FOGACOOP](https://www.datos.gov.co/Econom-a-y-Finanzas/Cooperativas-Inscritas-a-FOGACOOP/atd2-5jyz)는 등록일·명칭·지역·등록 상태를 제공합니다. 175건을 확인했습니다. 한 번에 최대 500건을 읽습니다.
- [대만증권거래소](https://openapi.twse.com.tw/)에서 증권 11곳, 보험 10곳, 은행 17곳의 기본 주당순이익을 확인했습니다. 민국 연도를 서기로 변환하고 원 공시의 보고기간과 TWD/주 단위를 유지합니다. 누적치에서 단일 분기 값을 추정하지 않습니다.
- 2026-12-30 신규 피드 34개에서 102건, 공개 API 7개 예시에서 101건을 확인했습니다. [점검 결과](access_checks.json)에 명령과 시각을 보존했습니다. 기존 56개 피드는 종전 기록을 유지합니다.

## 국내 금융위원회 통계와 미국 SEC

```sh
python datahub.py kr-fsc-sector securities 202609
python datahub.py kr-fsc-sector life 202609
python datahub.py kr-fsc-sector credit-union 202609 --page 1 --limit 50
python datahub.py sec-edgar-api SCHW --limit 5
python datahub.py sec-edgar-api NMR --limit 5
```

금융위는 아래 업권별 활용 신청 후 일반 인증키의 디코딩 값을 환경변수 `DATA_GO_KR_KEY`로 설정합니다. 응답은 일반현황의 기준년월·금융회사 코드·회사명 및 항목별 원본 필드입니다. 임직원 구분과 자회사별로 여러 행이 나올 수 있습니다. 페이지별 조회이며 통계가 없는 월도 있습니다. 16개 명세와 모의 응답으로 확인했고 실인증 호출은 하지 않았습니다.

SEC는 [공식 접근 지침](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)에 따라 환경변수 `SEC_USER_AGENT`에 영문 조직명과 연락 이메일을 설정하세요. 목록의 티커 또는 숫자 CIK를 입력합니다. 최근 제출 목록의 서식·제출일·원문 링크를 반환합니다. 자동 요청은 전체 초당 10건 이하로 제한하고 접근 거부 시 중단하세요.

| 업권 ID | 공식 서비스와 신청 페이지 |
|---|---|
| `holding` | [금융위원회_금융통계금융지주회사정보](https://www.data.go.kr/data/15061333/openapi.do) |
| `securities` | [금융위원회_금융통계증권사정보](https://www.data.go.kr/data/15061320/openapi.do) |
| `asset` | [금융위원회_금융통계자산운용사정보](https://www.data.go.kr/data/15061325/openapi.do) |
| `life` | [금융위원회_금융통계생명보험정보](https://www.data.go.kr/data/15061306/openapi.do) |
| `leasing` | [금융위원회_금융통계리스사정보](https://www.data.go.kr/data/15061331/openapi.do) |
| `bank` | [금융위원회_금융통계국내은행정보](https://www.data.go.kr/data/15061304/openapi.do) |
| `cards` | [금융위원회_금융통계신용카드사정보](https://www.data.go.kr/data/15061308/openapi.do) |
| `nonlife` | [금융위원회_금융통계손해보험정보](https://www.data.go.kr/data/15061307/openapi.do) |
| `merchant` | [금융위원회_금융통계종합금융회사정보](https://www.data.go.kr/data/15061312/openapi.do) |
| `savings` | [금융위원회_금융통계저축은행정보](https://www.data.go.kr/data/15061316/openapi.do) |
| `foreign` | [금융위원회_금융통계외은지점정보](https://www.data.go.kr/data/15061329/openapi.do) |
| `trust` | [금융위원회_금융통계부동산신탁정보](https://www.data.go.kr/data/15061335/openapi.do) |
| `credit-union` | [금융위원회_금융통계신용협동조합정보](https://www.data.go.kr/data/15061337/openapi.do) |
| `venture` | [금융위원회_금융통계신기술금융사정보](https://www.data.go.kr/data/15061336/openapi.do) |
| `fisheries` | [금융위원회_금융통계수산업협동조합정보](https://www.data.go.kr/data/15061340/openapi.do) |
| `agriculture` | [금융위원회_금융통계농업협동조합정보](https://www.data.go.kr/data/15061344/openapi.do) |
