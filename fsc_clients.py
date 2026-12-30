"""Executable keyless clients for FSC-cataloged financial authorities.

Covers:
- fdic-bankfind: US FDIC BankFind Suite REST API (institutions & financials)
- bundesbank-sdmx: Deutsche Bundesbank SDMX REST API (SDMX-CSV)
- bnm-open-api: Bank Negara Malaysia Open API (OPR & MYR exchange rates)
"""
import csv
import datetime as dt
import io
import re
from urllib.parse import quote

FDIC_BASE = "https://api.fdic.gov/banks"
BUNDESBANK_BASE = "https://api.statistiken.bundesbank.de/rest/data"
BNM_BASE = "https://api.bnm.gov.my/public"
BNM_HEADERS = {"Accept": "application/vnd.BNM.API.v1+json"}

FDIC_METRICS = {
    "ASSET": "USD_thousands",
    "DEP": "USD_thousands",
    "NETINC": "USD_thousands",
    "ROA": "%",
    "ROE": "%",
}

BUNDESBANK_UNIT_MAP = {
    "PROZENT": "%",
    "PERCENT": "%",
    "EUR": "EUR",
    "USD": "USD",
}


def _normalize_fdic_date(raw_date, DataError):
    if not isinstance(raw_date, str):
        raise DataError("FDIC returned a missing or invalid report date.")
    text = raw_date.strip()
    if re.fullmatch(r"\d{8}", text):
        return f"{text[0:4]}-{text[4:6]}-{text[6:8]}"
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", text)
    if m:
        return f"{m.group(3)}-{m.group(1)}-{m.group(2)}"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    raise DataError("FDIC returned an unrecognized report date format.")


def fdic_bankfind(a, fetch, *, DataError, period, row):
    dataset = a.dataset
    limit = a.limit
    if not 1 <= limit <= 100:
        raise DataError("Limit must be between 1 and 100.")

    if dataset == "institutions":
        filters = ["ACTIVE:1"]
        if a.state:
            st = period(a.state.upper(), r"[A-Z]{2}", "US state code")
            filters.append(f"STALP:{st}")
        params = {
            "filters": " AND ".join(filters),
            "fields": "CERT,NAME,CITY,STALP,ASSET,DEP,REPDTE,ACTIVE",
            "sort_by": "ASSET",
            "sort_order": "DESC",
            "limit": str(limit),
        }
        payload = fetch(f"{FDIC_BASE}/institutions", params)
        items = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            raise DataError("FDIC returned an unexpected institutions payload.")
        rows = []
        for entry in items:
            rec = entry.get("data") if isinstance(entry, dict) else None
            if not isinstance(rec, dict) or rec.get("CERT") is None:
                raise DataError("FDIC returned an invalid institution record.")
            cert = str(rec["CERT"])
            repdte = _normalize_fdic_date(rec.get("REPDTE"), DataError)
            rows.append(row(
                "fdic-bankfind",
                f"CERT:{cert}:ASSET",
                repdte,
                rec.get("ASSET"),
                "USD_thousands",
                cert=cert,
                name=rec.get("NAME"),
                city=rec.get("CITY"),
                state=rec.get("STALP"),
                deposits_usd_thousands=str(rec["DEP"]) if rec.get("DEP") is not None else None,
            ))
        return rows

    if dataset == "financials":
        if not a.cert:
            raise DataError("Specify --cert (FDIC certificate number) for financials.")
        cert = period(str(a.cert), r"[0-9]{1,8}", "FDIC CERT number")
        metric = a.metric.upper()
        if metric not in FDIC_METRICS:
            raise DataError("Unsupported FDIC metric.")
        params = {
            "filters": f"CERT:{cert}",
            "fields": "CERT,REPDTE,ASSET,DEP,NETINC,ROA,ROE",
            "sort_by": "REPDTE",
            "sort_order": "DESC",
            "limit": str(limit),
        }
        payload = fetch(f"{FDIC_BASE}/financials", params)
        items = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            raise DataError("FDIC returned an unexpected financials payload.")
        rows = []
        for entry in items:
            rec = entry.get("data") if isinstance(entry, dict) else None
            if not isinstance(rec, dict) or rec.get("REPDTE") is None:
                raise DataError("FDIC returned an invalid financial record.")
            repdte = _normalize_fdic_date(rec.get("REPDTE"), DataError)
            rows.append(row(
                "fdic-bankfind",
                f"CERT:{cert}:{metric}",
                repdte,
                rec.get(metric),
                FDIC_METRICS[metric],
                cert=cert,
                metric=metric,
                asset=str(rec["ASSET"]) if rec.get("ASSET") is not None else None,
                dep=str(rec["DEP"]) if rec.get("DEP") is not None else None,
                netinc=str(rec["NETINC"]) if rec.get("NETINC") is not None else None,
                roa=str(rec["ROA"]) if rec.get("ROA") is not None else None,
                roe=str(rec["ROE"]) if rec.get("ROE") is not None else None,
            ))
        return rows

    raise DataError("Unsupported FDIC dataset.")


