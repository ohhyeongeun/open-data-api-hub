"""Public institution data. No account, trading or user-provided URL requests."""
import datetime as dt
import json
import os
import re
from pathlib import Path

COMMANDS = ("kr-fsc-sector", "institutions", "kr-disclosures", "sec-edgar-api", "au-products",
            "gleif-search", "co-fogacoop", "tw-financials")
TW = {"broker": "bd", "insurance": "ins", "bank": "basi"}
DART = "https://dart.fss.or.kr/api/companyRSS.xml"


def arguments(p, cmd):
    if cmd == "institutions":
        p.add_argument("--sector")
        p.add_argument("--market", choices=["KR", "AU", "SEC"])
        p.add_argument("--search")
    elif cmd == "kr-fsc-sector":
        p.add_argument("sector", choices=sorted(fsc_catalog()))
        p.add_argument("month", help="YYYYMM")
    elif cmd == "tw-financials":
        p.add_argument("sector", choices=TW)
    elif cmd == "gleif-search":
        p.add_argument("query")
        p.add_argument("--country", help="Legal address country, e.g. KR")
    elif cmd != "co-fogacoop":
        p.add_argument("company", help="Directory ID, DART corporation code or SEC CIK")
    if cmd in ("gleif-search", "au-products", "kr-fsc-sector"):
        p.add_argument("--page", type=int, default=1)
    p.add_argument("--limit", type=int, default=500 if cmd in ("institutions", "co-fogacoop") else 20)


def directory():
    return json.loads(Path(__file__).with_name("institutions.json").read_text(encoding="utf-8"))


