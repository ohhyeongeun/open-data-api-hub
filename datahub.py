"""Read-only data clients. No credentials are stored or logged."""
import argparse
import csv
import datetime as dt
import json
import io
import zipfile
from xml.etree import ElementTree as ET
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote, urlsplit
from email.utils import parsedate_to_datetime
from urllib.request import HTTPRedirectHandler, Request, build_opener

import institutions

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 4 * 1024 * 1024

class DataError(Exception):
    """Safe, actionable provider or input error."""

class ProviderConnectionError(DataError, ConnectionError):
    """No provider response was received."""

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def get_bytes(url, params=None, *, headers=None):
    maximum = 8 * 1024 * 1024 if url == institutions.REGISTERS["BR"] else MAX_BYTES
    if re.fullmatch(r"https://data\.sec\.gov/submissions/CIK[0-9]{10}\.json", url):
        maximum = 16 * 1024 * 1024
    target = url + ("?" + urlencode(params) if params else "")
    try:
        with build_opener(NoRedirect()).open(Request(target, headers={
            "Accept": "*/*", "User-Agent": "open-data-api-hub/0.2", **(headers or {})
        }), timeout=20) as response:
            payload = response.read(maximum + 1)
    except HTTPError as exc:
        exc.close()
        raise DataError(f"Provider returned HTTP {exc.code}; check access or quota.") from None
    except (URLError, TimeoutError, OSError):
        raise ProviderConnectionError("Provider connection failed or timed out.") from None
    if len(payload) > maximum:
        raise DataError(f"Response exceeds {maximum // 1048576} MiB; shorten the date range.")
    return payload

def get_json(url, params=None, *, headers=None):
    payload=get_bytes(url,params,headers={"Accept":"application/json", **(headers or {})})
    try:
        return json.loads(payload, parse_float=Decimal)
    except (ValueError, UnicodeError):
        raise DataError("Provider did not return valid JSON.") from None

def key(name):
    value = os.environ.get(name, "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_+/=.-]{0,255}", value):
        raise DataError(f"Set {name} to your own API key.")
    return value

def period(value, pattern, label):
    if not re.fullmatch(pattern, value):
        raise DataError(f"Invalid {label}.")
    return value

def days(start, end, limit):
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    if a.isoformat() != start or b.isoformat() != end or not 0 <= (b-a).days <= limit:
        raise DataError(f"Use ordered YYYY-MM-DD dates at most {limit} days apart.")
    return a, b

def number(x):
    if x is None or x in ("", ".", "-", "null"):
        return None
    try:
        d = Decimal(str(x))
    except InvalidOperation:
        raise DataError("Provider returned a nonnumeric value.") from None
    if not d.is_finite():
        raise DataError("Provider returned a nonfinite number.")
    return str(d)

def row(source, series, date, value=None, unit=None, **extra):
    return {"source":source,"series":series,"period":str(date),"value":number(value),
            "unit":unit,"metadata":extra}

def worldbank(a, fetch):
    country = period(a.country.upper(), r"[A-Z]{2,3}", "country code")
    indicator = period(a.series.upper(), r"[A-Z0-9]+(?:\.[A-Z0-9]+){0,11}", "indicator")
    if not 1960 <= a.start <= a.end <= 2100:
        raise DataError("Use ordered years between 1960 and 2100.")
    data = fetch(f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}",
                 {"format":"json", "date":f"{a.start}:{a.end}", "per_page":200})
    if isinstance(data,list) and len(data)==2 and data[1] is None and isinstance(data[0],dict) and data[0].get("total")==0:
        return []
    if not isinstance(data, list) or len(data) != 2 or not isinstance(data[1], list):
        raise DataError("World Bank returned no observations or an API error.")
    if int(data[0]["pages"]) > 1:
        raise DataError("World Bank result would be incomplete.")
    return [row("worldbank", indicator, r["date"], r["value"],
                r.get("unit") or ("USD" if indicator == "NY.GDP.MKTP.CD" else None),
                country=r.get("countryiso3code") or country) for r in data[1]]

def bls(a, fetch):
    series = period(a.series, r"[A-Z0-9]{3,30}", "BLS series")
    if not 1913 <= a.start <= a.end <= 2100 or a.end-a.start > 2:
        raise DataError("Use an ordered range of at most three calendar years.")
    data = fetch(f"https://api.bls.gov/publicAPI/v2/timeseries/data/{series}",
                 {"startyear":a.start,"endyear":a.end})
    if data.get("status") != "REQUEST_SUCCEEDED":
        raise DataError("BLS rejected the request.")
    entries = data["Results"]["series"]
    if len(entries) != 1 or entries[0]["seriesID"] != series:
        raise DataError("Unexpected BLS series in response.")
    return [row("bls", series, r["year"]+"-"+r["period"][1:], r["value"],
                observation_period=r["period"]) for r in entries[0]["data"]
            if re.fullmatch(r"M(?:0[1-9]|1[0-2])",r["period"])]

def nyfed(a, fetch):
    days(a.start, a.end, 366)
    data = fetch("https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json",
                 {"startDate":a.start,"endDate":a.end})
    return [row("nyfed", "EFFR", r["effectiveDate"], r["percentRate"], "%")
            for r in data["refRates"]]

def binance(a, fetch):
    symbol = period(a.symbol.upper(), r"[A-Z0-9]{3,24}", "futures symbol")
    data = fetch("https://fapi.binance.com/fapi/v1/ticker/24hr", {"symbol":symbol})
    if data.get("symbol") != symbol:
        raise DataError("Binance rejected or did not recognize the symbol.")
    close = dt.datetime.fromtimestamp(int(data["closeTime"])/1000,dt.timezone.utc)
    return [row("binance", symbol, close.isoformat(), data["lastPrice"],
                ("USDT" if symbol.endswith("USDT") else
                 "USDC" if symbol.endswith("USDC") else None),
                instrument="USD-M futures", field="lastPrice")]

def ecos(a, fetch):
    cycles = {"A":r"\d{4}", "Q":r"\d{4}Q[1-4]", "M":r"\d{4}(?:0[1-9]|1[0-2])"}
    if a.cycle == "D":
        days(a.start, a.end, 700)
        start, end = a.start.replace("-", ""), a.end.replace("-", "")
    else:
        start = period(a.start, cycles[a.cycle], "ECOS start period")
        end = period(a.end, cycles[a.cycle], "ECOS end period")
        if start > end or int(end[:4])-int(start[:4]) > 30:
            raise DataError("Use ordered periods within a 30-year range.")
    stat = period(a.table, r"[A-Z0-9]{4,16}", "ECOS table")
    items = [period(i, r"[A-Za-z0-9_-]{1,32}", "ECOS item") for i in a.items.split(",")]
    if not 1 <= len(items) <= 4:
        raise DataError("Supply one to four ECOS item codes.")
    url = "/".join(("https://ecos.bok.or.kr/api/StatisticSearch", quote(key("ECOS_API_KEY"),safe=""),
                    "json","kr","1","1000",stat,a.cycle,start,end,*items))
    data = fetch(url)
    if data.get("RESULT",{}).get("CODE") == "INFO-200":
        return []
    if "StatisticSearch" not in data:
        raise DataError("ECOS rejected the request; check key and series codes.")
    result = data["StatisticSearch"]
    rows = result["row"]
    if int(result["list_total_count"]) > len(rows):
        raise DataError("ECOS result would be incomplete; narrow the date range.")
    return [row("ecos",":".join([stat]+items),r["TIME"],r["DATA_VALUE"],r.get("UNIT_NAME"),
                item_codes=[r.get(f"ITEM_CODE{i}") for i in range(1,5)])
            for r in rows]