def bundesbank_sdmx(a, fetch, raw, *, DataError, period, days, row):
    flow = period(a.flow.upper(), r"[A-Z0-9_]{2,32}", "Bundesbank dataflow")
    key_str = period(a.key, r"[A-Za-z0-9._-]{3,120}", "Bundesbank series key")
    days(a.start, a.end, 3660)
    url = f"{BUNDESBANK_BASE}/{quote(flow, safe='')}/{quote(key_str, safe='.')}"
    payload = raw(
        url,
        {"startPeriod": a.start, "endPeriod": a.end, "format": "sdmx_csv"},
        headers={"Accept": "text/csv"},
    )
    text = payload.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    if not reader.fieldnames or "TIME_PERIOD" not in reader.fieldnames or "OBS_VALUE" not in reader.fieldnames:
        raise DataError("Bundesbank did not return an SDMX-CSV table.")
    rows = []
    for item in reader:
        tp = (item.get("TIME_PERIOD") or "").strip()
        if not tp:
            continue
        raw_val = (item.get("OBS_VALUE") or "").strip()
        raw_unit = (item.get("BBK_UNIT") or "").strip()
        unit = BUNDESBANK_UNIT_MAP.get(raw_unit.upper(), raw_unit or None)
        series_id = (item.get("BBK_ID") or f"{flow}.{key_str}").strip()
        rows.append(row(
            "bundesbank-sdmx",
            series_id,
            tp,
            raw_val,
            unit,
            flow=flow,
            key=key_str,
            title=(item.get("BBK_TITLE") or "").strip() or None,
            obs_status=(item.get("OBS_STATUS") or "").strip() or None,
        ))
    return rows


def bnm_open_api(a, fetch, *, DataError, period, row):
    dataset = a.dataset
    if dataset == "opr":
        if a.year is not None:
            if not 2004 <= a.year <= 2100:
                raise DataError("Use a valid OPR year between 2004 and 2100.")
            url = f"{BNM_BASE}/opr/year/{a.year}"
        else:
            url = f"{BNM_BASE}/opr"
        payload = fetch(url, headers=BNM_HEADERS)
        data = payload.get("data") if isinstance(payload, dict) else None
        if isinstance(data, dict):
            records = [data]
        elif isinstance(data, list):
            records = data
        else:
            raise DataError("BNM returned an unexpected OPR payload.")
        rows = []
        for rec in records:
            if not isinstance(rec, dict) or not rec.get("date"):
                raise DataError("BNM returned an invalid OPR record.")
            date_str = period(str(rec["date"]), r"\d{4}-\d{2}-\d{2}", "BNM OPR date")
            rows.append(row(
                "bnm-open-api",
                "OPR",
                date_str,
                rec.get("new_opr_level"),
                "%",
                year=rec.get("year"),
                change_in_opr=str(rec["change_in_opr"]) if rec.get("change_in_opr") is not None else None,
            ))
        return rows

    if dataset == "fx":
        rate_field = {
            "middle": "middle_rate",
            "buying": "buying_rate",
            "selling": "selling_rate",
        }[a.rate_type]
        params = {}
        if a.session:
            params["session"] = a.session
        if a.currency:
            ccy = period(a.currency.upper(), r"[A-Z]{3}", "currency code")
            url = f"{BNM_BASE}/exchange-rate/{ccy}"
            if not params and a.rate_type == "middle":
                params["session"] = "1200"
        else:
            url = f"{BNM_BASE}/exchange-rate"
        payload = fetch(url, params or None, headers=BNM_HEADERS)
        data = payload.get("data") if isinstance(payload, dict) else None
        if isinstance(data, dict):
            records = [data]
        elif isinstance(data, list):
            records = data
        else:
            raise DataError("BNM returned an unexpected exchange-rate payload.")
        meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
        rows = []
        for rec in records:
            if not isinstance(rec, dict) or not rec.get("currency_code"):
                raise DataError("BNM returned an invalid exchange-rate record.")
            rate = rec.get("rate")
            if not isinstance(rate, dict) or not rate.get("date"):
                raise DataError("BNM returned an invalid rate object.")
            code = str(rec["currency_code"]).upper()
            unit_mult = rec.get("unit", 1)
            date_str = period(str(rate["date"]), r"\d{4}-\d{2}-\d{2}", "BNM FX date")
            rows.append(row(
                "bnm-open-api",
                f"MYR/{code}",
                date_str,
                rate.get(rate_field),
                f"MYR per {unit_mult} {code}",
                currency=code,
                unit_multiplier=unit_mult,
                rate_type=a.rate_type,
                session=meta.get("session"),
                buying_rate=str(rate["buying_rate"]) if rate.get("buying_rate") is not None else None,
                selling_rate=str(rate["selling_rate"]) if rate.get("selling_rate") is not None else None,
                middle_rate=str(rate["middle_rate"]) if rate.get("middle_rate") is not None else None,
            ))
        return rows

    raise DataError("Unsupported BNM dataset.")
