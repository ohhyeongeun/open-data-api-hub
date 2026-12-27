"""Read-only data clients. No credentials are stored or logged."""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 4 * 1024 * 1024

class DataError(Exception):
    """Safe, actionable provider or input error."""

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def get_json(url, params=None):
    target = url + ("?" + urlencode(params) if params else "")
    try:
        with build_opener(NoRedirect()).open(Request(target, headers={
            "Accept": "application/json", "User-Agent": "open-data-api-hub/0.1"
        }), timeout=20) as response:
            payload = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        exc.close()
        raise DataError(f"Provider returned HTTP {exc.code}; check access or quota.") from None
    except (URLError, TimeoutError, OSError):
        raise DataError("Provider connection failed or timed out.") from None
    if len(payload) > MAX_BYTES:
        raise DataError("Response exceeds 4 MiB; shorten the date range.")
    try:
        return json.loads(payload, parse_float=Decimal)
    except (ValueError, UnicodeError):
        raise DataError("Provider did not return valid JSON.") from None

def key(name):
    value = os.environ.get(name, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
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
    if x is None or x in ("", ".", "-"):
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
    url = "/".join(("https://ecos.bok.or.kr/api/StatisticSearch", key("ECOS_API_KEY"),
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

HANDLERS = {f.__name__:f for f in (worldbank,bls,nyfed,binance,ecos,dart)}
FIELDS = ("source","series","period","value","unit","metadata")
def main(argv=None, *, fetch=get_json, out=None, err=None):
    out, err = out or sys.stdout, err or sys.stderr
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format",choices=("json","csv"),default="json")
    sub = parser.add_subparsers(dest="provider",required=True)
    sub.add_parser("catalog")
    for provider in HANDLERS:
        p = sub.add_parser(provider)
        if provider in ("worldbank","bls"):
            p.add_argument("series")
            p.add_argument("start",type=int)
            p.add_argument("end",type=int)
            if provider == "worldbank":
                p.add_argument("--country",default="KOR")
        elif provider == "binance":
            p.add_argument("symbol")
        else:
            if provider == "ecos":
                p.add_argument("table")
                p.add_argument("cycle",choices=("D","M","Q","A"))
                p.add_argument("items")
            elif provider == "dart":
                p.add_argument("corp")
            p.add_argument("start")
            p.add_argument("end")
    a = parser.parse_args(argv)
    try:
        if a.provider == "catalog":
            print((ROOT / "sources.json").read_text(encoding="utf-8"),file=out,end="")
            return 0
        rows = sorted(HANDLERS[a.provider](a,fetch),key=lambda r:r["period"])
        if a.format == "json":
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
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        print(f"{a.provider}: Invalid input or unexpected provider response.",file=err)
    return 1

if __name__ == "__main__":
    # Consistent UTF-8 for redirected output on Windows.
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    raise SystemExit(main())