def dart(a, fetch):
    days(a.start,a.end,90)
    code = period(a.corp,r"[0-9]{8}","DART corporation code")
    rows = []
    params = {"crtfc_key":key("DART_API_KEY"),"corp_code":code,
              "bgn_de":a.start.replace("-",""),"end_de":a.end.replace("-",""),"page_count":100}
    for p in range(1,11):
        data = fetch("https://opendart.fss.or.kr/api/list.json",dict(params,page_no=p))
        if data.get("status") == "013" and p == 1:
            return []
        if data.get("status") != "000":
            raise DataError("OpenDART rejected the request; check key, dates or quota.")
        pages = int(data["total_page"])
        if pages > 10:
            raise DataError("More than 10 disclosure pages; shorten the date range.")
        for r in data["list"]:
            rid = period(r["rcept_no"], r"[0-9]{14}", "DART receipt number")
            rows.append(row("dart",code,r["rcept_dt"],receipt=rid,title=r["report_nm"],
                            url=f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rid}"))
        if p >= pages:
            return rows
    return rows

def fred(a, fetch):
    days(a.start,a.end,36525)
    code = period(a.series,r"[A-Z0-9_]{1,80}","FRED series")
    params = {"series_id":code,"api_key":key("FRED_API_KEY"),"file_type":"json",
              "observation_start":a.start,"observation_end":a.end,"limit":10000}
    if a.vintage:
        days(a.vintage,a.vintage,0)
        params.update(realtime_start=a.vintage,realtime_end=a.vintage)
    data = fetch("https://api.stlouisfed.org/fred/series/observations",params)
    if "error_code" in data:
        raise DataError("FRED rejected the request.")
    obs = data["observations"]
    if len(obs) != int(data["count"]):
        raise DataError("FRED response is incomplete; shorten the date range.")
    return [row("fred",code,r["date"],r["value"], vintage=a.vintage,
                realtime_start=r.get("realtime_start"),realtime_end=r.get("realtime_end")) for r in obs]

def boj(a, fetch):
    db = period(a.db.upper(),r"[A-Z0-9]{2,6}","BOJ database code")
    code = period(a.series.upper(),r"[A-Z0-9_]{3,80}","BOJ series code")
    for p in (a.start,a.end):
        period(p,r"[0-9]{4}(?:0[1-9]|1[0-2])","BOJ period (YYYYMM)")
    if a.start > a.end: raise DataError("Reversed date range.")
    data = fetch("https://www.stat-search.boj.or.jp/api/v1/getDataCode",
                 {"format":"json","lang":"en","db":db,"code":code,"startDate":a.start,"endDate":a.end})
    if int(data["STATUS"]) != 200 or data.get("NEXTPOSITION") not in (None,""):
        raise DataError("BOJ request failed or returned partial results.")
    output = []
    for s in data["RESULTSET"]:
        if s["SERIES_CODE"] != code: raise DataError("Unexpected BOJ series.")
        frequency = s["FREQUENCY"]
        for date,value in zip(s["VALUES"]["SURVEY_DATES"],s["VALUES"]["VALUES"],strict=True):
            p = str(date)
            if re.fullmatch(r"\d{8}",p): p = dt.datetime.strptime(p,"%Y%m%d").date().isoformat()
            elif re.fullmatch(r"\d{6}",p) and frequency == "QUARTERLY": p = p[:4]+"-Q"+str(int(p[4:]))
            elif re.fullmatch(r"\d{6}",p) and frequency == "MONTHLY": p = p[:4]+"-"+p[4:]
            output.append(row("boj",code,p,value,s.get("UNIT"),database=db,frequency=frequency,
                              label=s.get("NAME_OF_TIME_SERIES"),last_update=s.get("LAST_UPDATE")))
    return output

def codes(value, size=3):
    return period(value.upper(),rf"[A-Z]{{{size}}}","currency or economy code")

def table(data):
    result = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if not result.fieldnames:
        raise DataError("Provider returned an empty CSV.")
    result.fieldnames = [v.partition(":")[0].strip() for v in result.fieldnames]
    return result

def bis(a, fetch, raw):
    area = a.area.upper()
    if area != "ALL": codes(area,2)
    pattern = r"[0-9]{4}-(?:0[1-9]|1[0-2])" if a.frequency == "M" else r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    for d in (a.start,a.end):
        period(d,pattern,"BIS period")
        dt.date.fromisoformat(d if a.frequency == "D" else d+"-01")
    if a.start > a.end or int(a.end[:4])-int(a.start[:4]) > 30:
        raise DataError("Use ordered periods within 30 years.")
    if area=="ALL" and a.frequency=="D": days(a.start,a.end,731)
    payload = raw("https://data.bis.org/static/bulk/WS_CBPOL_csv_col.zip")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        name = "WS_CBPOL_csv_col.csv"
        if archive.getinfo(name).file_size > 16*1024*1024:
            raise DataError("BIS CSV exceeds the decompression limit.")
        data = table(archive.read(name))
    regions = set()
    output = []
    for r in data:
        region = r["REF_AREA"]
        if r["FREQ"] != a.frequency or (area != "ALL" and region != area): continue
        regions.add(region)
        for p,val in r.items():
            if p and re.fullmatch(pattern,p) and a.start <= p <= a.end and val not in (None,""):
                output.append(row("bis",f"WS_CBPOL.{a.frequency}.{region}",p,val,"%",
                                  economy=region,frequency=a.frequency,source_ref=r.get("SOURCE_REF")))
    if not regions: raise DataError("Economy or frequency not found in the BIS file.")
    return output

def ecb(a, fetch, raw):
    days(a.start,a.end,3660)
    currency = codes(a.currency)
    code = f"D.{currency}.EUR.SP00.A"
    csv_data = raw(f"https://data-api.ecb.europa.eu/service/data/EXR/{code}",
                   {"startPeriod":a.start,"endPeriod":a.end,"format":"csvdata"})
    data = table(csv_data)
    if not {"TIME_PERIOD","OBS_VALUE","CURRENCY","CURRENCY_DENOM"}.issubset(data.fieldnames):
        raise DataError("Unexpected ECB data format.")
    out = []
    for r in data:
        if (r["CURRENCY"],r["CURRENCY_DENOM"]) != (currency,"EUR"):
            raise DataError("Unexpected ECB currency pair.")
        out.append(row("ecb",code,r["TIME_PERIOD"],r["OBS_VALUE"],f"{currency}/EUR"))
    return out

def boc(a, fetch):
    days(a.start,a.end,3660)
    code = period(a.series,r"[A-Za-z0-9_-]{1,64}","Valet series")
    data = fetch(f"https://www.bankofcanada.ca/valet/observations/{code}/json",
                 {"start_date":a.start,"end_date":a.end})
    series = data["seriesDetail"][code]
    return [row("boc",code,r["d"],r.get(code,{}).get("v"),
                label=series.get("label")) for r in data["observations"]]

def bcb(a, fetch):
    start,end=days(a.start,a.end,3653)
    series = period(a.series,r"[0-9]{1,10}","SGS series")
    data = fetch(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{series}/dados",
                 {"formato":"json","dataInicial":start.strftime("%d/%m/%Y"),
                  "dataFinal":end.strftime("%d/%m/%Y")})
    return [row("bcb",series,dt.datetime.strptime(r["data"],"%d/%m/%Y").date().isoformat(),r["valor"],
                "% p.a." if series=="432" else None) for r in data]

def bcra(a, fetch):
    days(a.start,a.end,365)
    series = period(a.series,r"[0-9]{1,8}","BCRA variable")
    data = fetch(f"https://api.bcra.gob.ar/estadisticas/v4.0/monetarias/{series}",
                 {"desde":a.start,"hasta":a.end})
    if int(data["status"]) != 200: raise DataError("BCRA returned an API error.")
    rows = []
    for r in data["results"]:
        if str(r["idVariable"]) != series: raise DataError("Unexpected BCRA variable.")
        rows.extend(row("bcra",series,x["fecha"],x["valor"]) for x in r["detalle"])
    if len(rows) < int(data["metadata"]["resultset"]["count"]):
        raise DataError("BCRA result is incomplete.")
    return rows

def nbp(a, fetch):
    days(a.start,a.end,92)
    c = codes(a.currency)
    data = fetch(f"https://api.nbp.pl/api/exchangerates/rates/a/{c}/{a.start}/{a.end}/",{"format":"json"})
    if data["code"] != c or data["table"] != "A": raise DataError("Unexpected NBP rate.")
    return [row("nbp",c,r["effectiveDate"],r["mid"],f"PLN/{c}") for r in data["rates"]]

def nbu(a, fetch):
    start,end = days(a.start,a.end,366)
    c = codes(a.currency)
    data = fetch("https://bank.gov.ua/NBU_Exchange/exchange_site",
                 {"start":start.strftime("%Y%m%d"),"end":end.strftime("%Y%m%d"),
                  "valcode":c.lower(),"sort":"exchangedate","order":"asc","json":""})
    return [row("nbu",c,dt.datetime.strptime(r["exchangedate"],"%d.%m.%Y").date().isoformat(),
                r["rate_per_unit"],f"UAH/{c}") for r in data if r["cc"] == c]

def norges(a, fetch, raw):
    days(a.start,a.end,3660)
    c = codes(a.currency)
    code=f"B.{c}.NOK.SP"
    data = table(raw(f"https://data.norges-bank.no/api/data/EXR/{code}",
                     {"startPeriod":a.start,"endPeriod":a.end,"format":"sdmx-csv"}))
    result = []
    for r in data:
        if r["BASE_CUR"].partition(":")[0]!=c or r["QUOTE_CUR"].partition(":")[0]!="NOK":
            raise DataError("Unexpected Norges Bank currency pair.")
        factor=Decimal(10)**int(r["UNIT_MULT"].partition(":")[0])
        result.append(row("norges",code,r["TIME_PERIOD"],Decimal(r["OBS_VALUE"])/factor,f"NOK/{c}"))
    return result

def rba(a, fetch, raw):
    days(a.start,a.end,36525)
    rates=csv.reader(io.StringIO(raw("https://www.rba.gov.au/statistics/tables/csv/f1-data.csv").decode("utf-8-sig")))
    code="FIRMMCRTD"
    for r in rates:
        if r and r[0]=="Series ID":
            index=r.index(code)
            break
    else: raise DataError("RBA cash rate series is missing.")
    months = {s:i for i,s in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),1)}
    result=[]
    for r in rates:
        if not r or not r[0]: continue
        day,month,year=r[0].split("-")
        p=dt.date(int(year),months[month],int(day)).isoformat()
        if a.start<=p<=a.end: result.append(row("rba",code,p,r[index],"%"))
    return result