def required(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing field")
    return value.strip()


def day(value):
    return dt.date.fromisoformat(required(value)[:10]).isoformat()


def fsc(a, fetch, row, error):
    if not re.fullmatch(r"[0-9]{4}(?:0[1-9]|1[0-2])", a.month):
        raise error("Use YYYYMM.")
    token = os.environ.get("DATA_GO_KR_KEY", "")
    if not re.fullmatch(r"[a-zA-Z0-9+/=._-]{1,400}", token):
        raise error("Set DATA_GO_KR_KEY to the decoded public data portal key.")
    endpoint = fsc_catalog()[a.sector]["endpoint"]
    response = fetch(endpoint, {"serviceKey": token, "resultType": "json", "basYm": a.month,
                                "pageNo": a.page, "numOfRows": a.limit})["response"]
    if str(response["header"]["resultCode"]) not in ("00", "0"):
        raise error("FSC rejected the request. Check dataset approval, service key and quota.")
    body = response["body"]
    if int(body["totalCount"]) == 0:
        return []
    items = body["items"]
    if isinstance(items, dict):
        items = items["item"]
    if isinstance(items, dict):
        items = [items]
    out = []
    for i in items[:a.limit]:
        if str(i["basYm"]) != a.month:
            raise error("FSC returned a different month.")
        # Rows can represent staff groups or subsidiaries. Preserve provider-specific fields.
        fields = {k: str(v) for k, v in i.items() if v is not None and k not in
                  ("basYm", "fncoCd", "fncoNm", "serviceKey", "crno") and token not in str(v)}
        out.append(row(a.provider, required(str(i["fncoCd"] or "")), a.month[:4]+"-"+a.month[4:],
                       name=required(i["fncoNm"]), sector=a.sector, page=a.page,
                       total=int(body["totalCount"]), fields=fields))
    return out


def fsc_catalog():
    return json.loads(Path(__file__).with_name("fsc_sectors.json").read_text(encoding="utf-8"))


def query(a, fetch, raw, *, row, error):
    cmd = a.provider
    maximum = 500 if cmd in ("institutions", "co-fogacoop") else 100
    if not 1 <= a.limit <= maximum or not 1 <= getattr(a, "page", 1) <= 1000:
        raise error(f"Use --limit 1..{maximum} and --page 1..1000 where supported.")
    if cmd == "kr-fsc-sector":
        return fsc(a, fetch, row, error)
    if cmd == "institutions":
        index = directory()
        return [row(cmd, x["id"], index["as_of"], **x) for x in index["companies"]
                if (not a.market or x["market"] == a.market)
                and (not a.sector or x["sector"] == a.sector)
                and (not a.search or a.search.casefold() in (x["name"]+" "+x["id"]).casefold())][:a.limit]
    if cmd == "gleif-search":
        term = a.query.strip()
        if not 2 <= len(term) <= 120 or not term.isprintable():
            raise error("Use a company name of 2..120 characters.")
        params = {"filter[fulltext]": term, "page[size]": a.limit, "page[number]": a.page}
        if a.country:
            if not re.fullmatch("[A-Za-z]{2}", a.country):
                raise error("Use a two-letter country.")
            params["filter[entity.legalAddress.country]"] = a.country.upper()
        result = fetch("https://api.gleif.org/api/v1/lei-records", params)
        published = day(result["meta"]["goldenCopy"]["publishDate"])
        out = []
        for record in result["data"][:a.limit]:
            attr = record["attributes"]
            entity = attr["entity"]
            out.append(row(cmd, required(record["id"]), published,
                           name=required(entity["legalName"]["name"]), country=entity["legalAddress"]["country"],
                           entity_status=entity["status"], registration=attr["registration"]["status"]))
        return out
    if cmd == "co-fogacoop":
        records = fetch("https://www.datos.gov.co/resource/atd2-5jyz.json",
                        {"$select": "nit,razonsocial,fechainscripcion,nombredpto,inscrita",
                         "$order": "nit", "$limit": a.limit})
        return [row(cmd, required(i["nit"]), day(i["fechainscripcion"]),
                    name=required(i["razonsocial"]), department=i.get("nombredpto"),
                    registered=i.get("inscrita")) for i in records[:a.limit]]
    if cmd == "tw-financials":
        records = fetch("https://openapi.twse.com.tw/v1/opendata/t187ap06_X_" + TW[a.sector])
        out = []
        for i in records:
            if not i["公司代號"] or not i["基本每股盈餘（元）"]:
                continue
            year, quarter = int(i["年度"]) + 1911, int(i["季別"])
            if not 1 <= quarter <= 4 or year < 1912:
                raise ValueError("invalid reporting quarter")
            out.append(row(cmd, i["公司代號"], f"{year}-Q{quarter}", i["基本每股盈餘（元）"],
                           "TWD/share", name=required(i["公司名稱"]), sector=a.sector,
                           field="基本每股盈餘（元）", published_roc=i["出表日期"]))
        return out[:a.limit]

    company = a.company.strip()
    item = next((x for x in directory()["companies"] if x["command"] == cmd
                 and (x["id"].casefold() == company.casefold()
                      or (cmd == "kr-disclosures" and company == x["code"]))), None)
    code = item["code"] if item else company
    if cmd == "kr-disclosures":
        import financial_feeds as feeds
        if not re.fullmatch("[0-9]{8}", code):
            raise error("Use an eight-digit DART corporation code.")
        url = DART + "?crpCd=" + code
        spec = dict(id="dart-"+code, feed_url=url, provider="DART", data_kind="release_metadata")
        try:
            payload = raw(url)
            title = feeds._xml_root(payload).findtext("channel/title") or ""
            if "의 공시" not in title or (item and item["name"] not in title):
                raise error("Unknown or mismatched DART corporation.")
            rows = feeds.parse_feed(payload, feed=spec, limit=a.limit)
        except feeds.FeedError as exc:
            raise error(str(exc)) from None
        for r in rows:
            r["source"] = cmd
            r["metadata"]["corp_code"] = code
        return rows
    if cmd == "au-products":
        if item is None:
            raise error("Choose an AU brand ID from institutions --market AU.")
        result = fetch(item["url"], {"page": a.page, "page-size": a.limit}, headers={"x-v": "5"})
        return [row(cmd, required(i["productId"]), required(i["lastUpdated"]),
                    name=required(i["name"]), category=required(i["productCategory"]),
                    brand=item["name"], brand_id=item["code"], page=a.page,
                    pages=result["meta"]["totalPages"]) for i in result["data"]["products"][:a.limit]]
    if cmd != "sec-edgar-api" or not re.fullmatch("[0-9]{1,10}", code) or int(code) == 0:
        raise error("Choose a listed ticker or a numeric SEC CIK.")
    cik = code.zfill(10)
    agent = os.environ.get("SEC_USER_AGENT", "")
    if not agent.isascii() or not agent.isprintable() or "@" not in agent or len(agent) > 200:
        raise error("Set SEC_USER_AGENT to your organization and contact email.")
    data = fetch(f"https://data.sec.gov/submissions/CIK{cik}.json", headers={"User-Agent": agent})
    if int(data["cik"]) != int(cik):
        raise error("SEC returned a different CIK.")
    recent = data["filings"]["recent"]
    cols = [recent[k] for k in ("accessionNumber", "filingDate", "form")]
    if not all(isinstance(col, list) and len(col) == len(cols[0]) for col in cols):
        raise error("Inconsistent SEC filing records.")
    out = []
    for accession, filed, form in zip(*cols):
        if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
            raise error("Invalid accession number.")
        url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{accession}-index.htm"
        out.append(row(cmd, accession, day(filed), name=required(data["name"]), cik=cik,
                       form=required(form), url=url))
        if len(out) == a.limit:
            break
    return out
