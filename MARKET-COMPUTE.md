# 세계 시장·컴퓨팅 출처

기본 입출력은 `source,series,period,value,unit,metadata`입니다. `python datahub.py --format csv catalog`로 각 출처가 실행 가능한지, 키·시장 라이선스가 필요한지 확인하세요.

| 분류 | 조회 예시 | 해석 |
|---|---|---|
| 국채 | `python datahub.py us-yield 10Y 2025-12-01 2025-12-31` | 미국 명목 파 수익률. ECB 모형과 일본 JGB는 기존 `ecb-yield`, `jgb`에서 조회하며 세 금리의 정의는 서로 다릅니다. |
| 주식 | `python datahub.py twelve-equity AAPL NASDAQ 2025-12-01 2025-12-31` | `TWELVE_DATA_API_KEY` 필요. 거래소·종목은 플랜별 상이, 표시 통화 및 제공자 가격 조정 정의를 확인합니다. 한국·일본은 기존 `kr-stocks`, `jquants`도 지원합니다. |
| 옵션·선물 | `python datahub.py deribit BTC option`, `python datahub.py deribit ETH future` | **암호자산** 파생시장 스냅샷. 체결가 아닌 마크가격이며, 종목별 표시 통화가 다릅니다. |
| 실물 상품 파생 포지션 | `python datahub.py cftc-cot 067651 2025-12-01 2025-12-31 --report futures` | CFTC WTI 예시. 주간 미결제 계약·포지션 통계이며 시세나 개별 옵션 행사가 데이터가 아닙니다. 결합 통계(`combined`)에서 옵션은 선물환산 방식입니다. |
| 원자재 현물 | `python datahub.py eia-oil brent 2025-12-01 2025-12-31` | `EIA_API_KEY` 필요. `wti`, `brent` 일별 현물 USD/배럴. 원유 선물 종가와 다릅니다. |
| GPU 클라우드 | `python datahub.py azure-gpu Standard_NC4as_T4_v3 eastus` | Azure 요금표 스냅샷, USD/VM·시간. Windows/기본형과 PAYG/스팟/저우선순위/개발·테스트를 구분합니다. |
| 하드웨어 추이 | `python datahub.py hardware-ppi semiconductors 2024 2025` | `computers`, `storage`, `semiconductors`: 미국 생산자물가지수. 특정 상품의 판매가·GPU 장터 호가가 아닙니다. |

## 컴퓨팅 가격 추이를 읽는 법

Azure의 `period`는 **수집 시각**이고 `metadata.tariff_effective_start`는 요율표가 표시하는 적용 시작일입니다. 요율표의 개시일은 당시의 일별 시장 가격을 재현하지 않습니다. 같은 지역·SKU·요율 종류·OS·미터의 다른 날짜 스냅샷을 로컬에 저장한 뒤에만 추이를 비교하세요. VM 가격은 GPU 한 장 가격이나 실제 청구서가 아닙니다. 예약·약정 요금은 단위가 시간처럼 표시돼도 계약기간 총액일 수 있어 결과에서 제외합니다. Azure가 브라우저 교차 출처 응답을 허용하지 않으면 로컬 CLI 결과를 웹앱에 가져오세요.

전 세계 거래소의 재배포 가능한 단일 무료 호가 API는 제공하지 않습니다. CME/Eurex/Cboe 계약 데이터, World Bank 원자재 월간 파일, AWS/GCP 가격표는 출처 목록에서 별도로 확인할 수 있습니다. 허브 코드는 공개지만 공급자의 관측값을 배포하거나 공용 프록시에 연결하는 권리는 포함하지 않습니다. 키는 로컬 환경변수에만 넣으세요.

## 브라우저 조회

[시장·컴퓨팅 관측소](https://ohhyeongeun.github.io/apps/data-observatory/)에서 브라우저로 확인할 수 있습니다. 이 저장소의 `web/index.html`도 빌드 없이 열립니다. 브라우저가 허용하는 출처에 한해 직접 조회하고, 원유·가스·미국/일본 국채 10년물과 Azure 예시 정가는 기준일을 명시한 저장본으로 보여 줍니다.

- **주식:** 세계은행의 국가별 S&P Global BMI 연간 변동률과 개별 종목 일봉을 구분합니다. 개별 종목은 로컬 API로 조회한 JSON을 가져옵니다.
- **파생상품:** Deribit은 암호자산 호가 평가가격, CFTC는 주간 포지셔닝입니다. CME·Eurex·Cboe 계약 가격을 제공한다고 해석하지 마세요.
- **컴퓨팅:** Microsoft Azure Retail Prices에서 조회한 Linux 온디맨드 예시 3개, BLS 반도체·컴퓨터·저장장치 생산자물가지수. GPU 소매 실거래가와 클라우드 정가는 다른 계열입니다. AWS/GCP는 카탈로그 출처 안내입니다.
- **추이:** 아래처럼 날짜를 바꿔 공식 CLI 출력물을 만들고 브라우저에 가져오면 동일 지역·SKU·요율·OS·미터의 관측값만 브라우저에 누적합니다. 2개 관측일이 없으면 과거 요금 변화로 표시하지 않습니다. 파일과 로컬 기록은 이 페이지의 서버로 전송되지 않습니다.

```sh
python datahub.py azure-gpu Standard_NC4as_T4_v3 eastus > t4-today.json
python datahub.py hardware-ppi storage 2024 2025 > storage-ppi.json
python datahub.py --format csv catalog > source-catalog.csv
```

저장본 출처: [미국 EIA 재사용 정책](https://www.eia.gov/about/copyrights_reuse.php), [미 재무부 공개 수익률 XML](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed), [일본 재무성 이용 고지](https://www.mof.go.jp/english/about_mof/notice/index.html), [Microsoft Azure 정가 API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices). 상업적 데이터 재배포·중계는 별도 조건을 확인하세요.