def imf(a, fetch):
    ind=period(a.series.upper(),r"[A-Z][A-Z0-9_]{1,40}","DataMapper indicator")
    c=codes(a.country)
    if not 1980<=a.start<=a.end<=2100: raise DataError("Use ordered years from 1980 to 2100.")
    years=[str(i) for i in range(a.start,a.end+1)]
    data=fetch(f"https://www.imf.org/external/datamapper/api/v2/{ind}/{c}",{"periods":",".join(years)})
    rows=data["values"][ind].get(c)
    if rows is None: return []
    meta=data.get("indicators",{}).get(ind,{})
    projection=meta.get("projection-year")
    return [row("imf",ind,y,rows[y],meta.get("unit"),
                economy=c,may_include_forecasts=True,dataset=meta.get("dataset","DataMapper"),
                release=meta.get("source"),projection_year=projection)
            for y in years if y in rows]

def jquants(a, fetch):
    days(a.start,a.end,366)
    code=period(a.symbol.upper(),r"[0-9][A-Z0-9]{3,4}","JPX issue code")
    params={"code":code,"from":a.start,"to":a.end}
    headers={"x-api-key":key("JQUANTS_API_KEY")}
    out=[]
    seen=set()
    for _ in range(10):
        data=fetch("https://api.jquants.com/v2/equities/bars/daily",params,headers=headers)
        for r in data["data"]:
            returned = str(r["Code"])
            if returned != code and not (len(code)==4 and returned==code+"0"):
                raise DataError("Unexpected JPX issue code in response.")
            out.append(row("jquants",returned,r["Date"],r["C"],"JPY",price="unadjusted_close",
                           open=number(r.get("O")),high=number(r.get("H")),low=number(r.get("L")),
                           volume=number(r.get("Vo")),adjusted_close=number(r.get("AdjC"))))
        cursor=data.get("pagination_key")
        if not cursor: return out
        if cursor in seen: raise DataError("J-Quants repeated a pagination key.")
        seen.add(cursor)
        params={**params,"pagination_key":cursor}
    raise DataError("J-Quants result exceeds 10 pages.")

def kr_stocks(a, fetch):
    start,end=days(a.start,a.end,366)
    code=period(a.symbol,r"[0-9A-Z]{6}","KRX short ticker")
    params={"serviceKey":key("DATA_GO_KR_API_KEY"),"resultType":"json",
            "srtnCd":code,"beginBasDt":start.strftime("%Y%m%d"),"endBasDt":end.strftime("%Y%m%d"),
            "pageNo":1,"numOfRows":500}
    result=fetch("https://apis.data.go.kr/1160100/GetStockSecuritiesInfoService_V3/getStockPriceInfo_V3",params)["response"]
    if result["header"]["resultCode"] not in ("00","0",0): raise DataError("Korean stock API rejected the request.")
    body=result["body"]
    if int(body["totalCount"])==0:return []
    items=body["items"]["item"]
    if isinstance(items,dict):items=[items]
    if len(items)!=int(body["totalCount"]):raise DataError("Korean stock result is incomplete.")
    out=[]
    for r in items:
        if r["srtnCd"] != code:raise DataError("Unexpected Korean ticker returned.")
        d=dt.datetime.strptime(r["basDt"],"%Y%m%d").date().isoformat()
        out.append(row("kr-stocks",code,d,r["clpr"],"KRW",price="unadjusted_close",
                       name=r.get("itmsNm"),isin=r.get("isinCd"),market=r.get("mrktCtg") or r.get("mrktCls"),
                       open=number(r.get("mkp")),high=number(r.get("hipr")),low=number(r.get("lopr")),
                       volume=number(r.get("trqu"))))
    return out

def kosis(a, fetch):
    series = period(a.user_stats_id,r"[A-Za-z0-9_./-]{3,180}","registered KOSIS table ID")
    if not 1 <= a.count <= 36: raise DataError("Use 1 to 36 recent periods.")
    data = fetch("https://kosis.kr/openapi/statisticsData.do",
                 {"method":"getList","format":"json","jsonVD":"Y",
                  "apiKey":key("KOSIS_API_KEY"),"userStatsId":series,
                  "prdSe":a.frequency,"newEstPrdCnt":a.count})
    if not isinstance(data,list):raise DataError("KOSIS rejected the API key or registered table.")
    return [row("kosis",r.get("TBL_ID") or series,r["PRD_DE"],r["DT"],r.get("UNIT_NM"),
                item_id=r.get("ITM_ID"),item=r.get("ITM_NM"),
                category_codes=[r.get(f"C{i}") for i in range(1,9)], frequency=a.frequency)
            for r in data]

def treasury(a, fetch):
    days(a.start,a.end,366)
    root="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"
    if a.dataset=="debt":
        path,datefield="v2/accounting/od/debt_to_penny","record_date"
    else:
        path,datefield="v1/accounting/od/auctions_query","auction_date"
    data=fetch(root+path,{"filter":f"{datefield}:gte:{a.start},{datefield}:lte:{a.end}",
                          "page[size]":500,"sort":datefield})
    if len(data["data"]) != int(data["meta"]["total-count"]):
        raise DataError("US Treasury result is incomplete; shorten the date range.")
    if a.dataset=="debt":
        return [row("treasury","us-federal-gross-debt",r[datefield],r["tot_pub_debt_out_amt"],"USD",
                    debt_held_by_public=number(r["debt_held_public_amt"]),
                    intragovernmental_holdings=number(r["intragov_hold_amt"])) for r in data["data"]]
    return [row("treasury",r["cusip"],r[datefield],number(r["offering_amt"]),"USD",
                measure="offering_amount",term=r.get("security_term"),security_type=r.get("security_type"),
                maturity_date=r.get("maturity_date"),issue_date=r.get("issue_date"),
                price_per_100=number(r.get("price_per100"))) for r in data["data"]]

