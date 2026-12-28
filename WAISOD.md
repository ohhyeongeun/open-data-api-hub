# WAISOD/Waiker API 연동

확인일: **2026-12-28 (Asia/Seoul)**

[공식 카탈로그](https://www.waisod.ai/developer?innerPath=/en/docs/api-guide/basic-common-identifier-ticker-history-list) · [143개 문서 목록](WAISOD-CATALOG.md) · [전체 출처 JSON](sources.json)

## 구현한 조회 기능

로그인 후 공식 카탈로그와 API Viewer를 확인하고, Viewer에 표시된 요청 주소를 사용하는 읽기 전용 클라이언트 3개를 구현했습니다. 허브 전체는 **119개 출처, 클라이언트 37개, 참고 출처 82개**입니다.

| CLI 명령 | 확인한 요청 경로 | 출력 내용 |
|---|---|---|
| `waisod-security TICKER` | `https://oapi.waiker.ai/v1/basic/common/security/master` | 종목명, 거래소, ISIN·CUSIP 등 식별자와 상장 정보 |
| `waisod-prices TICKER` | `https://oapi.waiker.ai/v1/basic/common/close-price` | 제공자가 반환한 기간의 종가·OHLCV 및 별도 조정가격 필드 |
| `waisod-financials TICKER` | `https://oapi.waiker.ai/v1/basic/common/financial-statement` | 재무 계정값, `issuedDt`, 명세·통화·공시 링크 메타데이터 |

세 클라이언트는 위 주소에 **GET 요청 한 번**을 보내며, 확인한 쿼리 인수인 `ticker`만 전달합니다. 근거는 공식 Viewer의 [종목 기본정보](https://www.waisod.ai/developer/api-viewer/get-security-master-by-ticker), [종가](https://www.waisod.ai/developer/api-viewer/get-close-price), [재무제표](https://www.waisod.ai/developer/api-viewer/get-financial-statement-by-ticker) 화면입니다.

**구현·오프라인 검증을 완료한 상태이며, 개인 키를 사용한 인증 실호출은 미검증입니다.** 문서 로그인과 데이터 이용 권한은 별개입니다. 공식 인증 안내에 따르면 상품별 키와 데이터 상품용 등록 IP가 필요합니다.

## 인증 설정

[키 안내](https://document.waiker.ai/en/docs/tutorial-basics/Get_Authentication_Key)와 [인증 사용법](https://document.waiker.ai/en/docs/tutorial-basics/Using_Authentication_Key)은 Product Key와 JWT를 설명합니다. 이 클라이언트는 이미 발급·생성한 인증값을 로컬 환경변수에서 읽습니다.

| 환경변수 | HTTP 헤더 | 설정할 값 |
|---|---|---|
| `WAISOD_PRODUCT_KEY` | `Waiker-Product-Key` | 사용하려는 데이터 상품의 Product Key |
| `WAISOD_AUTHORIZATION` | `Authorization` | 제공자 안내에 따라 준비한 Authorization 헤더의 전체 값 |

`WAISOD_AUTHORIZATION`은 입력한 값을 그대로 전송합니다. `Bearer ` 같은 접두어를 자동으로 추가하지 않습니다. Secret Key나 User Key 자체를 이 변수에 넣는 방식이 아닙니다. 공식 가이드에 따른 JWT 생성·User Key 갱신은 별도로 처리해야 하며, 이 도구는 키 발급·갱신 API를 호출하지 않습니다.

PowerShell에서 값을 화면에 표시하지 않고 현재 세션에 설정하는 예:

```powershell
$env:WAISOD_PRODUCT_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'WAISOD Product Key' -AsSecureString)).Password
$env:WAISOD_AUTHORIZATION = [System.Net.NetworkCredential]::new('', (Read-Host 'WAISOD Authorization header value' -AsSecureString)).Password
python datahub.py waisod-security AAPL
```

bash에서는 다음처럼 입력할 수 있습니다.

```bash
read -r -s -p 'WAISOD Product Key: ' WAISOD_PRODUCT_KEY
export WAISOD_PRODUCT_KEY
read -r -s -p 'WAISOD Authorization header value: ' WAISOD_AUTHORIZATION
export WAISOD_AUTHORIZATION
python datahub.py waisod-security AAPL
```

환경변수는 로컬 실행 환경에 설정합니다. 키를 저장소, 정적 웹앱, 샘플 데이터에 넣지 않습니다. 만료된 인증값이나 허용되지 않은 IP로는 데이터 조회가 성공하지 않을 수 있습니다.

## 실행 예시

```sh
python datahub.py waisod-security AAPL
python datahub.py waisod-prices AAPL
python datahub.py --format csv waisod-prices AAPL --field closeAdj
python datahub.py waisod-prices AAPL --field closeDivAdj --start 2026-11-01 --end 2026-11-30
python datahub.py waisod-financials TSLA
```

가격의 `--start`와 `--end`는 함께 사용하며, 이미 반환된 행의 `tradeDate`를 포함 범위로 필터링합니다. 서버로 전달하는 조회 기간이 아니므로, 제공자가 반환하지 않은 과거 자료를 추가로 가져오지 않습니다.

## 데이터 의미와 한계

### 종목 기본정보

`period`는 UTC 조회 시각입니다. 상장일·설립일·상장폐지일은 메타데이터로 남깁니다. 과거 특정 시점의 종목 마스터나 변경 이력으로 사용하지 않습니다.

### 가격

`close`, `closeAdj`, `closeDivAdj`를 별도 필드로 보존하고 `--field`로 선택합니다. 제공자 조정가격의 세부 산식까지 검증한 것은 아닙니다. 원본 OHLC·조정 OHLC·거래량은 숫자 문자열로 출력하며 결측값은 `null`입니다.

검토한 가격 응답에는 통화 필드가 없어 `unit`과 `metadata.currency`를 `null`로 둡니다. 티커만으로 USD 등 통화를 추정하지 않습니다. 거래소·통화가 필요한 분석에는 해당 상품의 추가 명세가 필요합니다.

### 재무제표

공식 Viewer에서 `ticker, ledgerAccount, valueAccount, issuedDt, statement, currency, filingLink, filingType` 필드를 확인했습니다. 당시 선택된 예시의 결과는 비어 있었으므로 실제 계정값·자료형은 인증 호출로 추가 확인해야 합니다.

`period`는 제공자의 `issuedDt`입니다. 회계기간 종료일 또는 시장에 최초로 알려진 시각과 동일하다고 가정하지 않습니다. `currency`는 메타데이터로 보존하지만 모든 계정값이 동일한 통화 단위라는 보장이 없어 `unit`은 `null`입니다. 계정별 금액·주당값·비율 등의 의미는 원본 공시와 상품 명세로 확인해야 합니다.

### 응답 검증

Viewer에서 관찰한 데이터 배열과 [공통 응답 가이드](https://document.waiker.ai/en/docs/tutorial-basics/API_Response_Basic_Format)의 성공 응답 형식을 처리합니다. 다른 티커, 잘못된 숫자·날짜, 오류 응답 또는 여러 페이지/누락을 나타내는 메타데이터가 있으면 결과 전체를 실패 처리합니다. 페이지 인수가 확인되지 않아 임의의 자동 페이지 조회를 추가하지 않았습니다.

페이지 정보가 없는 배열은 **제공자가 반환한 범위**로 표시하며, 전체 이력이 완전하다고 주장하지 않습니다. 통신에는 기존 20초 제한, 4 MiB 응답 상한, 리디렉션 차단을 적용합니다. 인증값은 헤더로만 전달하며 오류 출력에는 요청 URL·헤더·응답 본문을 넣지 않습니다.

## 원래 요청한 티커 변경 이력

[티커 변경 이력 문서](https://document.waiker.ai/en/docs/api-guide/basic-common-identifier-ticker-history-list)의 Feed 탭에서 다음 사항을 확인했습니다.

- 쿼리 표: `ticker, wic, startDate, endDate, page, size`. 페이지 기본값은 0, 크기는 1–1000으로 표시됩니다.
- 응답: `datastreamId, localCode, startDate, endDate, previousTicker, currentTicker`.
- 설명: 2079년으로 끝나는 유효기간은 현재 유효한 코드를 나타내며, 미래 예측을 뜻하지 않습니다.

그러나 해당 화면에는 **실제 API 기본 주소·HTTP 메서드·요청 경로가 표시되지 않았습니다.** 또한 요약에 등장하는 `datastreamId/ric`와 쿼리 표의 인수가 달라 계약 확인이 필요합니다. 따라서 `waisod-ticker-history`는 참고 항목으로 유지하며, 같은 이름의 실행 명령을 등록하지 않았습니다.

`innerPath=/en/docs/...`는 웹 문서 탐색 인수입니다. 이를 REST 경로로 바꾸어 호출하지 않습니다. 제공자의 OpenAPI/Swagger, Postman 컬렉션 또는 실제 요청 예시가 있으면 정확한 경로·인증·페이지 규칙을 확인해 이력 전용 클라이언트를 추가할 수 있습니다.

## 카탈로그와 검증 자료

[WAISOD-CATALOG.md](WAISOD-CATALOG.md)는 9개 분류의 **143개 문서 링크**와 JSON·CSV 목록을 제공합니다. 이 숫자는 실행 가능한 API 수가 아닙니다. 기존 API Viewer의 세 클라이언트와 새 카탈로그 문서의 계약이 일대일로 같다고 보지 않습니다.

자동 테스트는 합성 응답을 사용합니다. 개인 인증정보와 실제 시세·재무 관측값은 커밋하지 않았습니다. 전체 검증 결과는 [VERIFICATION.md](VERIFICATION.md)에 기록합니다. 저장소의 코드 라이선스와 제공자 데이터의 이용·재배포 조건은 별개입니다.
