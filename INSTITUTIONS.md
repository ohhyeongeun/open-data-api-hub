# 세계 금융기관 조회

[기관·브랜드 목록](institutions.json) · [금융위 업권별 신청 링크](fsc_sectors.json) · [검증 피드 195개](financial_feeds.opml) · [DART 검증 구독 20개](dart_companies.opml)

Python 3.10 이상에서 저장소 최상위 폴더를 열고 실행합니다. 모든 명령은 기본 JSON입니다. CSV가 필요하면 `python datahub.py --format csv institutions --market KR`처럼 명령 앞에 형식을 넣으세요.

## RSS 미제공 27곳 조회

아래 첫 명령은 `DART_API_KEY`가 설정되면 [OpenDART 공시검색 API](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001)를 호출합니다. 키가 없으면 [금감원 DART 공시통합검색](https://dart.fss.or.kr/dsab007/main.do) 결과 표를 읽고 고유번호와 접수일을 대조합니다. 두 번째 명령은 [발급받은 인증키](https://opendart.fss.or.kr/uss/umt/EgovMberInsertView.do)를 대화형 터미널에서 한 번 입력해 API로만 조회합니다. 인증 실패나 한도 초과를 빈 결과로 처리하지 않습니다.

```sh
python datahub.py kr-disclosures non-rss --days 365 --limit 3
python datahub.py kr-disclosures non-rss --prompt-key --days 365 --limit 3
python datahub.py kr-disclosures 00307897 --via public --days 365
python datahub.py kr-disclosures 00332565 --via api --days 365
python datahub.py --format rss kr-disclosures non-rss --days 365 --limit 3 > dart-latest.xml
```

- `--via public`은 공식 웹 검색만, `--via api`는 키를 사용하는 API만 호출합니다. 공개 검색은 등록된 고유번호에 한정합니다. 사이트의 표 형식이 변경되면 분석을 중단할 수 있습니다.
- `--days`는 한국시간 오늘을 포함한 1~365일이며 기본 90일입니다. `--limit`은 회사별 1~100건이며 기본 20건입니다. 첫 페이지를 반환하며 전체 이력 수집을 보장하지 않습니다. 회사 사이에 1.2초 간격을 둡니다.
- 일괄 조회 JSON·CSV의 `metadata.via`는 opendart 또는 dart-public입니다. 공시가 없으면 `status=empty`와 점검일을 반환합니다. RSS 내보내기는 공시만 포함합니다. 파일은 명령을 다시 실행할 때 갱신됩니다. Windows에서 파일 리디렉션은 UTF-8을 유지하는 PowerShell 7.4 이상을 권장합니다.
- 2026-12-30 [공식 검색 실조회 기록](dart_public_checks.json)에서 27곳 중 25곳의 공시 67건을 확인했습니다. 신용협동조합중앙회와 새마을금고중앙회는 해당 검색 기간에 결과가 없었습니다. API 키를 사용한 실호출은 미검증입니다. 모의 테스트로 27곳의 API 호출, 인증 실패, 빈 응답 처리를 확인했습니다.
- 기존 번호와 구분하세요. 신한카드는 `00307897`, 농업협동조합중앙회는 `00332565`로 변경했습니다.

## 해외 업종별 기관 조회

```sh
python datahub.py financial-register FR insurance-broker --page 1
python datahub.py financial-register NO asset --limit 25
python datahub.py co-supervised
python datahub.py tw-brokers
```

[프랑스 기업검색](https://recherche-entreprises.api.gouv.fr/docs/)과 [노르웨이 사업체 등록부](https://data.brreg.no/enhetsregisteret/api/dokumentasjon/en/swagger-ui.html)는 증권·상품 중개 `broker`, 보험중개 `insurance-broker`, 자산운용 `asset`, 생명보험 `life`, 손해보험 `nonlife`, 재보험 `reinsurance`을 검색합니다. 업종 코드는 인허가의 증명이 아닙니다. 등록·설립일이 있는 결과만 반환합니다. 페이지당 최대 25건입니다. 노르웨이 재보험은 이번 점검에서 빈 목록이었습니다.

[콜롬비아 금융감독원](https://www.datos.gov.co/resource/sr9n-792w.json)은 기관 구분과 코드, 법인명, 도시를 반환합니다. 날짜는 UTC 조회일이고 최대 500건씩 읽습니다. [대만증권거래소](https://openapi.twse.com.tw/v1/opendata/t187ap18)는 공표일과 증권사별 납입자본금을 천 대만달러 단위로 제공합니다. 확인한 452개 감독 대상과 63개 증권사는 실시간 원본에서 가져오며 정적 식별자 목록과 별개입니다.

## 공시 조회 경로와 오류 처리

```sh
python datahub.py kr-disclosures 00111722 --limit 3
python datahub.py kr-disclosures 00126256 --via rss
python datahub.py kr-disclosures 00160144 --via api
python datahub.py kr-disclosures 00104856 --input list.json
python datahub.py sec-edgar-api SCHW --prompt-contact --limit 3
python datahub.py sec-edgar-api CB --input submissions.zip
```

RSS 제공 회사는 [회사별 RSS](dart_companies.opml)를 먼저 읽습니다. 미래에셋증권은 상장사 고유번호 `00111722`를 사용하세요. 이름이 같은 이전 법인의 코드를 사용하면 RSS 미제공으로 표시됩니다. 한화투자증권도 상장사 번호 `00148610`으로 교정했습니다. 삼성생명은 기존 번호에서 공시가 확인됐습니다. 기존에 받은 구독 파일은 새 파일로 교체하세요.

- `rss_status`는 각각 조회 성공(`verified_live`), 공시 없음(`empty`), 미제공(`unsupported`)을 나타냅니다. 별도 OPML은 공시가 확인된 20곳만 담습니다.
- RSS 연결·파싱 실패에는 환경변수 `DART_API_KEY`가 있으면 [OpenDART](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001) 최근 90일의 첫 페이지를 조회합니다. 정상적으로 비어 있는 RSS는 빈 목록을 반환합니다. 회사 불일치 시 처리를 중단합니다. 인증 API 경로는 모의 테스트만 했습니다.
- SEC는 `--prompt-contact`로 이번 요청에만 사용할 이메일을 입력하거나 아래 설명대로 환경변수를 지정합니다. [공식 SEC API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) 응답 JSON이나 이미 보유한 submissions.zip을 지정하면 네트워크 없이 해당 CIK만 읽습니다. 요청자 연락처는 저장하지 않습니다.
- 연결 오류에는 최대 한 번만 재시도합니다. HTTP 403·429에 대해 같은 요청을 반복하지 않습니다. SEC는 연락처가 필요해 키 없는 검증 필터에서 제외되며 별도 보고서에 기록됩니다.

## 세계 금융기관과 예금·파산 정보

```sh
python datahub.py open-finance GB
python datahub.py open-finance BR --search SICOOB
python datahub.py open-finance AE
python datahub.py ar-deposits --bank 7
python datahub.py fdic-failures --limit 10
```

- [영국](https://data.directory.openbanking.org.uk/participants) 56개, [브라질](https://data.directory.openbankingbrasil.org.br/participants) 104개, [아랍에미리트](https://data.directory.openfinance.ae/participants) 14개 참여기관 항목을 실조회했습니다. 표시 날짜는 등록부 레코드 생성일입니다. 이 목록은 아래의 정적 식별자 262개와 별개이며 중복이 가능합니다.
- [아르헨티나 중앙은행](https://www.bcra.gob.ar/apis-banco-central/) 정기예금의 공시일별 최저 유효연이율(%)과 채널·최소일수·최소금액을 반환합니다. 상품 조건별 중복 행이 존재하며 통화는 추정하지 않습니다. 기본 상한은 500건입니다.
- [FDIC](https://api.fdic.gov/banks/docs/)의 FAILURE 유형에 대해 은행명, 폐쇄일, 인수기관을 반환합니다. 건전성 예측에는 사용하지 않습니다.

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
| KR | 국내 회사·중앙회 55곳 | [금감원 DART](https://dart.fss.or.kr/)의 회사명과 RSS를 대조했습니다. 재점검에서 20곳의 공시 53건을 조회했습니다. 8곳은 공시가 비어 있었고 27곳은 RSS 미제공 안내를 반환했습니다. |
| SEC | 미국 제출사 131개 | [공식 티커 파일](https://www.sec.gov/files/company_tickers.json)로 CIK를 연결했습니다. 연락처 설정 후 131곳에서 393건을 조회했습니다. [종목별 점검 기록](sec_filing_checks.json)을 참고하세요. |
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
