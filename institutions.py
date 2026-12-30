"""Public institution data. No account, trading or user-provided URL requests."""
import datetime as dt
import json
import html
import getpass
import os
import re
import time
import zipfile
from pathlib import Path

COMMANDS = ("financial-register", "tw-brokers", "co-supervised",
            "open-finance", "ar-deposits", "fdic-failures", "kr-fsc-sector", "institutions", "kr-disclosures", "sec-edgar-api", "au-products",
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
    elif cmd == "open-finance":
        p.add_argument("region", choices=sorted(REGISTERS))
        p.add_argument("--search")
    elif cmd == "financial-register":
        p.add_argument("region", choices=("FR", "NO"))
        p.add_argument("sector", choices=sorted(ACTIVITY))
    elif cmd == "ar-deposits":
        p.add_argument("--bank", help="BCRA institution code")
    elif cmd not in ("co-fogacoop", "fdic-failures", "tw-brokers", "co-supervised"):
        p.add_argument("company", help="Directory ID, DART corporation code or SEC CIK")
    if cmd == "kr-disclosures":
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--via", choices=("auto", "rss", "api", "public"), default="auto")
        mode.add_argument("--input", help="Local OpenDART list.json")
        p.add_argument("--days", type=int, default=90, help="Lookback for OpenDART and public search (1..365)")
        p.add_argument("--prompt-key", action="store_true", help="Read an OpenDART key privately for this request")
        p.epilog = "Use company non-rss to query all registered companies without RSS."
    elif cmd == "sec-edgar-api":
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--input", help="Local SEC submissions CIK JSON or submissions.zip")
        mode.add_argument("--prompt-contact", action="store_true",
                          help="Enter the contact email interactively for this request only")
    if cmd in ("gleif-search", "au-products", "kr-fsc-sector", "co-supervised", "financial-register"):
        p.add_argument("--page", type=int, default=1)
    p.add_argument("--limit", type=int, default=500 if cmd in ("institutions", "co-fogacoop", "open-finance", "ar-deposits", "co-supervised", "tw-brokers") else 20)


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


def saved_document(path, error, cik=None):
    limit = (16 if cik else 4) * 1024 * 1024
    if cik and Path(path).suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(path) as archive:
                entry = archive.getinfo(f"CIK{cik}.json")
                if entry.file_size > limit or entry.flag_bits & 1:
                    raise error("SEC JSON is encrypted or exceeds 16 MiB.")
                with archive.open(entry) as stream:
                    return json.loads(stream.read(limit + 1))
        except (KeyError, OSError, zipfile.BadZipFile, NotImplementedError):
            raise error("Expected submissions.zip containing the requested CIK JSON.") from None
    try:
        with Path(path).open("rb") as stream:
            payload = stream.read(limit + 1)
    except OSError:
        raise error("Cannot read the local filing file.") from None
    if len(payload) > limit:
        raise error(f"Filing file exceeds {limit // 1048576} MiB.")
    return json.loads(payload)


def public_disclosures(a, item, raw, row, error):
    """First page of DART's official public search. Never fetch linked files."""
    if not item:
        raise error("Public DART search requires a registered corporation. Use --via api for another code.")
    end = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    start = end - dt.timedelta(days=a.days-1)
    code = item["code"]
    params = dict(textCrpNm=item["name"], textCrpCik=code, currentPage=1,
                  startDate=start.strftime("%Y%m%d"), endDate=end.strftime("%Y%m%d"),
                  maxResults=next(n for n in (15, 30, 50, 100) if n >= a.limit))
    body = raw("https://dart.fss.or.kr/dsab007/detailSearch.ax", params).decode("utf-8")
    table = re.search(r'<tbody\s+id="tbody"[^>]*>(.*?)</tbody>', body, re.S)
    if not table:
        raise error("DART search did not return the disclosure table.")
    items = re.findall(r"<tr\b[^>]*>(.*?)</tr>", table[1], re.S)
    if "조회 결과가 없습니다." in table[1] and "openCorpInfoNew" not in table[1]:
        return []
    out = []
    for tr in items:
        company = re.search(r"openCorpInfoNew\('([0-9]{8})'", tr)
        link = re.search(r'<a\b[^>]*href="/dsaf001/main\.do\?rcpNo=([0-9]{14})"[^>]*>(.*?)</a>', tr, re.S)
        date = re.search(r"<td\b[^>]*>\s*([0-9]{4}\.[0-9]{2}\.[0-9]{2})\s*</td>", tr)
        if not company or not link or not date or company[1] != code:
            raise error("DART search row is incomplete or belongs to another company.")
        when = dt.datetime.strptime(date[1], "%Y.%m.%d").date()
        if not start <= when <= end:
            raise error("Unexpected DART receipt date.")
        title = " ".join(html.unescape(re.sub("<[^>]+>", " ", link[2])).split())
        out.append(row(a.provider, "dart-"+code, when, via="dart-public", title=required(title),
                       corp_code=code, name=item["name"], receipt=link[1],
                       url="https://dart.fss.or.kr/dsaf001/main.do?rcpNo="+link[1]))
    if not out:
        raise error("DART search structure changed.")
    return out[:a.limit]


def non_rss(a, raw, fetch, row, error):
    if a.input or a.via == "rss":
        raise error("Choose auto, api or public for non-rss.")
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    via = "api" if a.via == "api" or (a.via == "auto" and dart_token(a)) else "public"
    out = []
    for item in directory()["companies"]:
        if item.get("rss_status") != "unsupported":
            continue
        if out:
            time.sleep(1.2)
        code = item["code"]
        records = (dart_api(a, code, fetch, row, error) if via == "api" else
                   public_disclosures(a, item, raw, row, error))
        for record in records:
            record["metadata"].update(name=item["name"], status="found")
        out.extend(records or [row(a.provider, "dart-"+code, now, corp_code=code,
                                   name=item["name"], status="empty", date_basis="checked_on",
                                   via="opendart" if via == "api" else "dart-public")])
    return out


def dart_token(a):
    return getattr(a, "_token", "") or os.environ.get("DART_API_KEY", "")


def dart_api(a, code, fetch, row, error):
    if a.input:
        data = saved_document(a.input, error)
    else:
        token = dart_token(a)
        if not re.fullmatch(r"[A-Za-z0-9]{40}", token):
            raise error("OpenDART requires a 40-character DART_API_KEY.")
        end = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
        params = dict(crtfc_key=token, corp_code=code, page_no=1, page_count=a.limit,
                      bgn_de=(end-dt.timedelta(days=a.days-1)).strftime("%Y%m%d"),
                      end_de=end.strftime("%Y%m%d"), sort="date", sort_mth="desc")
        try:
            data = fetch("https://opendart.fss.or.kr/api/list.json", params)
        except error as exc:
            raise error(f"OpenDART list request failed. {exc}") from None
    status = data["status"]
    if status == "013":
        return []
    if status != "000":
        reason = {"010": "unregistered key", "011": "disabled key", "012": "IP not allowed",
                  "020": "quota exceeded", "800": "maintenance"}.get(status, "request rejected")
        raise error(f"OpenDART: {reason}.")
    out = []
    for i in data["list"][:a.limit]:
        receipt = required(i["rcept_no"])
        if i["corp_code"] != code or not re.fullmatch("[0-9]{14}", receipt):
            raise error("Unexpected OpenDART corporation or receipt.")
        out.append(row(a.provider, "dart-"+code, dt.datetime.strptime(i["rcept_dt"], "%Y%m%d").date(),
                       title=required(i["report_nm"]), corp_code=code, receipt=receipt,
                       via="file" if a.input else "opendart",
                       url="https://dart.fss.or.kr/dsaf001/main.do?rcpNo="+receipt))
    return out


class CorporationMismatch(ValueError):
    pass


def korean_filings(a, code, item, raw, fetch, row, error):
    import financial_feeds as feeds
    if not re.fullmatch("[0-9]{8}", code):
        raise error("Use an eight-digit DART corporation code.")
    if a.via == "public":
        return public_disclosures(a, item, raw, row, error)
    if item and item.get("rss_status") == "unsupported" and not a.input and a.via == "auto":
        if not dart_token(a):
            return public_disclosures(a, item, raw, row, error)
        return dart_api(a, code, fetch, row, error)
    if a.input or a.via == "api":
        return dart_api(a, code, fetch, row, error)
    url = DART + "?crpCd=" + code
    spec = dict(id="dart-"+code, feed_url=url, provider="DART", data_kind="release_metadata")
    try:
        try:
            payload = raw(url)
        except error as exc:
            # Never retry HTTP denials or quota responses.
            if not isinstance(exc, ConnectionError):
                raise
            if a.via == "auto" and dart_token(a):
                raise
            time.sleep(3)
            payload = raw(url)
        title = feeds._xml_root(payload).findtext("channel/title") or ""
        if "RSS 알람이 제공되지" in title:
            raise error("Company RSS is not provided.")
        if "의 공시" not in title or (item and item["name"] not in title):
            raise CorporationMismatch
        rows = feeds.parse_feed(payload, feed=spec, limit=a.limit)
    except CorporationMismatch:
        raise error("Unknown or mismatched DART corporation.") from None
    except (feeds.FeedError, error) as exc:
        if a.via == "auto" and dart_token(a):
            return dart_api(a, code, fetch, row, error)
        raise error(f"DART RSS: {exc} Set DART_API_KEY for OpenDART fallback or use --input JSON.") from None
    for r in rows:
        r["source"] = a.provider
        r["metadata"].update(corp_code=code, via="rss")
    return rows


def sec_data(a, cik, fetch, error):
    if a.input:
        return saved_document(a.input, error, cik)
    agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if a.prompt_contact:
        try:
            agent = "Open Data API Hub " + getpass.getpass("SEC contact email: ").strip()
        except (EOFError, OSError):
            raise error("Set SEC_USER_AGENT or use an interactive terminal.") from None
    if not (agent.isascii() and agent.isprintable() and len(agent) <= 200
            and re.fullmatch(r".+ [^ @]+@[^ @]+\.[^ @]+", agent)):
        raise error("Set SEC_USER_AGENT, use --prompt-contact, or supply --input JSON.")
    try:
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        try:
            return fetch(url, headers={"User-Agent": agent})
        except ConnectionError:
            time.sleep(3)
            return fetch(url, headers={"User-Agent": agent})
    except error as exc:
        if "HTTP 403" in str(exc) or "HTTP 429" in str(exc):
            raise error(f"SEC: {exc} Stop requests and check fair access and SEC_USER_AGENT. "
                        "Use --input with an existing submissions JSON.") from None
        raise


REGISTERS = {"GB": "https://data.directory.openbanking.org.uk/participants",
             "AE": "https://data.directory.openfinance.ae/participants",
             "BR": "https://data.directory.openbankingbrasil.org.br/participants"}


ACTIVITY = {"broker": "66.12", "insurance-broker": "66.22", "asset": "66.30",
            "life": "65.11", "nonlife": "65.12", "reinsurance": "65.20"}


def registers(a, fetch, row, error):
    cmd = a.provider
    if cmd == "tw-brokers":
        data = fetch("https://openapi.twse.com.tw/v1/opendata/t187ap18")
        out = []
        for i in data:
            stamp = required(i["出表日期"])
            if not re.fullmatch("[0-9]{7}", stamp):
                raise error("Unexpected TWSE ROC date.")
            when = dt.date(1911+int(stamp[:3]), int(stamp[3:5]), int(stamp[5:]))
            out.append(row(cmd, required(i["證券代號"]), when, i["實收資本額（仟元）"], "TWD_thousands",
                           name=required(i["券商(證券IB)簡稱"]), date_basis="published"))
        return out[:a.limit]
    if cmd == "co-supervised":
        data = fetch("https://www.datos.gov.co/resource/sr9n-792w.json",
                     {"$select": "tipo_entidad,cod_entidad,razon_social,ciudad",
                      "$order": "tipo_entidad,cod_entidad", "$limit": a.limit,
                      "$offset": (a.page-1)*a.limit})
        now = dt.datetime.now(dt.timezone.utc).date()
        return [row(cmd, required(x["tipo_entidad"])+"-"+required(x["cod_entidad"]), now,
                    name=required(x["razon_social"]), city=x.get("ciudad"),
                    institution_type=x["tipo_entidad"], date_basis="retrieved_utc") for x in data]
    if a.limit > 25:
        raise error("Use --limit 1..25 for financial-register.")
    code = ACTIVITY[a.sector]
    if a.region == "FR":
        data = fetch("https://recherche-entreprises.api.gouv.fr/search",
                     dict(activite_principale=code+"Z", per_page=a.limit, page=a.page, etat_administratif="A"))
        return [row(cmd, "FR-"+required(i["siren"]), day(i["date_creation"]),
                    name=required(i["nom_complet"]), activity=i["activite_principale"],
                    region="FR", date_basis="created", total=data["total_results"], page=a.page)
                for i in data["results"] if i.get("date_creation")]
    data = fetch("https://data.brreg.no/enhetsregisteret/api/enheter",
                 dict(naeringskode=code+"0", size=a.limit, page=a.page-1))
    if data["page"]["totalElements"] == 0:
        return []
    return [row(cmd, "NO-"+required(i["organisasjonsnummer"]), day(i["registreringsdatoEnhetsregisteret"]),
                name=required(i["navn"]), activity=code+"0", region="NO", date_basis="registered",
                total=data["page"]["totalElements"], page=a.page)
            for i in data["_embedded"]["enheter"]]


def worldwide(a, fetch, row, error):
    cmd = a.provider
    if cmd == "open-finance":
        records = fetch(REGISTERS[a.region])
        return [row(cmd, required(i["OrganisationId"]), day(i["CreatedOn"]),
                    name=required(i["OrganisationName"]), region=a.region, status=required(i["Status"]),
                    legal_name=i.get("LegalEntityName"), country=i.get("CountryOfRegistration"))
                for i in records if not a.search or a.search.casefold() in
                (i["OrganisationName"]+" "+(i.get("LegalEntityName") or "")).casefold()][:a.limit]
    if cmd == "ar-deposits":
        data = fetch("https://api.bcra.gob.ar/transparencia/v1.0/PlazosFijos")
        if data["status"] != 200:
            raise error("BCRA did not return deposit records.")
        return [row(cmd, str(i["codigoEntidad"]), day(i["fechaInformacion"]),
                    i["tasaEfectivaAnualMinima"], "%", name=required(i["descripcionEntidad"]),
                    product=i["nombreCompleto"], channel=i.get("canalConstitucion"),
                    territory=i.get("territorioValidez"), minimum_days=i.get("plazoMinimoInvertirDias"),
                    minimum_amount=str(i["montoMinimoInvertir"]) if i.get("montoMinimoInvertir") is not None else None)
                for i in data["results"] if i.get("tasaEfectivaAnualMinima") is not None
                and (not a.bank or str(i["codigoEntidad"]) == a.bank)][:a.limit]
    data = fetch("https://api.fdic.gov/banks/failures",
                 dict(limit=a.limit, sort_by="FAILDATE", sort_order="DESC", filters="RESTYPE:FAILURE",
                      fields="CERT,NAME,FAILDATE,BIDNAME,RESTYPE"))
    out = []
    for record in data["data"]:
        i = record["data"]
        if i["RESTYPE"] != "FAILURE":
            raise error("Unexpected FDIC resolution type.")
        out.append(row(cmd, str(i["CERT"]), dt.datetime.strptime(i["FAILDATE"], "%m/%d/%Y").date(),
                       name=required(i["NAME"]), acquirer=i.get("BIDNAME")))
    return out


def query(a, fetch, raw, *, row, error):
    cmd = a.provider
    maximum = 500 if cmd in ("institutions", "co-fogacoop", "open-finance", "ar-deposits", "co-supervised", "tw-brokers") else 100
    if not 1 <= a.limit <= maximum or not 1 <= getattr(a, "page", 1) <= 1000:
        raise error(f"Use --limit 1..{maximum} and --page 1..1000 where supported.")
    if cmd in ("financial-register", "tw-brokers", "co-supervised"):
        return registers(a, fetch, row, error)
    if cmd in ("open-finance", "ar-deposits", "fdic-failures"):
        return worldwide(a, fetch, row, error)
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
        if not 1 <= a.days <= 365:
            raise error("Use --days 1..365.")
        if a.prompt_key:
            if a.input or a.via in ("public", "rss"):
                raise error("Use --prompt-key with auto or api.")
            try:
                a._token = getpass.getpass("OpenDART key: ").strip()
            except (OSError, EOFError):
                raise error("Use an interactive terminal or set DART_API_KEY.") from None
            if not re.fullmatch("[A-Za-z0-9]{40}", a._token):
                raise error("Expected a 40-character OpenDART key.")
            a.via = "api"
        if company == "non-rss":
            return non_rss(a, raw, fetch, row, error)
        return korean_filings(a, code, item, raw, fetch, row, error)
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
    data = sec_data(a, cik, fetch, error)
    if str(data["cik"]).zfill(10) != cik:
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
                       form=required(form), via="file" if a.input else "sec", url=url))
        if len(out) == a.limit:
            break
    return out