def ecb_yield(a, fetch, raw):
    days(a.start,a.end,3660)
    maturity=period(a.maturity.upper(),r"(?:[1-9]|[12][0-9]|30)Y","ECB yield maturity (1Y–30Y)")
    code=f"B.U2.EUR.4F.G_N_A.SV_C_YM.SR_{maturity}"
    data=table(raw(f"https://data-api.ecb.europa.eu/service/data/YC/{code}",
                   {"startPeriod":a.start,"endPeriod":a.end,"format":"csvdata"}))
    out=[]
    for r in data:
        if r["KEY"]!="YC."+code: raise DataError("Unexpected ECB yield series.")
        out.append(row("ecb-yield",code,r["TIME_PERIOD"],r["OBS_VALUE"],"% p.a.",
                       curve="EUR AAA government nominal spot, estimated"))
    return out

def jgb(a, fetch, raw):
    days(a.start,a.end,36525)
    term=period(a.maturity.upper(),r"(?:[1-9]|10|15|20|25|30|40)Y","JGB maturity")
    body=raw("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv")
    lines=io.StringIO(body.decode("utf-8-sig"))
    next(lines)
    data=csv.DictReader(lines)
    if term not in (data.fieldnames or []):raise DataError("JGB maturity is not in the file.")
    rows=[]
    for r in data:
        if not (r.get("Date") or "").strip(): continue
        date=dt.datetime.strptime(r["Date"].strip(),"%Y/%m/%d").date().isoformat()
        if a.start<=date<=a.end:
            rows.append(row("jgb",term,date,r[term].strip(),"% p.a.",instrument="Japanese government bond"))
    return rows

def us_yield(a, fetch, raw):
    start,end=days(a.start,a.end,95)
    mapping={"1M":"BC_1MONTH","2M":"BC_2MONTH","3M":"BC_3MONTH","4M":"BC_4MONTH",
             "6M":"BC_6MONTH","1Y":"BC_1YEAR","2Y":"BC_2YEAR","3Y":"BC_3YEAR","5Y":"BC_5YEAR",
             "7Y":"BC_7YEAR","10Y":"BC_10YEAR","20Y":"BC_20YEAR","30Y":"BC_30YEAR"}
    term=a.maturity.upper()
    if term not in mapping: raise DataError("Unknown US Treasury par yield maturity.")
    rows=[]
    cursor=start.replace(day=1)
    while cursor <= end:
        payload=raw("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml",
                    {"data":"daily_treasury_yield_curve","field_tdr_date_value_month":cursor.strftime("%Y%m")})
        tree=ET.fromstring(payload)
        if tree.tag.rsplit("}",1)[-1]!="feed":
            raise DataError("Unexpected US Treasury XML feed.")
        for props in tree.findall(".//{*}properties"):
            values={x.tag.rsplit("}",1)[-1]:x.text for x in props}
            p=values["NEW_DATE"][:10]
            if a.start<=p<=a.end:
                rows.append(row("us-yield",term,p,values.get(mapping[term]),"% p.a.",
                                curve="US Treasury nominal par yield"))
        cursor=(cursor.replace(day=28)+dt.timedelta(days=4)).replace(day=1)
    return rows

