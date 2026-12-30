# 세계 중앙은행·거래소·재무부 데이터

[CSV 출처 목록](sources.csv) · [JSON 출처 목록](sources.json) · [실행과 검증](VERIFICATION.md)

[현재 목록](sources.csv)은 192개 항목이며 53개 명령을 지원합니다. 아래는 최초 **121개 출처**를 국가·지역(`area`), 데이터 종류(`category`), 조회 지원 여부(`mode`), 접근 방식(`access`), 인증 정보, 공식 문서로 구분했습니다. `client` 39개는 클라이언트 구현이 있고, `reference` 82개는 출처 안내입니다. 인증 서비스는 별도 키와 데이터 이용 권한이 필요하며, 거래소 라이선스·지역 제한·재배포 조건은 출처별로 다릅니다.

[인증·실제 조회 분류](ACCESS.md)에서는 키 없이 실행하는 금융 수집기, 개인 설정이 필요한 수집기, 참고 문서, 로컬 자료를 따로 안내합니다. `python datahub.py catalog --access no-key --scope finance --verified`는 저장된 실서버 점검에서 대표 예제들이 모두 성공한 항목만 고릅니다. `reference`의 인증 정보가 비어 있으면 미기록·미확인이며, 무인증 조회 성공을 뜻하지 않습니다.

[RSS·Atom 가이드](RSS-FEEDS.md)에는 152개 활성 피드와 참고 피드 7개를 별도로 정리했습니다. `rss-rates`는 구조화된 환율을 반환하고, `finance-rss`는 공식 발표·규제·일정·등록 변경 메타데이터를 반환합니다. RSS 피드 수와 실행 명령 수는 별도이며, `python datahub.py feeds --verified`로 확인한 피드만 선택할 수 있습니다.

[WAISOD 연동](WAISOD.md)은 종목 기본정보·종가·재무제표 클라이언트 3개와 [9개 분류·143개 문서 목록](WAISOD-CATALOG.md)을 제공합니다. 카탈로그 문서 수는 실행 가능한 클라이언트 수와 별개입니다. 티커 변경 이력은 요청·응답 필드를 확인했지만 실제 API 요청 경로가 확인되지 않아 참고 항목입니다.

## 1. 여러 나라를 한 번에 비교

- **[BIS 정책금리](https://data.bis.org/topics/CBPOL)**: 40개 이상 경제권의 일별·월말 장기 시계열. 파일에 들어 있는 경제권별 표본만 반환하며 빈 날짜를 추정하지 않습니다. 월 데이터는 월평균이 아니라 월말입니다. 목표 범위 중간값을 쓰는 나라나 제도가 바뀐 사례는 BIS 방법론을 확인하세요. REST 테스트에서 503이 나와 이 클라이언트는 공식 벌크 ZIP을 사용합니다.
- **[IMF DataMapper](https://www.imf.org/external/datamapper/api/help)**: 실질 GDP 성장률, 물가, 부채 등 연간 지표. 전망과 과거 데이터가 같은 시계열에 있을 수 있어 출처 발표판과 전망 시작연도를 응답에 남깁니다. IMF Data Portal의 일반 SDMX와는 별도입니다.
- **[World Bank](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)**: 국가별 경제·인구·교육 등. [ADB](https://kidb.adb.org/api), [IDB](https://data.iadb.org/), [AfDB](https://mapafrica.afdb.org/en/docs), [EIB](https://www.eib.org/en/publications-research/eib-open-data), [AIIB](https://www.aiib.org/en/projects/list/index.html), EBRD, IsDB는 출처 목록에서 개발지표와 프로젝트 자금 목록을 구분했습니다. 국제기구의 지표가 나라마다 같은 기준으로 집계된다고 가정하지 마세요.

## 2. 주식·채권·재정 데이터를 섞지 않기

| 목적 | 직접 수집 | 더 찾아볼 공식 출처 |
|---|---|---|
| 국내·일본 현물 일봉 | 금융위 주식시세 V3, JPX J-Quants | 직접 KRX Open API, J-Quants Pro |
| 다른 거래소 현물·파생 | WAISOD·Twelve Data 주식(상품 권한 필요), Deribit 가상자산 파생 | Nasdaq Data Link, Euronext, LSEG, HKEX, SSE, ASX, B3, MOEX |
| 국채 수익률 | 미국 재무부 명목 파수익률, ECB 유로권 AAA 모형 현물수익률, 일본 재무성 JGB 만기별 수익률 | 영국 DMO 길트 수익률, 독일 Bundesbank 연방채 수익률, 한국 ECOS 국고채 수익률 |
| 국채 발행·입찰 | 미국 재무부 Fiscal Data 입찰 데이터 | 일본 재무성, 영국 DMO, 프랑스 AFT, 호주 AOFM, 브라질 Tesouro |
| 국가채무·재정 | 미국 재무부 총연방채무와 보유 주체별 잔액 | 한국 열린재정, 캐나다 재무부, 프랑스 AFT, 브라질 Tesouro 및 IMF |

일본 JGB 수익률, 미국 파수익률, ECB 모형 현물수익률은 명목이고 만기를 맞출 수 있어도 **같은 산식의 수익률이 아닙니다**. 입찰 발행 제시액(`offering_amount`)과 낙찰액 역시 다릅니다. 만기를 나눠 보고, 잔액은 정부 범위·통화·기준일을 확인하세요.

## 3. 인증과 배포

| 환경변수 | 조회 예시 |
|---|---|
| `FRED_API_KEY` | `python datahub.py fred FEDFUNDS 2023-01-01 2023-12-31 --vintage 2024-01-15` |
| `DATA_GO_KR_API_KEY` | `python datahub.py kr-stocks 005930 2024-01-02 2024-01-10` |
| `JQUANTS_API_KEY` | `python datahub.py jquants 8697 2024-01-02 2024-01-10` (계정이 이용할 수 있는 기간으로 변경) |
| `KOSIS_API_KEY` | `python datahub.py kosis <등록한-사용자-통계표-ID> M 12` |
| `ECOS_API_KEY` / `DART_API_KEY` | [기본 사용 예](README.md) |

- 금융위 주식시세는 다음 영업일 반영, 비수정 종가입니다. 기업분할·배당을 조정한 수익률로 해석하지 마세요.
- J-Quants 무료 플랜은 12주 지연입니다. [개인 플랜 약관](https://jpx-jquants.com/en/termsofservice)은 제3자 배포와 학술·상업 목적에 제한을 둡니다. 이 허브는 로컬 사용 코드만 제공하며 원본 데이터를 공유하지 않습니다.
- Yahoo Finance는 허용된 수동 CSV, Google Finance는 Sheets 내 조회, TradingView는 위젯 표시용으로만 안내합니다. 비공식 엔드포인트와 자동 스크래핑은 넣지 않았습니다.
- [BIS 재사용 조건](https://data.bis.org/help/legal), [FRED 이용약관](https://fred.stlouisfed.org/legal/terms/), 각 거래소·기관의 조건을 따릅니다. CLI 조회 결과는 자동으로 저장소에 추가하지 않습니다. 웹 예시에 포함된 기존 공개 데이터 저장본은 [시장·컴퓨팅 가이드](MARKET-COMPUTE.md)에 출처와 범위를 표시합니다. 접근 점검 보고서는 반환된 관측값 대신 상태·행 수·기간만 저장합니다.
