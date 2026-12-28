# WAISOD 개발자 카탈로그 목록

[JSON 목록](waisod_catalog.json) · [CSV 목록](waisod_catalog.csv) · [연동 상태와 사용법](WAISOD.md) · [공식 카탈로그](https://www.waisod.ai/developer?innerPath=/en/docs/api-guide/basic-common-identifier-ticker-history-list)

2026-12-28 (Asia/Seoul)에 WAISOD 개발자 센터의 **v2.4.0 카탈로그**에서 확인한 9개 분류, **143개 문서 링크**입니다. 각 항목의 표시 이름·소속 분류·문서 URL을 기록했습니다. 개별 문서의 API 규격 전체나 계정별 이용 권한을 검증한 목록은 아닙니다.

| 공식 분류 이름 | 문서 수 |
|---|---:|
| Entity identification & linkage | 17 |
| Market trading | 18 |
| Financials & valuation | 14 |
| Estimates | 14 |
| Corporate actions & disclosures | 20 |
| Ownership & flows | 12 |
| Events | 13 |
| Cross-asset | 18 |
| Macro | 17 |
| **합계** | **143** |

## 목록 해석

모든 항목의 `status`는 `reference`입니다. `id`는 문서 URL의 마지막 식별자이며, `docs`는 **문서 주소**입니다. 이 값으로 REST 요청 경로나 HTTP 메서드를 추정하지 않습니다. 문서 목록 등록은 데이터 호출 성공, 무료 이용 또는 재배포 허가를 의미하지 않습니다.

같은 표시 이름을 가진 별도 문서가 있습니다. 예를 들어 `Spin-off`, `Futures`, `Employment`, `PMI`는 이름만으로 합치지 않고 서로 다른 문서 식별자로 보존했습니다. 조회·비교할 때는 `id` 또는 `docs`를 사용하세요.

이 목록은 새 카탈로그의 문서 탐색을 위한 자료입니다. 별도 **API Viewer**에서 확인한 기존 API의 실행 클라이언트와 문서 143개가 일대일로 대응한다는 가정은 하지 않습니다. 실제 구현 범위와 확인된 요청 주소는 [연동 상태와 사용법](WAISOD.md)에 기록합니다. 허브의 실행 명령·출처 목록은 [sources.json](sources.json)에서 확인할 수 있습니다.

## 기록과 검증

- JSON은 분류별 `entries` 배열과 각 분류의 `count`, 전체 `entry_count`를 포함합니다.
- CSV는 같은 자료를 `category,id,title,docs,status` 열로 평탄화했습니다. `category`는 JSON 분류의 `id`와 같습니다.
- 문서 ID와 URL은 각각 143개 모두 고유하며, JSON과 CSV의 항목·순서는 일치합니다.
- 개인 계정 정보, 인증키, API 응답의 시세·재무 관측값은 포함하지 않습니다.

이 목록은 확인일의 문서 탐색 상태를 기록한 자료입니다. 이후 제공자의 카탈로그 구성이나 문서 주소가 바뀔 수 있습니다.
