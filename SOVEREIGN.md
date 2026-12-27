# 국가 재정·외채 및 공식 지원 조회

[지표 코드표](sovereign_metrics.json) · [공식 발표 사례 CSV](sovereign-events.csv) · [발표 사례 원본 JSON](sovereign_events.json) · [전체 출처](sources.csv)

부채나 재정적자를 보고 곧바로 지급중단이나 구제금융을 예측하지 않습니다. **연간 지표**, **사건 기록**, **실제 금융거래**를 별도로 읽는 기능입니다.

```sh
python datahub.py --format csv sovereign GHA 2020 2024 > ghana-fiscal.csv
python datahub.py sovereign LKA 2018 2024 --metric gross_debt_gdp --metric official_reserves
python datahub.py --format csv sovereign-events ALL > selected-events.csv
python datahub.py sovereign-events GHA --start 2022-01-01 --event-type program_approved
```

## 1. 국가 재정·외채 지표 12개

| 구분 | 지표 | 출처 |
|---|---|---|
| 정부재정 | GDP 대비 일반정부 총부채, 재정수지, 기초재정수지, 수입, 지출 | [IMF WEO](https://www.imf.org/external/datamapper/datasets/WEO) · [Fiscal Monitor](https://www.imf.org/external/datamapper/datasets/FM) |
| 대외유동성 | GDP 대비 경상수지, 총보유액(금 포함), 보유액 대비 단기외채, 수출 등 대외수입 대비 총외채 상환액 | [World Bank WDI/IDS](https://www.worldbank.org/en/programs/debt-statistics/statistics) |
| 대외 공공부채 | 공공·공공보증 대외채무 잔액 및 같은 범위의 원리금 상환 | [World Bank IDS](https://databank.worldbank.org/metadataglossary/international-debt-statistics/series/viewall) |
| 공식 금융 | IMF 신용 사용 잔액 | [World Bank 지표](https://data.worldbank.org/indicator/DT.DOD.DIMF.CD) |

**수치 해석:** 일반정부 총부채에는 국내 부채도 포함됩니다. 공공·공공보증 대외채무는 별개이며, 총외채 상환액에는 민간 채무도 들어갈 수 있습니다. IMF 신용 잔액은 신규 지원금이나 실제 해당 회차의 인출액이 아닙니다. 공식보유액이 전부 즉시 사용 가능하다고 가정하지 마세요.

명시적으로 제공되지 않는 연도는 `not_reported`와 빈 값으로 내보냅니다. 지표 요청 자체가 실패하면 일부만 정상 데이터인 것처럼 내보내지 않습니다. IMF DataMapper에는 평가치·전망치가 섞일 수 있어 제공자가 반환한 발표판·전망연도 메타데이터를 유지합니다. 과거 당시 알려진 자료로 검증하려면 별도의 공개일·빈티지 자료가 필요합니다.

## 2. 지급중단·지원·채무조정은 다른 사건

| 상태 | 뜻 |
|---|---|
| `payment_suspension_announced` | 정부가 적용 범위를 명시해 지급 중단을 발표. 모든 부채의 부도, 탕감 또는 실제 미지급을 뜻하지 않음 |
| `staff_agreement_announced` | IMF 실무진 합의 발표. 이사회 승인 아님 |
| `program_approved` | 이사회가 약정을 승인한 전체 금액. 송금된 액수 아님 |
| `disbursement_available` | 승인으로 즉시 인출할 수 있게 된 금액. 실제 인출일의 거래 기록 아님 |
| `disbursement_recorded` | 금융거래 자료에서 확인한 실제 인출. 현재 예시에는 해당 기록 미수록 |
| `restructuring_agreement_announced` | 채권자와 기존 채무 조건을 바꾸기로 합의. 신규 자금 지원 아님 |

초기 목록 7건은 스리랑카·가나의 지급중단 및 IMF 결정과 잠비아의 공식채권자 채무조정입니다. 완전한 전 세계 이벤트 데이터나 실시간 경보가 아닙니다. 역사적 채무불이행은 [BoC–BoE 데이터베이스](https://www.bankofcanada.ca/2025/10/staff-analytical-note-2025-24/), 실제 IMF 인출은 [IMF 회원국 거래 조회](https://www.imf.org/external/np/fin/tad/query.aspx), 공식 채무위험 평가는 [저소득국 DSA](https://www.imf.org/en/publications/dsa) 또는 [시장접근국 DSA](https://www.imf.org/en/Publications/DSA/sovereign-risk-and-debt-sustainability-analysis-for-market-access-countries)를 확인하세요.

## 3. 중국 측 지원 확인

[MOFCOM의 공식 업무 설명](https://english.mofcom.gov.cn/About/)에 따르면 원조 정책·계획 등의 기능은 [중국국제개발협력서(CIDCA)](https://en.cidca.gov.cn/)로 이관됐습니다. 개발협력 발표, 중국 재정부의 [DSSI·공동프레임워크 자료](https://www.mof.gov.cn/en/news/spe/202011/t20201120_3626593.htm), 채무국·공식채권자위원회 발표를 함께 확인하세요. 통화 스와프, 개발원조, 양자대출, 채무조정은 서로 대체할 수 있는 항목이 아닙니다. 범국가 단일 공개 집행 API는 확인하지 못해 출처로만 수록했습니다.

지표는 추가 조사할 사례를 고르는 출발점입니다. 지급중단 여부나 IMF·중국의 향후 지원 확률은 산출하지 않습니다.
