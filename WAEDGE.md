# WAEDGE NEWS · Waiker · 서드파티 저장소 검토

## 바로 연결되는 것: WAEDGE NEWS 공식 RSS

[뉴스 홈페이지](https://news.waedge.ai/index.html)와 [발행처 소개](https://news.waedge.ai/about.html)에 RSS 2.0이 연결돼 있습니다. [공식 RSS](https://news.waedge.ai/rss.xml)를 읽고 **제목, 원문 링크, UTC 시각, 분류**만 공통 JSON/CSV 스키마로 출력합니다. 본문·요약·시장 시세는 수집하지 않습니다. 같은 링크는 가장 최근 발행시각 항목으로 합칩니다.

```sh
python datahub.py waedge-news --limit 10
python datahub.py --format csv waedge-news --category 국내 --limit 20 > waedge-news.csv
```

홈페이지의 시황 수치가 RSS에서 제공된다는 뜻은 아닙니다. 이 명령은 로컬 뉴스 리더용입니다. 결과물을 공개 사이트에서 재배포하려면 발행자 및 원출처의 이용 조건을 별도로 확인하세요. 샘플 RSS 본문이나 관측값은 이 저장소에 넣지 않았습니다.

## 계정과 데이터 권한이 필요한 것: 주식·호가

2026-12-28에 로그인 후 WAISOD 카탈로그와 공식 API Viewer를 확인했습니다. Viewer가 공개한 `oapi.waiker.ai`의 종목 기본정보·종가·재무제표 경로로 [WAISOD 클라이언트 3개](WAISOD.md)를 추가했습니다. [카탈로그 143개 문서 목록](WAISOD-CATALOG.md)은 별도로 제공합니다. 개인 키를 사용한 실서버 호출과 각 상품의 데이터 이용 권한은 미검증이며, API 상품과 BookViewer 구독의 권한을 동일하게 취급하지 않습니다.

| 경로 | 확인한 사항 |
|---|---|
| [WAEDGE Nasdaq BookViewer](https://www.nasdaq.com/products/data/equities/nasdaq-bookviewer) | Nasdaq TotalView 기반 화면. 해당 웹 화면에서 시세를 자동 수집하는 공개 API나 재사용 가능한 내보내기 권한은 확인하지 못했습니다. 화면에 보이는 가격을 긁는 코드는 넣지 않았습니다. |
| [Waiker 공식 개발자 센터](https://www.waiker.ai/developer/api-viewer) | 종목 마스터·종가·재무제표 등 별도 REST 상품 문서를 확인했습니다. 공식 종목 마스터 경로는 키 없이 **HTTP 401**을 반환합니다. 인증 헤더와 이용 범위는 발급 계약 문서에 따르며, BookViewer 구독으로 이 API에 접근할 수 있다고 가정하지 않습니다. |
| [Waiker OmniBook](https://www.waiker.ai/service/dataset/omnibook-market-price) · [Nasdaq TotalView](https://www.nasdaq.com/products/data/equities/nasdaq-totalview) | 호가·체결·시장 깊이가 필요할 때 사용할 공식 제품 후보입니다. 계약에서 자동 조회·저장·재배포 허용 여부를 따로 확인해야 합니다. 현재 허브에 스트리밍 클라이언트나 프록시는 없습니다. |

## htk1019 공개 저장소 검토

[공개 저장소 목록](https://github.com/htk1019?tab=repositories)에서 7개를 확인했습니다. GitHub 라이선스 메타데이터와 루트 파일을 기준으로 재배포 가능한 프로젝트 라이선스는 확인되지 않았습니다. 공개 열람은 코드·데이터·음원 재배포 허가와 다릅니다.

| 저장소 | 판단 |
|---|---|
| [ungdroo-stock-trading-game](https://github.com/htk1019/ungdroo-stock-trading-game) | README의 시세는 Yahoo Finance 프록시를 사용합니다. 게임 원본, 자산, 비공식 시세 프록시를 복제하지 않았습니다. |
| [DFC613](https://github.com/htk1019/DFC613) | 강의자료와 데이터 위치 안내가 있습니다. 강의 본문과 실습 파일은 별도 배포 허가가 확인되지 않아 가져오지 않았습니다. |
| [waisod_news_legacy](https://github.com/htk1019/waisod_news_legacy) | 구 뉴스 사이트의 리디렉션입니다. 코드 대신 새 사이트의 공식 RSS를 직접 연결했습니다. |
| [leitner-vocab-downloads](https://github.com/htk1019/leitner-vocab-downloads) | README에서 결합 사전 자료에 CC BY-SA 4.0을 명시하지만, 앱 코드·설치 파일 전체를 그러한 조건으로 볼 수 없고 금융 허브와도 무관합니다. |
| job-search · pomodoro · dark-mage-play | 금융 데이터 출처로 쓰지 않았으며, 프로젝트를 복제하지 않았습니다. |
