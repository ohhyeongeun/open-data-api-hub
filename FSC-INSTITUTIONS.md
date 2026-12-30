# 금융위원회(FSC) 국내·해외 유관기관 API 및 RSS 통합 안내

[전체 사용법](README.md) · [출처 JSON](sources.json) · [출처 CSV](sources.csv) · [RSS·Atom 피드](RSS-FEEDS.md) · [OPML 구독](financial_feeds.opml)

금융위원회 유관기관 디렉터리([국내 정부기관](https://www.fsc.go.kr/pa070101), [국내 금융협회·유관기관](https://www.fsc.go.kr/pa070102), [국내 금융기관](https://www.fsc.go.kr/pa070103), [해외 주요국가감독기관](https://www.fsc.go.kr/pa070201), [국제금융감독기관](https://www.fsc.go.kr/pa070202), [국제감독기구회원국](https://www.fsc.go.kr/pa070203), [주요국제신용평가사](https://www.fsc.go.kr/pa070204))를 기준으로 공식 오픈 API와 RSS/Atom 피드를 조사해 이 저장소에 통합했습니다.

## 반영 요약

- **공식 API 출처 (`sources.json` / `sources.csv`)**: 기존 121개에 **+54개** 신규 등록 (당시 총 **175개**, [현재 확장 내역](INSTITUTIONS.md))
- **실시간 검증 완료 활성 RSS/Atom 피드 (`financial_feeds.json` / `financial_feeds.opml`)**: 기존 21개에 **+11개** 추가 (당시 총 **32개**, [현재 전체 목록](RSS-FEEDS.md), `datahub.py finance-rss` 실파싱 통과)
- **참고용 RSS 피드 (`financial_feeds.json`, OPML 제외)**: 기존 1개(`nyfed-pomo`)에 **+6개** 추가 (HTTP 503 또는 CLI 표준 날짜 메타데이터 미포함 피드 구분 기록)

## 2026년 기준 주요 변경·주의 사항

- **대한민국 정책브리핑(`korea.kr`) 부처별 통합 RSS 종료**: 2026-07-01부로 서비스 종료([공지](https://www.korea.kr/etc/noticeView.do?newsId=132038885)). 개별 부처 자체 RSS 및 공공데이터포털(`data.go.kr`) 오픈 API로 대체했습니다.
- **금융위원회 금융공공데이터 확대**: 2026-10 기준 `data.go.kr`에 110개 금융공공데이터 API(349개 오퍼레이션) 개방([보도자료](https://www.fsc.go.kr/no010101/88237)).
- **한국거래소(KRX) Open API 이관 안내**: 기존 `openapi.krx.co.kr` 종료 예정 및 `data.go.kr` 이관 안내 게시 중.
- **일본은행(BOJ) 공식 REST API 신규 개시**: 2026-02-18 시계열 데이터 REST API(`stat-search.boj.or.jp`) 신규 오픈.
- **KB증권 Open API**: 2026-07-20 개인 고객 대상 REST/WebSocket Open API 오픈베타 개시.

## 1. 신규 등록 공식 API 목록 (54개)

| ID | 기관/출처 | 영역 | 분류 | 인증 방식 | 공식 문서/포털 |
|---|---|---|---|---|---|
| `sec-edgar-api` | fsc.go.kr/pa070201 | US | `filings` | `None` | [링크](https://www.sec.gov/about/developer-resources) |
| `fdic-bankfind` | fsc.go.kr/pa070201 | US | `financial-statistics` | `None` | [링크](https://banks.data.fdic.gov/bankfind-suite/bulkdata) |
| `fca-register-api` | fsc.go.kr/pa070201 | GB | `filings` | `FCA Developer Key` | [링크](https://register.fca.org.uk/Developer) |
| `bundesbank-sdmx` | fsc.go.kr/pa070201 | DE | `macro` | `None` | [링크](https://api.statistiken.bundesbank.de/) |
| `bdf-webstat` | fsc.go.kr/pa070201 | FR | `macro` | `Apikey header` | [링크](https://webstat.banque-france.fr/en/pages/guide-migration-api/) |
| `dfsa-esap-api` | fsc.go.kr/pa070201 | EU | `filings` | `Bearer token` | [링크](https://api.dev.finanstilsynet.dk/ESAP_Base/v1/scalar/) |
| `cvm-brazil-opendata` | fsc.go.kr/pa070201 | BR | `filings` | `None` | [링크](https://dados.cvm.gov.br/) |
| `asic-opendata` | fsc.go.kr/pa070201 | AU | `filings` | `None` | [링크](https://data.gov.au/data/organization/australian-securities-and-investments-commission-asic) |
| `bnm-open-api` | fsc.go.kr/pa070201 | Asia-Pacific | `rates-fx` | `None` | [링크](https://apikijangportal.bnm.gov.my/openapi?category=External%20Sector%20and%20Macroeconomic%20Indicators) |
| `moodys-api` | fsc.go.kr/pa070204 | international | `market-reference` | `Commercial OAuth` | [링크](https://www.moodys.com/web/en/us/genai/model-context-protocol.html) |
| `spglobal-api` | fsc.go.kr/pa070204 | international | `market-reference` | `Commercial Token` | [링크](https://www.support.marketplace.spglobal.com/content/dam/spglobal/mi/en/documents/marketplace/api/guides/spglobalapidevelopersguide.pdf) |
| `kr-open-assembly` | fsc.go.kr/pa070101 | KR | `law` | `API Key` | [링크](https://open.assembly.go.kr/portal/openapi/main.do) |
| `kr-data-go-kr` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/) |
| `kr-ftc-api` | fsc.go.kr/pa070101 | KR | `filings` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15125569/openapi.do) |
| `kr-acrc-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15128648/openapi.do) |
| `kr-mofa-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15075341/openapi.do) |
| `kr-unikorea-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15108108/openapi.do) |
| `kr-mafra-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15121328/openapi.do) |
| `kr-mohw-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15098823/openapi.do) |
| `kr-molit-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15061025/openapi.do) |
| `kr-mof-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15068257/openapi.do) |
| `kr-mss-api` | fsc.go.kr/pa070101 | KR | `general` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15113297/openapi.do) |
| `kr-mfds-foodsafety` | fsc.go.kr/pa070101 | KR | `general` | `API Key` | [링크](https://various.foodsafetykorea.go.kr/nutrient/industry/openApi/info.do) |
| `kr-fsc-fnco-info` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15043232/openapi.do) |
| `kr-fss-finlife` | fsc.go.kr/pa070102 | KR | `rates` | `Finlife authKey` | [링크](https://finlife.fss.or.kr/) |
| `kr-kdic-api` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/3037352/openapi.do) |
| `kr-ksd-seibro` | fsc.go.kr/pa070102 | KR | `bond-market` | `SEIBro / data.go.kr Key` | [링크](https://api.seibro.or.kr/pubc/pubr/cmm/CMPubrHome/viewRQDevGuideList.do) |
| `kr-kodit-api` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/biz/dcat/metadata/15122105.do) |
| `kr-kamco-onbid` | fsc.go.kr/pa070102 | KR | `markets` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15157216/openapi.do) |
| `kr-kftc-openbanking` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `OAuth 2.0` | [링크](https://developers.kftc.or.kr/dev/openapi/open-banking/account) |
| `kr-hf-api` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15166518/openapi.do) |
| `kr-kinfa-api` | fsc.go.kr/pa070102 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15106208/openapi.do) |
| `kr-koscom-openapi` | fsc.go.kr/pa070102 | KR | `markets` | `Corporate API Key` | [링크](https://koscom.gitbook.io/open-api/faq/api) |
| `kr-koreaexim-fx` | fsc.go.kr/pa070103 | KR | `rates-fx` | `authkey` | [링크](https://www.koreaexim.go.kr/ir/HPHKIR020M01) |
| `kr-ibk-fx` | fsc.go.kr/pa070103 | KR | `fx` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15047817/openapi.do) |
| `kr-kdb-sme` | fsc.go.kr/pa070103 | KR | `financial-statistics` | `data.go.kr ServiceKey` | [링크](https://www.data.go.kr/data/15044835/fileData.do) |
| `kr-kbfg-api` | fsc.go.kr/pa070103 | KR | `financial-statistics` | `OAuth (Partner)` | [링크](https://apiportal.kbfg.com/) |
| `kr-shinhan-api` | fsc.go.kr/pa070103 | KR | `financial-statistics` | `OAuth (Partner)` | [링크](https://openapi.shinhan.com) |
| `kr-woori-eum` | fsc.go.kr/pa070103 | KR | `financial-statistics` | `OAuth (Partner)` | [링크](https://eum.wooribank.com) |
| `kr-nh-openplatform` | fsc.go.kr/pa070103 | KR | `financial-statistics` | `OAuth (Contract)` | [링크](https://nhfintech.nonghyup.com/content/svcportal/html/nhAPI/AP_1810.html) |
| `kr-kis-developers` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth 2.0` | [링크](https://apiportal.koreainvestment.com/toolkit-overview) |
| `kr-kiwoom-rest` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth 2.0` | [링크](https://openapi.kiwoom.com/) |
| `kr-ls-sec-api` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth 2.0` | [링크](https://openapi.ls-sec.co.kr/) |
| `kr-dbsec-openapi` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth 2.0` | [링크](https://openapi.dbsec.co.kr/) |
| `kr-nh-plug-api` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth 2.0` | [링크](https://github.com/PLUG-OpenAPI/nhplug-sdk) |
| `kr-kbsec-openapi` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth Client Credentials` | [링크](https://openapi.kbsec.com/intro) |
| `kr-hanaw-api` | fsc.go.kr/pa070103 | KR | `equities` | `OAuth` | [링크](https://developers.hanaw.com/) |
| `kr-daishin-cybos` | fsc.go.kr/pa070103 | KR | `equities` | `HTS Login (Windows COM)` | [링크](https://money2.daishin.com/E5/WTS/Customer/GuideTrading/DW_CybosPlus_Page.aspx?p=8812&v=8632&m=9508) |
| `global-ib-gs-dev` | fsc.go.kr/pa070103 | US | `markets` | `Institutional` | [링크](https://developer.gs.com/discover/home) |
| `global-ib-jpm-dev` | fsc.go.kr/pa070103 | US | `markets` | `Institutional` | [링크](https://developer.jpmorgan.com/) |
| `global-ib-ms-dev` | fsc.go.kr/pa070103 | US | `markets` | `OAuth 2.0 + mTLS` | [링크](https://developer.morganstanley.com/) |
| `global-ib-ubs-dev` | fsc.go.kr/pa070103 | CH | `markets` | `OAuth` | [링크](https://developer.ubs.com/) |
| `global-ib-citi-dev` | fsc.go.kr/pa070103 | US | `markets` | `OAuth` | [링크](https://developer.citi.com/) |
| `global-ib-barclays-dev` | fsc.go.kr/pa070103 | GB | `markets` | `UK Open Banking` | [링크](https://developer.barclays.com/open-banking) |

## 2. 신규 등록 활성 RSS/Atom 피드 (11개, OPML 포함)

아래 피드는 모두 `python3 datahub.py finance-rss <ID> --limit 2` 실호출 및 날짜 메타데이터 파싱을 통과했습니다.

| 피드 ID | 지역 | 분류 | 설명 | 공식 피드 URL |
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

## 3. 신규 참고용 RSS 피드 (6개, OPML 제외)

| 피드 ID | 지역 | 피드 URL | 참고 분류 사유 |
|---|---|---|---|
| `amf-all` | FR | [링크](https://www.amf-france.org/en/flux-rss/display/21) | HTTP 200 XML 응답을 확인했으나, 항목에 CLI 표준 날짜 메타데이터(pubDate/dc:date/updated)가 없거나 비표준 형식이어서 참고 항목으로 분류하고 OPML에서 제외했습니다. |
| `amf-releases` | FR | [링크](https://www.amf-france.org/en/flux-rss/display/23) | HTTP 200 XML 응답을 확인했으나, 항목에 CLI 표준 날짜 메타데이터(pubDate/dc:date/updated)가 없거나 비표준 형식이어서 참고 항목으로 분류하고 OPML에서 제외했습니다. |
| `amf-warnings` | FR | [링크](https://www.amf-france.org/en/flux-rss/display/28) | HTTP 200 XML 응답을 확인했으나, 항목에 CLI 표준 날짜 메타데이터(pubDate/dc:date/updated)가 없거나 비표준 형식이어서 참고 항목으로 분류하고 OPML에서 제외했습니다. |
| `fsa-jp-news` | JP | [링크](https://www.fsa.go.jp/fsaEnNewsList_rss2.xml) | HTTP 200 XML 응답을 확인했으나, 항목에 CLI 표준 날짜 메타데이터(pubDate/dc:date/updated)가 없거나 비표준 형식이어서 참고 항목으로 분류하고 OPML에서 제외했습니다. |
| `msit-photo` | KR | [링크](https://www.msit.go.kr/user/rss/rss.do?bbsSeqNo=87) | HTTP 200 XML 응답을 확인했으나, 항목에 CLI 표준 날짜 메타데이터(pubDate/dc:date/updated)가 없거나 비표준 형식이어서 참고 항목으로 분류하고 OPML에서 제외했습니다. |
| `fsc-press` | KR | [링크](https://www.fsc.go.kr/about/fsc_bbs_rss/?fid=0111) | 금융위원회 공식 RSS 안내에서 확인했으나 2026-12-30 점검 시 HTTP 503을 반환해 OPML 구독 목록에서 제외했습니다. |

## 4. 실행 가능한 무인증 CLI 클라이언트 (3종 구현 완료)

신규 등록한 해외 감독기관 API 중 인증키 없이 바로 조회 가능한 3개 API를 `fsc_clients.py` 및 `datahub.py`에 CLI 클라이언트로 구현하고 `check_access.py --live` 실호출 검증을 마쳤습니다.

```sh
# 1) 미국 FDIC BankFind: 자산 상위 은행 목록 / 특정 은행(CERT) 분기별 재무
python datahub.py fdic-bankfind institutions --limit 5
python datahub.py fdic-bankfind financials --cert 3510 --metric ROE --limit 4

# 2) 독일 연방은행(Bundesbank) SDMX-CSV: 10년물 국채(Bund) 일별 기준수익률
python datahub.py bundesbank-sdmx BBSSY D.REN.EUR.A630.000000WT1010.A 2026-12-15 2026-12-23

# 3) 말레이시아 중앙은행(BNM) Open API: 기준금리(OPR) / MYR 기준환율
python datahub.py bnm-open-api opr --year 2026
python datahub.py bnm-open-api fx --currency USD
```