def sovereign(a, fetch):
    c=codes(a.country)
    if not 1980<=a.start<=a.end<=2100 or a.end-a.start>30:
        raise DataError("Use an ordered range of at most 31 years since 1980.")
    specs=json.loads((ROOT/"sovereign_metrics.json").read_text(encoding="utf-8"))
    if a.metric:
        wanted=set(a.metric)
        specs=[s for s in specs if s["id"] in wanted]
        if len(specs)!=len(wanted):
            raise DataError("Unknown sovereign metric; see sovereign_metrics.json.")
    countries = fetch("https://api.worldbank.org/v2/country/"+c,{"format":"json"})
    if (not isinstance(countries,list) or len(countries)!=2 or not isinstance(countries[1],list)
            or not any(r.get("id")==c and r.get("region",{}).get("id") not in (None,"","NA") for r in countries[1])):
        raise DataError("Country/economy code is unknown or is a regional aggregate.")
    output=[]
    for spec in specs:
        provider = spec["provider"]
        args=argparse.Namespace(country=c,series=spec["series"],start=a.start,end=a.end)
        try:
            got=(imf if provider=="imf" else worldbank)(args,fetch)
        except (DataError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
            got=None
        if got is None:
            raise DataError(f"{provider}/{spec['series']} failed; no partial data exported. Retry or use --metric.")
        by_year={r["period"]:r for r in got}
        if len(by_year)!=len(got) or any(
            not re.fullmatch(r"[0-9]{4}",year) or not a.start<=int(year)<=a.end
            for year in by_year
        ):
            raise DataError("Sovereign source returned duplicate or out-of-range years.")
        for year in map(str,range(a.start,a.end+1)):
            obs=by_year.get(year,{})
            metadata=obs.get("metadata",{})
            value=obs.get("value")
            output.append(row(provider,spec["series"],year,value,spec["unit"],**{
                **metadata,"country":c,"metric":spec["id"],"topic":spec["topic"],"scope":spec["scope"],
                "coverage":"reported" if value is not None else "not_reported",
                "vintage_controlled":False
            }))
    return output

def sovereign_events(a, fetch):
    c = None if a.country.upper()=="ALL" else codes(a.country)
    if a.start or a.end:
        days(a.start or "1900-01-01",a.end or "2100-12-31",74000)
    reg=json.loads((ROOT/"sovereign_events.json").read_text(encoding="utf-8"))
    return [row("sovereign-events",r["id"],r["date"],r["amount_millions"],
                f"million {r['currency']}" if r["currency"] else None,
                country=r["country"],event_type=r["type"],actor=r["actor"],
                program=r.get("program"),scope=r["scope"],source_url=r["source_url"],
                coverage="selected historical example")
            for r in reg["events"]
            if (c is None or r["country"]==c) and (not a.start or r["date"]>=a.start)
            and (not a.end or r["date"]<=a.end) and (not a.event_type or r["type"]==a.event_type)]


def waedge_news(a, fetch, raw):
    if not 1<=a.limit<=50:
        raise DataError("Use a feed limit between 1 and 50.")
    payload=raw("https://news.waedge.ai/rss.xml").decode("utf-8-sig")
    if "<!doctype" in payload.lower() or "<!entity" in payload.lower():
        raise DataError("Unsupported declaration in WAEDGE RSS.")
    root=ET.fromstring(payload)
    channel=root.find("channel")
    if root.tag!="rss" or channel is None:
        raise DataError("WAEDGE NEWS did not return an RSS channel.")
    rows={}
    for item in channel.findall("item"):
        url=(item.findtext("link") or "").strip()
        path=urlsplit(url)
        if path.scheme!="https" or path.netloc!="news.waedge.ai" or not path.path.startswith("/"):
            continue
        if path.query or path.fragment or not re.fullmatch(r"/[A-Za-z0-9_/-]+\.html",path.path):
            continue
        title=(item.findtext("title") or "").strip()
        date=(item.findtext("pubDate") or "").strip()
        cats=[z.text.strip() for z in item.findall("category") if z.text and z.text.strip()]
        if not title or not date or (a.category and not any(a.category.casefold() in c.casefold() for c in cats)):
            continue
        try:
            instant=parsedate_to_datetime(date)
            if instant.tzinfo is None: continue
            timestamp=instant.astimezone(dt.timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            continue
        rowdata=row("waedge-news",url,timestamp,None,title=title,url=url,categories=cats,
                    publisher="WAEDGE NEWS",scope="RSS metadata only")
        if url not in rows or rows[url]["period"] < timestamp:
            rows[url]=rowdata
    return sorted(rows.values(),key=lambda r:(r["period"],r["series"]),reverse=True)[:a.limit]


def finance_rss(a, fetch, raw):
    from financial_feeds import FeedError, read_feed
    try:
        return read_feed(a.feed, limit=a.limit, since=a.since, category=a.category, raw=raw)
    except FeedError as exc:
        raise DataError(str(exc)) from None

def rss_rates(a, fetch, raw):
    from financial_feeds import FeedError, read_numeric_feed
    try:
        return read_numeric_feed(a.feed, since=a.since, raw=raw)
    except FeedError as exc:
        raise DataError(str(exc)) from None


def fdic_bankfind(a, fetch):
    from fsc_clients import fdic_bankfind as _fdic_bankfind
    return _fdic_bankfind(a, fetch, DataError=DataError, period=period, row=row)

def bundesbank_sdmx(a, fetch, raw):
    from fsc_clients import bundesbank_sdmx as _bundesbank_sdmx
    return _bundesbank_sdmx(a, fetch, raw, DataError=DataError, period=period, days=days, row=row)

def bnm_open_api(a, fetch):
    from fsc_clients import bnm_open_api as _bnm_open_api
    return _bnm_open_api(a, fetch, DataError=DataError, period=period, row=row)

def institution_query(a, fetch, raw):
    return institutions.query(a, fetch, raw, row=row, error=DataError)


RAW_HANDLERS = {f.__name__.replace("_","-"):f for f in
                (bis,ecb,norges,rba,ecb_yield,jgb,us_yield,waedge_news,finance_rss,rss_rates,bundesbank_sdmx)}

RAW_HANDLERS.update(dict.fromkeys(institutions.COMMANDS, institution_query))

HARDWARE_SERIES = {
    "computers": ("PCU334111334111","electronic computer manufacturing"),
    "storage": ("PCU334112334112","computer storage device manufacturing"),
    "semiconductors": ("PCU334413334413","semiconductors and related device manufacturing"),
}

def hardware_ppi(a, fetch):
    code,label=HARDWARE_SERIES[a.component]
    out=bls(argparse.Namespace(series=code,start=a.start,end=a.end),fetch)
    for r in out:
        r["source"]="hardware-ppi"
        r["unit"]="index (series-specific base)"
        r["metadata"].update(component=a.component,label=label,
                             scope="US producer prices; not retail component prices")
    return out

def azure_gpu(a, fetch):
    sku=period(a.sku,r"Standard_[A-Za-z0-9_]{2,80}","Azure ARM SKU")
    region=period(a.region,r"[a-z0-9]{2,40}","Azure ARM region")
    if not sku.startswith(("Standard_NC","Standard_ND","Standard_NV")):
        raise DataError("Choose an Azure NC, ND or NV GPU SKU.")
    url="https://prices.azure.com/api/retail/prices"
    params={"$filter":f"serviceName eq 'Virtual Machines' and armRegionName eq '{region}' and armSkuName eq '{sku}'"}
    checked=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    seen=set()
    out=[]
    for _ in range(5):
        d=fetch(url,params)
        for r in d["Items"]:
            if (r["armSkuName"]!=sku or r["armRegionName"]!=region or r.get("unitOfMeasure")!="1 Hour"
                or r.get("type") not in ("Consumption","DevTestConsumption") or r.get("currencyCode")!="USD"):
                continue
            label=r["skuName"]
            if r["type"]=="DevTestConsumption": tier="dev-test"
            elif "low priority" in label.casefold(): tier="low-priority"
            elif "spot" in label.casefold(): tier="spot"
            else: tier="pay-as-you-go"
            os_name="windows" if "windows" in r["productName"].casefold() else "base VM (no Windows label)"
            effective=r["effectiveStartDate"]
            rate=number(r["retailPrice"])
            if rate is None: continue
            ident=(r["meterId"],r["skuId"],effective,r["type"],str(r.get("tierMinimumUnits")),rate)
            if ident in seen: continue
            seen.add(ident)
            out.append(row("azure-gpu",sku,checked,rate,"USD/VM-hour",
                region=region,tier=tier,os_variant=os_name,tariff_effective_start=effective,
                meter_id=r["meterId"],provider_sku_id=r["skuId"],minimum_units=number(r.get("tierMinimumUnits")),
                scope="retail list snapshot; not billed price or historical observation"))
        next_page=d.get("NextPageLink")
        if not next_page:return out
        path=urlsplit(next_page)
        if path.scheme!="https" or path.netloc!="prices.azure.com" or path.path!="/api/retail/prices":
            raise DataError("Azure returned an unexpected continuation URL.")
        url,params=next_page,None
    raise DataError("Azure result exceeds five pages; refusing truncated output.")

def deribit(a, fetch):
    data=fetch("https://www.deribit.com/api/v2/public/get_book_summary_by_currency",
               {"currency":a.currency,"kind":a.kind})
    if data.get("error"):raise DataError("Deribit rejected the market-data request.")
    out=[]
    for r in data["result"]:
        if r.get("base_currency") and r["base_currency"]!=a.currency: continue
        name=r["instrument_name"]
        if not re.fullmatch(r"[A-Z0-9_.-]{1,80}",name): raise DataError("Invalid Deribit instrument.")
        quote_currency=period(r["quote_currency"],r"[A-Z0-9]{2,12}","Deribit quote currency")
        timestamp=dt.datetime.fromtimestamp(int(r["creation_timestamp"])/1000,dt.timezone.utc).isoformat()
        out.append(row("deribit",name,timestamp,r["mark_price"],quote_currency,
                       instrument_type=a.kind,base_currency=r.get("base_currency") or a.currency,
                       measure="mark price",bid=number(r.get("bid_price")),ask=number(r.get("ask_price")),
                       implied_volatility_pct=number(r.get("mark_iv")),
                       open_interest_provider_units=number(r.get("open_interest")),scope="crypto derivatives"))
    return out

def cftc_cot(a, fetch):
    days(a.start,a.end,3660)
    code=period(a.code,r"[0-9A-Z]{6}","CFTC contract market code")
    mode="FutOnly" if a.report=="futures" else "Combined"
    where=(f"cftc_contract_market_code='{code}' AND futonly_or_combined='{mode}' "
           f"AND report_date_as_yyyy_mm_dd between '{a.start}T00:00:00' and '{a.end}T23:59:59'")
    data=fetch("https://publicreporting.cftc.gov/resource/rxbv-e226.json",
               {"$where":where,"$order":"report_date_as_yyyy_mm_dd","$limit":600})
    if len(data)>=600:raise DataError("CFTC result may exceed the row limit.")
    out=[]
    for r in data:
        if r["cftc_contract_market_code"]!=code or r["futonly_or_combined"]!=mode:
            raise DataError("CFTC returned a different contract or report.")
        date=r["report_date_as_yyyy_mm_dd"][:10]
        out.append(row("cftc-cot",code,date,r["open_interest_all"],"contracts",
                       label=r.get("market_and_exchange_names"),report=a.report,
                       measure="total open interest (weekly positioning, not futures price)",
                       managed_money_long=number(r.get("m_money_positions_long_all")),
                       managed_money_short=number(r.get("m_money_positions_short_all"))))
    return out

def eia_oil(a, fetch):
    days(a.start,a.end,3660)
    code={"wti":"RWTC","brent":"RBRTE"}[a.series]
    data=fetch("https://api.eia.gov/v2/petroleum/pri/spt/data/",
               {"api_key":key("EIA_API_KEY"),"frequency":"daily","data[0]":"value",
                "facets[series][]":code,"start":a.start,"end":a.end,"length":5000,
                "sort[0][column]":"period","sort[0][direction]":"asc"})
    if data.get("error"):raise DataError("EIA rejected the data request.")
    response=data["response"]
    if len(response["data"])!=int(response["total"]):
        raise DataError("EIA returned an incomplete result.")
    out=[]
    for r in response["data"]:
        if r["series"]!=code or str(r.get("units","$/BBL")).upper().replace(" ","") not in ("$/BARRELS","$/BARREL","$/BBL","DOLLARSPERBARREL"):
            raise DataError("EIA returned an unexpected series or unit.")
        out.append(row("eia-oil",code,r["period"],r["value"],"USD/barrel",
                       benchmark=a.series,measure="daily crude oil spot price; not futures"))
    return out

def twelve_equity(a, fetch):
    days(a.start,a.end,3660)
    symbol=period(a.symbol.upper(),r"[A-Z0-9][A-Z0-9._-]{0,23}","equity symbol")
    exchange=period(a.exchange.upper(),r"[A-Z0-9][A-Z0-9 ._-]{0,23}","exchange")
    data=fetch("https://api.twelvedata.com/time_series",
               {"symbol":symbol,"exchange":exchange,"interval":"1day","start_date":a.start,"end_date":a.end,
                "outputsize":5000},headers={"Authorization":"apikey "+key("TWELVE_DATA_API_KEY")})
    if data.get("status")!="ok":raise DataError("Twelve Data rejected the request or the plan does not cover this market.")
    meta=data["meta"]
    if meta["symbol"].upper()!=symbol or exchange not in (str(meta.get("exchange","")).upper(),str(meta.get("mic_code","")).upper()):
        raise DataError("Twelve Data returned a different symbol or exchange.")
    if meta.get("type","").casefold() not in ("common stock","preferred stock","etf","depositary receipt","adr","reit"):
        raise DataError("Twelve Data did not identify this symbol as an equity or ETF.")
    currency=period(meta["currency"],r"[A-Za-z]{3}","equity quote currency")
    return [row("twelve-equity",symbol,r["datetime"],r["close"],currency,
                exchange=meta.get("exchange"),mic=meta.get("mic_code"),measure="daily close",
                open=number(r.get("open")), high=number(r.get("high")),low=number(r.get("low")),
                volume=number(r.get("volume")),scope="provider plan/license applies; no implied adjustment convention")
            for r in data["values"]]

WAISOD_ORIGIN = "https://oapi.waiker.ai"
WAISOD_WINDOW = "provider-returned window; full history not guaranteed"
WAISOD_SECURITY_FIELDS = (
    "ticker", "securityName", "securityNameKo", "headQuarterCountryCode",
    "exchangeCountryCode", "isin", "sedol", "cusip", "ric", "cik",
    "economicSector", "businessSector", "industryGroup", "industry", "subIndustry",
    "listingStatus", "foundationDt", "listedDt", "delistedDt", "exchange", "exchangeKo",
    "listedMarket", "listedMarketKo", "lsegListedMarketCode", "lsegListedMarket",
)
WAISOD_PRICE_FIELDS = (
    "close", "open", "high", "low", "closeAdj", "openAdj", "highAdj", "lowAdj",
    "closeDivAdj", "openDivAdj", "highDivAdj", "lowDivAdj", "volume",
)

def waisod_headers():
    product_key = key("WAISOD_PRODUCT_KEY")
    authorization = os.environ.get("WAISOD_AUTHORIZATION", "")
    # This is the exact provider-issued Authorization value, not a key in a URL.
    if (not 1 <= len(authorization) <= 8192 or authorization != authorization.strip()
            or any(ord(c) < 32 or ord(c) > 126 for c in authorization)):
        raise DataError("Set WAISOD_AUTHORIZATION to your provider-issued Authorization header value.")
    return {"Waiker-Product-Key": product_key, "Authorization": authorization}

def waisod_records(payload):
    """Accept a v1 data array or a complete, documented success envelope."""
    if isinstance(payload, list):
        records = payload
    elif isinstance(payload, dict):
        allowed = {"code", "status", "message", "timestamp", "data",
                   "page", "size", "totalPage", "totalCount"}
        if (set(payload) - allowed or payload.get("code") != "OK"
                or type(payload.get("status")) is not int or payload["status"] != 200
                or payload.get("message") != "SUCCESS"):
            raise DataError("WAISOD rejected the request or returned an unsupported response envelope.")
        records = payload.get("data")
        paging = {"page", "size", "totalPage", "totalCount"}
        if paging.intersection(payload):
            if (not paging.issubset(payload)
                    or any(type(payload[k]) is not int for k in paging)
                    or not isinstance(records, list)
                    or payload["page"] not in (0, 1) or payload["size"] < 1
                    or payload["totalPage"] not in (0, 1)
                    or (payload["totalPage"] == 0 and records)
                    or payload["totalCount"] != len(records)
                    or payload["size"] < len(records)):
                raise DataError("WAISOD returned a paginated or incomplete result; refusing partial output.")
    else:
        raise DataError("WAISOD returned an unsupported response shape.")
    if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
        raise DataError("WAISOD did not return a list of records.")
    return records

def waisod_symbol(value):
    return period(value.upper(), r"[A-Z0-9][A-Z0-9._:-]{0,63}", "WAISOD ticker")

def waisod_get(path, symbol, fetch):
    records = waisod_records(fetch(WAISOD_ORIGIN + path, {"ticker": symbol}, headers=waisod_headers()))
    for record in records:
        if not isinstance(record.get("ticker"), str) or record["ticker"].upper() != symbol:
            raise DataError("WAISOD returned a different or missing ticker.")
    return records

def waisod_date(value):
    if not isinstance(value, str):
        raise DataError("WAISOD returned an invalid observation date.")
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError:
        raise DataError("WAISOD returned an invalid observation date.") from None
    if parsed.isoformat() != value:
        raise DataError("WAISOD returned an invalid observation date.")
    return value

def waisod_security(a, fetch):
    symbol = waisod_symbol(a.ticker)
    records = waisod_get("/v1/basic/common/security/master", symbol, fetch)
    checked = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    out = []
    for record in records:
        if "securityName" not in record:
            raise DataError("WAISOD returned an incomplete security-master record.")
        details = {field: record.get(field) for field in WAISOD_SECURITY_FIELDS}
        for field, value in details.items():
            expected = bool if field == "listingStatus" else str
            if value is not None and not isinstance(value, expected):
                raise DataError("WAISOD returned an invalid security-master field.")
        out.append(row("waisod-security", symbol, checked, None, None, **details,
                       date_basis="retrieval time; not a historical as-of date",
                       scope="current security-master snapshot; no point-in-time guarantee"))
    return out

def waisod_prices(a, fetch):
    symbol = waisod_symbol(a.ticker)
    start, end = getattr(a, "start", None), getattr(a, "end", None)
    if (start is None) != (end is None):
        raise DataError("Provide both --start and --end for a local date filter.")
    if start is not None:
        try:
            first, last = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
        except (TypeError, ValueError):
            raise DataError("Use ordered YYYY-MM-DD dates for the local filter.") from None
        if first.isoformat() != start or last.isoformat() != end or first > last:
            raise DataError("Use ordered YYYY-MM-DD dates for the local filter.")
    field = getattr(a, "field", "close")
    if field not in ("close", "closeAdj", "closeDivAdj"):
        raise DataError("Choose close, closeAdj or closeDivAdj for the price field.")
    records = waisod_get("/v1/basic/common/close-price", symbol, fetch)
    out, seen = [], set()
    for record in records:
        date = waisod_date(record.get("tradeDate"))
        if date in seen:
            raise DataError("WAISOD returned duplicate price dates; refusing ambiguous observations.")
        seen.add(date)
        if field not in record:
            raise DataError("WAISOD did not return the selected price field.")
        values = {name: number(record.get(name)) for name in WAISOD_PRICE_FIELDS}
        if start is not None and not start <= date <= end:
            continue
        out.append(row("waisod-prices", symbol, date, values[field], None, **values,
                       ticker=record["ticker"], field=field, currency=None,
                       date_basis="provider tradeDate", scope=WAISOD_WINDOW,
                       local_filter_start=start, local_filter_end=end))
    return out

def waisod_financials(a, fetch):
    symbol = waisod_symbol(a.ticker)
    records = waisod_get("/v1/basic/common/financial-statement", symbol, fetch)
    out = []
    for record in records:
        date = waisod_date(record.get("issuedDt"))
        ledger = record.get("ledgerAccount")
        if (not isinstance(ledger, (str, int)) or isinstance(ledger, bool)
                or not str(ledger).strip() or "valueAccount" not in record):
            raise DataError("WAISOD returned an invalid financial-statement record.")
        details = {field: record.get(field) for field in
                   ("statement", "currency", "filingLink", "filingType")}
        if any(value is not None and not isinstance(value, str) for value in details.values()):
            raise DataError("WAISOD returned an invalid financial-statement field.")
        out.append(row("waisod-financials", f"{symbol}:{details['statement'] or ''}:{ledger}",
                       date, record["valueAccount"], None, ticker=record["ticker"],
                       ledgerAccount=str(ledger), **details, measure="valueAccount",
                       date_basis="provider issuedDt; not a fiscal period or point-in-time guarantee",
                       scope=WAISOD_WINDOW))
    return out

HANDLERS = {f.__name__:f for f in (worldbank,bls,nyfed,binance,ecos,dart,fred,boj,boc,bcb,bcra,nbp,nbu,imf,jquants,kosis,treasury)}
HANDLERS.update(RAW_HANDLERS)
HANDLERS.update({"kr-stocks":kr_stocks,"sovereign":sovereign,"sovereign-events":sovereign_events})
HANDLERS.update({f.__name__.replace("_","-"):f for f in (hardware_ppi,azure_gpu,deribit,cftc_cot,eia_oil,twelve_equity)})
HANDLERS.update({f.__name__.replace("_", "-"):f for f in (waisod_security,waisod_prices,waisod_financials,fdic_bankfind,bnm_open_api)})
FIELDS = ("source","series","period","value","unit","metadata")

def _probe_evidence(report):
    if (not isinstance(report, dict) or report.get("schema_version") != 1
            or report.get("personal_credentials_used") is not False
            or not isinstance(report.get("results"), list)):
        return {}
    return {(r["provider"], r.get("probe_id")): r for r in report["results"]
            if isinstance(r, dict) and isinstance(r.get("provider"), str)
            and (r.get("probe_id") is None or isinstance(r["probe_id"], str))}

def catalog_availability(profiles, report):
    """Join saved probe evidence to the exact checked command, without networking."""
    evidence = _probe_evidence(report)
    result = {}
    for profile in profiles:
        group = ("local" if profile["delivery"] == "local" else
                 "no-key" if profile["access"] == "no_key" else "personal-setup")
        checks = []
        for probe in profile.get("probes", []):
            check = evidence.get((profile["id"], probe["id"]))
            if check and check.get("args") == probe["args"]:
                checks.append(check)
        if group == "personal-setup":
            status = "requires_setup"
        elif group == "local":
            status = "local_only"
        elif not checks:
            status = "not_tested"
        elif (len(checks) == len(profile.get("probes", [])) and
              all(c["status"] == "verified_live" for c in checks)):
            status = "verified_live"
        elif any(c["status"] == "verified_live" for c in checks):
            status = "partial"
        else:
            status = "not_verified"
        dates = [c["checked_at"] for c in checks if c.get("checked_at")]
        result[profile["id"]] = {
            "access_group": group, "scope": profile["scope"],
            "delivery": profile["delivery"], "verification_status": status,
            "checked_at": max(dates) if dates else None,
            "prior_failure": any(previous.get("status") in ("failed", "empty", "no_numeric_data")
                                 for check in checks for previous in check.get("previous_checks", [])),
            "settings": profile["settings"],
        }
    return result

def filtered_catalog(a, catalog):
    profiles = json.loads((ROOT / "access_profiles.json").read_text(encoding="utf-8"))["profiles"]
    evidence_path = ROOT / "access_checks.json"
    report = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else {}
    availability = catalog_availability(profiles, report)
    entries = []
    for entry in catalog["sources"]:
        info = availability.get(entry["id"], {
            "access_group": "reference", "scope": None, "delivery": "reference",
            "verification_status": "reference_only", "checked_at": None, "prior_failure": False, "settings": [],
        })
        if a.access and info["access_group"] != a.access:
            continue
        if a.scope and info["scope"] != a.scope:
            continue
        if a.verified and info["verification_status"] != "verified_live":
            continue
        entries.append({**entry, "availability": info})
    return {**catalog, "verification_note":
            "Filters use saved checks, not a new request. See access_checks.json for commands, dates and limitations.",
            "sources": entries}

def feed_catalog(a):
    """List fixed public feeds and the evidence for each exact curated command."""
    document = json.loads((ROOT / "financial_feeds.json").read_text(encoding="utf-8"))
    profiles = json.loads((ROOT / "access_profiles.json").read_text(encoding="utf-8"))["profiles"]
    probes = {(profile["id"], probe["id"]): probe for profile in profiles for probe in profile["probes"]}
    path = ROOT / "access_checks.json"
    report = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    evidence = _probe_evidence(report)
    entries = []
    for feed in document["feeds"]:
        if a.category and feed["category"].casefold() != a.category.casefold():
            continue
        if a.region and feed["region"].casefold() != a.region.casefold():
            continue
        if a.kind and feed["data_kind"] != a.kind:
            continue
        provider = "rss-rates" if feed["data_kind"] == "fx_rates" else "finance-rss"
        key_ = (provider, feed["id"])
        probe, check = probes.get(key_), evidence.get(key_)
        if not probe or not check or probe["args"] != check.get("args"):
            check = {}
        status = ("reference_only" if feed["access"] == "reference" else
                  check.get("status", "not_tested"))
        if a.verified and status != "verified_live":
            continue
        entries.append({**feed, "command": provider, "verification_status": status,
                        "checked_at": check.get("checked_at"), "checked_rows": check.get("row_count"),
                        "prior_failure": any(previous.get("status") in ("failed", "empty", "no_numeric_data")
                                             for previous in check.get("previous_checks", []))})
    return {**document, "verification_note":
            "Saved checks only; numeric FX, release metadata and scheduled events have different meanings.",
            "feeds": entries}

def disclosure_rss(rows):
    """Keep date-only precision via Dublin Core. Skip empty-company status rows."""
    root = ET.Element("rss", version="2.0", **{"xmlns:dc": "http://purl.org/dc/elements/1.1/"})
    channel = ET.SubElement(root, "channel")
    ET.SubElement(channel, "title").text = "Open Data API Hub · DART 공시"
    ET.SubElement(channel, "link").text = "https://dart.fss.or.kr/"
    ET.SubElement(channel, "description").text = "DART 공시 조회 결과로 만든 구독용 사본"
    for r in rows:
        meta = r["metadata"]
        if meta.get("status") == "empty":
            continue
        item = ET.SubElement(channel, "item")
        name = meta.get("name") or meta["corp_code"]
        ET.SubElement(item, "title").text = f"[{name}] {meta['title']}"
        ET.SubElement(item, "link").text = meta["url"]
        ET.SubElement(item, "guid", isPermaLink="false").text = "dart-" + (meta.get("receipt") or meta["url"])
        ET.SubElement(item, "dc:date").text = r["period"]
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def main(argv=None, *, fetch=get_json, raw=get_bytes, out=None, err=None):
    out, err = out or sys.stdout, err or sys.stderr
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format",choices=("json","csv","rss"),default="json")
    sub = parser.add_subparsers(dest="provider",required=True)
    catalog_parser = sub.add_parser("catalog")
    catalog_parser.add_argument("--access", choices=("no-key", "personal-setup", "reference", "local"),
                                help="Separate remote keyless clients, personal setup, references and local records")
    catalog_parser.add_argument("--scope", choices=("finance", "news", "compute", "releases"),
                                help="Filter implemented clients; finance includes macroeconomic and sovereign data")
    catalog_parser.add_argument("--verified", action="store_true",
                                help="Only clients whose saved example checks all succeeded; does not call APIs")
    feed_parser = sub.add_parser("feeds", help="List official RSS/Atom feeds and saved live checks")
    feed_parser.add_argument("--category", help="Exact category from financial_feeds.json")
    feed_parser.add_argument("--region", help="Region code, such as KR, US, JP, EU or international")
    feed_parser.add_argument("--kind", choices=("fx_rates", "release_metadata", "calendar_metadata"))
    feed_parser.add_argument("--verified", action="store_true", help="Filter using saved checks without networking")
    for provider in HANDLERS:
        p = sub.add_parser(provider)
        if provider in institutions.COMMANDS:
            institutions.arguments(p, provider)
        elif provider in ("finance-rss", "rss-rates"):
            p.add_argument("feed", help="Feed ID from the feeds command")
            p.add_argument("--since", help="Inclusive YYYY-MM-DD filter on the feed's reported date")
            if provider == "finance-rss":
                p.add_argument("--limit", type=int, default=20)
                p.add_argument("--category", help="Case-insensitive filter on item categories")
        elif provider in ("worldbank","bls","imf"):
            p.add_argument("series")
            p.add_argument("start",type=int)
            p.add_argument("end",type=int)
            if provider in ("worldbank","imf"):
                p.add_argument("--country",default="KOR")
        elif provider == "hardware-ppi":
            p.add_argument("component",choices=tuple(HARDWARE_SERIES))
            p.add_argument("start",type=int)
            p.add_argument("end",type=int)
        elif provider == "azure-gpu":
            p.add_argument("sku")
            p.add_argument("region")
        elif provider == "deribit":
            p.add_argument("currency",choices=("BTC","ETH"))
            p.add_argument("kind",choices=("option","future"))
        elif provider in ("cftc-cot","eia-oil","twelve-equity"):
            if provider=="cftc-cot":
                p.add_argument("code")
                p.add_argument("--report",choices=("futures","combined"),default="combined")
            elif provider=="eia-oil":
                p.add_argument("series",choices=("wti","brent"))
            else:
                p.add_argument("symbol")
                p.add_argument("exchange")
            p.add_argument("start")
            p.add_argument("end")
        elif provider == "binance":
            p.add_argument("symbol")
        elif provider in ("waisod-security", "waisod-prices", "waisod-financials"):
            p.add_argument("ticker")
            if provider == "waisod-prices":
                p.add_argument("--field", choices=("close", "closeAdj", "closeDivAdj"), default="close")
                p.add_argument("--start", help="Local inclusive filter on returned tradeDate; requires --end")
                p.add_argument("--end", help="Local inclusive filter on returned tradeDate; requires --start")
        elif provider == "waedge-news":
            p.add_argument("--limit",type=int,default=20)
            p.add_argument("--category")
        elif provider == "sovereign":
            p.add_argument("country")
            p.add_argument("start",type=int)
            p.add_argument("end",type=int)
            p.add_argument("--metric",action="append")
        elif provider == "sovereign-events":
            p.add_argument("country",nargs="?",default="ALL")
            p.add_argument("--start")
            p.add_argument("--end")
            p.add_argument("--event-type",choices=("payment_suspension_announced",
                "staff_agreement_announced","program_approved","disbursement_available",
                "disbursement_recorded","restructuring_agreement_announced"))
        elif provider == "fdic-bankfind":
            p.add_argument("dataset", choices=("institutions", "financials"))
            p.add_argument("--cert", help="FDIC certificate number (required for financials)")
            p.add_argument("--metric", choices=("ASSET", "DEP", "NETINC", "ROA", "ROE"), default="ASSET")
            p.add_argument("--state", help="2-letter US state code filter for institutions")
            p.add_argument("--limit", type=int, default=10)
        elif provider == "bundesbank-sdmx":
            p.add_argument("flow", help="Bundesbank dataflow ID, e.g. BBSSY")
            p.add_argument("key", help="SDMX series key, e.g. D.REN.EUR.A630.000000WT1010.A")
            p.add_argument("start", help="Start date YYYY-MM-DD")
            p.add_argument("end", help="End date YYYY-MM-DD")
        elif provider == "bnm-open-api":
            p.add_argument("dataset", choices=("opr", "fx"))
            p.add_argument("--year", type=int, help="Calendar year for OPR history")
            p.add_argument("--currency", help="3-letter ISO currency code for FX, e.g. USD")
            p.add_argument("--rate-type", choices=("middle", "buying", "selling"), default="middle")
            p.add_argument("--session", choices=("0900", "1130", "1200", "1700"), help="BNM FX session")
        elif provider == "kosis":
            p.add_argument("user_stats_id")
            p.add_argument("frequency",choices=("Y","Q","M"))
            p.add_argument("count",type=int)
        else:
            if provider == "treasury":
                p.add_argument("dataset",choices=("debt","auctions"))
            elif provider in ("ecb-yield","jgb","us-yield"):
                p.add_argument("maturity")
            elif provider == "bis":
                p.add_argument("area", help="ISO2, euro area XM, or ALL")
                p.add_argument("frequency",choices=("M","D"))
            elif provider == "boj":
                p.add_argument("db")
                p.add_argument("series")
            elif provider in ("boc","bcb","bcra","fred"):
                p.add_argument("series")
                if provider == "fred": p.add_argument("--vintage")
            elif provider in ("ecb","nbp","nbu","norges"):
                p.add_argument("currency")
            elif provider in ("jquants","kr-stocks"):
                p.add_argument("symbol")
            elif provider == "ecos":
                p.add_argument("table")
                p.add_argument("cycle",choices=("D","M","Q","A"))
                p.add_argument("items")
            elif provider == "dart":
                p.add_argument("corp")
            p.add_argument("start")
            p.add_argument("end")
    a = parser.parse_args(argv)
    if a.format == "rss" and a.provider != "kr-disclosures":
        print("RSS export is available for kr-disclosures only.", file=err)
        return 1
    try:
        if a.provider == "feeds":
            document = feed_catalog(a)
            if a.format == "json":
                print(json.dumps(document, ensure_ascii=False, indent=2), file=out)
            else:
                cols = ("id", "title", "provider", "region", "category", "data_kind", "format", "access",
                        "feed_url", "discovery_url", "command", "verification_status", "checked_at", "checked_rows", "prior_failure")
                writer = csv.DictWriter(out, cols, lineterminator="\n", extrasaction="ignore")
                writer.writeheader()
                writer.writerows(document["feeds"])
            return 0
        if a.provider == "catalog":
            payload=(ROOT / "sources.json").read_text(encoding="utf-8")
            filtered = bool(a.access or a.scope or a.verified)
            if filtered:
                payload = json.dumps(filtered_catalog(a, json.loads(payload)), ensure_ascii=False, indent=2) + "\n"
            if a.format=="csv":
                items=json.loads(payload)["sources"]
                cols=("id","area","category","mode","access","auth","docs","origin","note")
                if filtered:
                    cols += ("access_group", "scope", "delivery", "verification_status", "checked_at", "prior_failure", "settings")
                    items = [{**entry, **entry["availability"],
                              "settings": ";".join(entry["availability"]["settings"])} for entry in items]
                writer=csv.DictWriter(out,cols,lineterminator="\n",extrasaction="ignore")
                writer.writeheader()
                writer.writerows(items)
            else:
                print(payload,file=out,end="")
            return 0
        fn=HANDLERS[a.provider]
        rows = sorted(fn(a,fetch,raw) if a.provider in RAW_HANDLERS else fn(a,fetch),
                      key=lambda r:(r["period"],r["series"]),reverse=(a.provider in ("waedge-news", "finance-rss", "sec-edgar-api", "kr-disclosures", "fdic-failures")))
        if a.format == "rss":
            print(disclosure_rss(rows), file=out)
        elif a.format == "json":
            print(json.dumps(rows,ensure_ascii=True,indent=2),file=out)
        else:
            writer = csv.DictWriter(out,fieldnames=FIELDS,lineterminator="\n")
            writer.writeheader()
            for r in rows:
                # Escape external text that spreadsheet software could treat as a formula.
                vals = {**r, "metadata":json.dumps(r["metadata"],ensure_ascii=True)}
                for field in ("source","series","period","unit"):
                    v = vals[field]
                    if isinstance(v,str) and (v.lstrip().startswith(("=","+","-","@")) or v.startswith(("\t","\r","\n"))):
                        vals[field] = "'" + v
                writer.writerow(vals)
        return 0
    except DataError as exc:
        print(f"{a.provider}: {exc}",file=err)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, csv.Error, zipfile.BadZipFile, InvalidOperation, IndexError, ET.ParseError):
        print(f"{a.provider}: Invalid input or unexpected provider response.",file=err)
    return 1

if __name__ == "__main__":
    # Consistent UTF-8 for redirected output on Windows.
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    raise SystemExit(main())
