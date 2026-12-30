"""Read-only financial RSS/Atom metadata from the fixed local feed catalog.

This module never follows item links, reads article bodies, or derives market
numbers from prose. The caller supplies the hub's bounded HTTP transport.
"""

import datetime as dt
import ipaddress
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET
from xml.parsers import expat


REGISTRY_PATH = Path(__file__).with_name("financial_feeds.json")
MAX_BYTES = 4 * 1024 * 1024
ATOM = "{http://www.w3.org/2005/Atom}"
RSS1 = "{http://purl.org/rss/1.0/}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
DC = "{http://purl.org/dc/elements/1.1/}"
UTC = dt.timezone.utc
_MONTHS = {label: number for number, month in enumerate(
    "January February March April May June July August September October November December".split(), 1)
    for label in (month, month[:3])}


class FeedError(ValueError):
    """An input, catalog or feed error safe to show without response bodies."""


class _Stamp(NamedTuple):
    text: str
    day: dt.date
    order: dt.datetime
    precision: str


def _public_url(value, *, base=None, require_https=False):
    """Validate link syntax without resolving DNS or following the link."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > 8192 or any(ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value:
        return None
    if base and re.match(r"^(?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+/", value):
        # A bare hostname is not an unambiguous path relative to the feed.
        return None
    try:
        parts = urlsplit(urljoin(base, value) if base else value)
        if parts.scheme not in (("https",) if require_https else ("https", "http")):
            return None
        if parts.username is not None or parts.password is not None or not parts.hostname:
            return None
        host = parts.hostname.rstrip(".").encode("idna").decode("ascii").lower()
        if not host or "%" in host or host == "localhost" or host.endswith(
                (".localhost", ".local", ".localdomain", ".internal", ".lan", ".home", ".intranet")):
            return None
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if ("." not in host or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
                    or any(label.startswith("-") or label.endswith("-") for label in host.split("."))
                    or re.fullmatch(r"(?:0x[0-9a-f]+|[0-9]+)(?:\.(?:0x[0-9a-f]+|[0-9]+))*", host)):
                return None
        else:
            if not address.is_global or address.is_multicast:
                return None
            if address.version == 6:
                host = "[" + address.compressed + "]"
            else:
                host = str(address)
        port = parts.port
        if port is not None and not 1 <= port <= 65535:
            return None
        if port is not None and port != (443 if parts.scheme == "https" else 80):
            host += ":" + str(port)
        # Query strings and fragments may identify different releases.
        return urlunsplit((parts.scheme, host, parts.path or "/", parts.query, parts.fragment))
    except (ValueError, UnicodeError):
        return None


def load_catalog():
    """Load the local registry; this function performs no HTTP requests."""
    try:
        catalog = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        raise FeedError("The financial feed catalog could not be read.") from None
    if (not isinstance(catalog, dict) or type(catalog.get("schema_version")) is not int
            or catalog["schema_version"] != 1 or not isinstance(catalog.get("feeds"), list)):
        raise FeedError("Unsupported financial feed catalog format.")
    seen = set()
    for feed in catalog["feeds"]:
        if not isinstance(feed, dict) or not isinstance(feed.get("id"), str):
            raise FeedError("Invalid financial feed catalog entry.")
        feed_id = feed["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", feed_id) or feed_id in seen:
            raise FeedError("Invalid or duplicate financial feed identifier.")
        seen.add(feed_id)
    return catalog


def _catalog_feed(feed_id):
    if not isinstance(feed_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", feed_id):
        raise FeedError("Choose a feed ID from the financial feed catalog.")
    feed = next((entry for entry in load_catalog()["feeds"] if entry["id"] == feed_id), None)
    if feed is None:
        raise FeedError("Unknown financial feed ID; use the feed catalog.")
    if feed.get("access") != "no_key":
        raise FeedError("This catalog entry requires personal setup or is reference-only; no request was made.")
    return feed


def _feed_info(feed):
    if (not isinstance(feed, dict) or not isinstance(feed.get("id"), str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", feed["id"])
            or not isinstance(feed.get("provider"), str) or not feed["provider"].strip()):
        raise FeedError("Invalid financial feed metadata.")
    url = _public_url(feed.get("feed_url"), require_https=True)
    if url is None:
        raise FeedError("The registered feed must use a public HTTPS URL without credentials.")
    kind = feed.get("data_kind", "release_metadata")
    if kind not in ("release_metadata", "calendar_metadata", "fx_rates"):
        raise FeedError("Unsupported feed data kind.")
    semantics = feed.get("timestamp_semantics") or (
        "scheduled_release" if kind == "calendar_metadata" else "published_or_updated")
    if not isinstance(semantics, str):
        raise FeedError("Invalid feed timestamp semantics.")
    return url, kind, semantics


def _options(limit, since, category):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise FeedError("Use a feed limit between 1 and 100.")
    day = None
    if since is not None:
        if not isinstance(since, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", since):
            raise FeedError("Use YYYY-MM-DD for --since.")
        try:
            day = dt.date.fromisoformat(since)
        except ValueError:
            raise FeedError("Use a valid YYYY-MM-DD date for --since.") from None
    if category is not None:
        if (not isinstance(category, str) or not category.strip() or len(category) > 256
                or any(ord(c) < 32 or ord(c) == 127 for c in category)):
            raise FeedError("Use a nonempty category of at most 256 characters.")
        category = category.strip().casefold()
    return day, category


def _xml_root(payload):
    if not isinstance(payload, (bytes, bytearray)) or not payload:
        raise FeedError("The feed did not return XML bytes.")
    if len(payload) > MAX_BYTES:
        raise FeedError("Feed response exceeds 4 MiB.")

    def reject_declaration(*_):
        raise FeedError("DTD and entity declarations are not supported in feeds.")

    # Expat checks the XML's declared encoding before ElementTree sees it;
    # a byte-string search alone would miss UTF-16 DOCTYPE declarations.
    guard = expat.ParserCreate()
    guard.StartDoctypeDeclHandler = reject_declaration
    guard.EntityDeclHandler = reject_declaration
    guard.ExternalEntityRefHandler = reject_declaration
    guard.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:
        guard.Parse(payload, True)
        return ET.fromstring(payload)
    except FeedError:
        raise
    except (expat.ExpatError, ET.ParseError, ValueError, UnicodeError):
        raise FeedError("The feed did not return well-formed supported XML.") from None


def _items(root):
    if root.tag == "rss" and root.get("version") in (None, "2.0"):
        channel = root.find("channel")
        if channel is None:
            raise FeedError("RSS feed has no channel.")
        return "rss2", channel.findall("item")
    if root.tag == RDF + "RDF" and root.find(RSS1 + "channel") is not None:
        return "rss1", root.findall(RSS1 + "item")
    if root.tag == ATOM + "feed":
        return "atom1", root.findall(ATOM + "entry")
    raise FeedError("Expected RSS 2.0, RSS 1.0/RDF or Atom 1.0.")


def _text(element):
    return re.sub(r"\s+", " ", "".join(element.itertext())).strip() if element is not None else ""


def _stamp(value, *, rss=False):
    value = value.strip() if isinstance(value, str) else ""
    if not value:
        return None
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            day = dt.date.fromisoformat(value)
            return _Stamp(value, day, dt.datetime.combine(day, dt.time(), UTC), "day")
        # AIIB publishes date-only English pubDate values, independent of OS locale.
        if rss and (match := re.fullmatch(r"([A-Za-z]+) ([0-9]{1,2}), ([0-9]{4})", value)):
            month, day_number, year = match.groups()
            if month not in _MONTHS:
                return None
            day = dt.date(int(year), _MONTHS[month], int(day_number))
            return _Stamp(day.isoformat(), day, dt.datetime.combine(day, dt.time(), UTC), "day")
        instant = None
        if rss:
            try:
                instant = parsedate_to_datetime(value)
            except (TypeError, ValueError, OverflowError):
                pass
        minute_precision = bool(re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}(?:[Zz]|[+-][0-9]{2}:[0-9]{2})", value))
        if instant is None and re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}"
                r"(?::[0-9]{2}(?:\.[0-9]{1,9})?)?(?:[Zz]|[+-][0-9]{2}:[0-9]{2})", value):
            instant = dt.datetime.fromisoformat(value[:-1] + "+00:00" if value[-1:] in ("Z", "z") else value)
        if instant is None or instant.tzinfo is None or instant.utcoffset() is None:
            return None
        instant = instant.astimezone(UTC)
        if minute_precision:
            return _Stamp(instant.isoformat(timespec="minutes"), instant.date(), instant, "minute")
        return _Stamp(instant.isoformat(), instant.date(), instant,
                      "fractional_second" if instant.microsecond else "second")
    except (TypeError, ValueError, OverflowError):
        return None


def _identity(value):
    value = value.strip() if isinstance(value, str) else ""
    if not value or len(value) > 8192 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        return None
    if value.lower().startswith(("http:", "https:")):
        return _public_url(value)
    return value


def _entry(item, format_name, feed_url):
    core = ATOM if format_name == "atom1" else RSS1 if format_name == "rss1" else ""
    title = _text(item.find(core + "title")) or _text(item.find(DC + "title"))
    if not title or len(title) > 4096:
        return None, "missing_or_invalid_title"
    dates, categories, identifier, link_text = {}, [], None, ""
    had_date = False
    if format_name == "atom1":
        identifier = _identity(_text(item.find(ATOM + "id")))
        links = [element for element in item.findall(ATOM + "link")
                 if element.get("rel", "alternate") == "alternate" and element.get("href")]
        links.sort(key=lambda element: 0 if element.get("type") in (None, "text/html", "application/xhtml+xml") else 1)
        if links:
            link_text = links[0].get("href", "")
        for name in ("published", "updated"):
            text = _text(item.find(ATOM + name))
            had_date = had_date or bool(text)
            parsed = _stamp(text)
            if parsed is not None:
                dates[name] = parsed
        for element in item.findall(ATOM + "category"):
            value = (element.get("label") or element.get("term") or "").strip()
            if value:
                categories.append(value)
    else:
        link_text = _text(item.find(core + "link"))
        guid = item.find("guid") if format_name == "rss2" else None
        identifier = _identity(_text(guid)) if guid is not None else _identity(item.get(RDF + "about"))
        # RSS GUIDs are only usable links when their permalink semantics and
        # absolute HTTP(S) syntax are explicit. Opaque IDs remain opaque.
        if not link_text and guid is not None and guid.get("isPermaLink", "true").lower() == "true":
            candidate = _text(guid)
            if candidate.lower().startswith(("http:", "https:")):
                link_text = candidate
        text = _text(item.find("pubDate")) if format_name == "rss2" else ""
        had_date = bool(text)
        parsed = _stamp(text, rss=True)
        if parsed is not None:
            dates["published"] = parsed
        text = _text(item.find(DC + "date"))
        had_date = had_date or bool(text)
        parsed = _stamp(text)
        if parsed is not None:
            dates["dc:date"] = parsed
        for element in item.findall(core + "category") + item.findall(DC + "subject"):
            value = _text(element)
            if value:
                categories.append(value)
    if not dates:
        return None, "invalid_date" if had_date else "missing_date"
    url = _public_url(link_text, base=feed_url) if link_text else None
    if link_text and url is None:
        return None, "unsafe_link"
    if url is None and identifier is None:
        return None, "missing_identity"
    if format_name == "atom1":
        date_name, stamp = max(dates.items(), key=lambda pair: (pair[1].order, pair[0] == "updated"))
    else:
        date_name = "published" if "published" in dates else "dc:date"
        stamp = dates[date_name]
    return {"title": title, "url": url, "identifier": identifier,
            "categories": sorted(set(categories), key=lambda value: (value.casefold(), value)),
            "dates": dates, "date_name": date_name, "stamp": stamp}, None


def parse_feed(payload, *, feed, limit=20, since=None, category=None):
    """Parse supplied bytes without network access, returning metadata rows."""
    since_day, category_filter = _options(limit, since, category)
    feed_url, declared_kind, semantics = _feed_info(feed)
    format_name, items = _items(_xml_root(payload))
    parsed, skipped = [], Counter()
    for item in items:
        entry, reason = _entry(item, format_name, feed_url)
        if reason:
            skipped[reason] += 1
        else:
            parsed.append(entry)
    if items and not parsed:
        raise FeedError("Feed entries have no usable dated metadata; no dates or links were invented.")
    # Stable provider identifiers take precedence. Repeated calendar links can
    # refer to different scheduled events and must not be merged by URL alone.
    for entry in parsed:
        fallback = (entry["url"], entry["stamp"].text, entry["title"]) if declared_kind == "calendar_metadata" else (entry["url"],)
        entry["dedupe_key"] = ("id", entry["identifier"]) if entry["identifier"] is not None else ("url", *fallback)
    parsed.sort(key=lambda entry: (entry["url"] or "", entry["identifier"] or "", entry["title"]))
    parsed.sort(key=lambda entry: entry["stamp"].order, reverse=True)
    unique, seen = [], set()
    for entry in parsed:
        if entry["dedupe_key"] in seen:
            skipped["duplicate_identity"] += 1
            continue
        seen.add(entry["dedupe_key"])
        unique.append(entry)
    out = []
    for entry in unique:
        stamp = entry["stamp"]
        if since_day is not None and stamp.day < since_day:
            continue
        if category_filter is not None and not any(category_filter in value.casefold() for value in entry["categories"]):
            continue
        metadata = {
            "feed_id": feed["id"], "provider": feed["provider"], "title": entry["title"],
            "url": entry["url"], "identifier": entry["identifier"], "categories": entry["categories"],
            "feed_url": feed_url, "format": format_name,
            "data_kind": "calendar_metadata" if declared_kind == "calendar_metadata" else "release_metadata",
            "feed_data_kind": declared_kind, "timestamp_semantics": semantics,
            "date_precision": stamp.precision, "date_basis": entry["date_name"],
            "skipped_entries": dict(sorted(skipped.items())),
            "scope": "feed metadata only; no article body or inferred numeric observations",
        }
        if declared_kind == "calendar_metadata":
            metadata["scheduled_at"] = stamp.text
        else:
            for name in ("published", "updated"):
                if name in entry["dates"]:
                    metadata[name + "_at"] = entry["dates"][name].text
            if "dc:date" in entry["dates"]:
                metadata["dc_date"] = entry["dates"]["dc:date"].text
        out.append({"source": "finance-rss", "series": feed["id"], "period": stamp.text,
                    "value": None, "unit": None, "metadata": metadata})
        if len(out) == limit:
            break
    return out


def read_feed(feed_id, limit=20, since=None, category=None, *, raw):
    """Fetch one approved no-key feed, then return only its entry metadata."""
    _options(limit, since, category)
    feed = _catalog_feed(feed_id)
    feed_url, _, _ = _feed_info(feed)
    return parse_feed(raw(feed_url), feed=feed, limit=limit, since=since, category=category)


_NUMERIC_SPECS = {
    "rba-cb12": ("{http://www.cbwiki.net/wiki/index.php/Specification_1.2/}", "AUD", "target_per_base"),
    "ecb-cb11": ("{http://www.cbwiki.net/wiki/index.php/Specification_1.1}", "EUR", "target_per_base"),
    "boc-cb11": ("{http://www.cbwiki.net/wiki/index.php/Specification_1.1}", "CAD", "base_per_target"),
}


def _numeric_config(feed):
    feed_url, kind, _ = _feed_info(feed)
    parser = feed.get("numeric_parser")
    if kind != "fx_rates" or parser not in _NUMERIC_SPECS:
        raise FeedError("This feed has no supported, explicitly declared numeric schema.")
    namespace, base, convention = _NUMERIC_SPECS[parser]
    if feed.get("quote_convention", convention) != convention:
        raise FeedError("The feed quote convention does not match its verified numeric schema.")
    if feed.get("expected_base_currency", base) != base:
        raise FeedError("The catalog base currency does not match its verified numeric schema.")
    target = feed.get("expected_target_currency")
    if target is not None and (not isinstance(target, str) or not re.fullmatch(r"[A-Z]{3}", target)
                               or target in ("XXX", base)):
        raise FeedError("The catalog has an invalid target-currency constraint.")
    return feed_url, parser, namespace, base, convention


def _one(parent, name):
    elements = parent.findall(name)
    if len(elements) != 1:
        raise FeedError("A structured exchange-rate field is missing or ambiguous.")
    return elements[0]


def _required_text(parent, name):
    element = _one(parent, name)
    if len(element) or not (element.text or "").strip():
        raise FeedError("A structured exchange-rate field has an unsupported value.")
    return element.text.strip()


def _rate_number(text):
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise FeedError("The feed returned an invalid exchange-rate value.") from None
    if not value.is_finite() or value <= 0:
        raise FeedError("Exchange-rate observations must be positive finite numbers.")
    return str(value)


def _decimal_places(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{1,3}", text.strip()):
        raise FeedError("The feed returned invalid decimal-place metadata.")
    return int(text)


def parse_numeric_feed(payload, *, feed, since=None):
    """Read only declared RSS-CB numeric elements, never prose or titles.

    Quote direction is provider-specific. In particular, BoC's source labels
    need reversing to describe CAD per foreign currency; the value is unchanged.
    """
    since_day, _ = _options(100, since, None)
    feed_url, parser, cb, expected_base, convention = _numeric_config(feed)
    root = _xml_root(payload)
    if root.tag != RDF + "RDF":
        raise FeedError("The declared numeric feed must be RSS 1.0/RDF.")
    items = root.findall(RSS1 + "item")
    records, skipped_index = {}, 0
    for item in items:
        statistics = _one(item, cb + "statistics")
        rate = _one(statistics, cb + "exchangeRate")
        provider_base = _required_text(rate, cb + "baseCurrency")
        provider_target = _required_text(rate, cb + "targetCurrency")
        if provider_base != expected_base or not re.fullmatch(r"[A-Z]{3}", provider_target):
            raise FeedError("The feed returned unsupported exchange-rate dimensions.")
        if feed.get("expected_target_currency") is not None and provider_target != feed["expected_target_currency"]:
            raise FeedError("The feed returned a different target currency than the catalog entry.")
        if parser == "rba-cb12" and provider_target == "XXX":
            # RBA's XXX series is its trade-weighted index, not a currency pair.
            skipped_index += 1
            continue
        if provider_target == "XXX" or provider_target == provider_base:
            raise FeedError("The feed returned a non-currency or degenerate pair.")
        rate_type = _required_text(rate, cb + "rateType")
        provider_unit, unit_multiplier = None, None
        if parser == "rba-cb12":
            observation = _one(rate, cb + "observation")
            value = _rate_number(_required_text(observation, cb + "value"))
            provider_unit = _required_text(observation, cb + "unit")
            if provider_unit != provider_base:
                raise FeedError("RBA returned an unsupported observation unit.")
            decimals = _decimal_places(_required_text(observation, cb + "decimals"))
            observation_period = _one(rate, cb + "observationPeriod")
            frequency = _required_text(observation_period, cb + "frequency")
            raw_period = _required_text(observation_period, cb + "period")
            date_basis, semantics = "cb_observation_period", "exchange_rate_observation_period"
        else:
            value_element = _one(rate, cb + "value")
            value = _rate_number(_required_text(rate, cb + "value"))
            decimals = _decimal_places(value_element.get("decimals"))
            if parser == "boc-cb11":
                observation_period = _one(rate, cb + "observationPeriod")
                if len(observation_period):
                    raise FeedError("BoC returned an unsupported observation period.")
                raw_period = (observation_period.text or "").strip()
                frequency = observation_period.get("frequency", "")
                date_basis, semantics = "cb_observation_period", "exchange_rate_observation_period"
            else:
                unit_multiplier = _one(rate, cb + "baseCurrency").get("unit_mult")
                if unit_multiplier != "0":
                    raise FeedError("ECB returned an unsupported currency-unit multiplier.")
                raw_period = _required_text(item, DC + "date")
                frequency = value_element.get("frequency", "")
                date_basis, semantics = "feed_dc_date", "reference_rate_feed_date"
        if frequency != "daily":
            raise FeedError("The feed returned an unsupported exchange-rate frequency.")
        stamp = _stamp(raw_period)
        if stamp is None or (parser == "rba-cb12" and stamp.precision != "day"):
            raise FeedError("The feed returned an invalid structured rate period.")
        if convention == "target_per_base":
            base, quote_currency = provider_base, provider_target
        else:
            base, quote_currency = provider_target, provider_base
        link = _text(item.find(RSS1 + "link"))
        url = _public_url(link, base=feed_url) if link else None
        if link and url is None:
            raise FeedError("The rate feed returned an unsafe item link.")
        publication = _stamp(_text(item.find(DC + "date")))
        metadata = {
            "feed_id": feed["id"], "provider": feed["provider"], "feed_url": feed_url,
            "url": url, "data_kind": "fx_rates", "format": "rss1", "numeric_parser": parser,
            "base_currency": base, "quote_currency": quote_currency, "base_unit_amount": "1",
            "quote_convention": convention, "provider_base_currency": provider_base,
            "provider_target_currency": provider_target, "provider_unit": provider_unit,
            "provider_unit_multiplier": unit_multiplier, "provider_rate_type": rate_type,
            "provider_frequency": frequency, "provider_decimals": decimals,
            "provider_period": raw_period, "date_basis": date_basis,
            "date_precision": stamp.precision, "timestamp_semantics": semantics,
            "feed_dc_date": publication.text if publication else None,
            "scope": "structured reference-rate feed window; not execution quotes or complete history",
        }
        row = {"source": "rss-rates", "series": feed["id"] + ":" + base + "/" + quote_currency,
               "period": stamp.text, "value": value, "unit": quote_currency + "/" + base,
               "metadata": metadata}
        key = (base, quote_currency, stamp.text)
        if key in records and records[key] != row:
            raise FeedError("The feed returned conflicting observations for one currency pair and period.")
        records[key] = row
    out = []
    for row in records.values():
        if since_day is not None and dt.date.fromisoformat(row["period"][:10]) < since_day:
            continue
        row["metadata"]["skipped_non_currency_count"] = skipped_index
        out.append(row)
    out.sort(key=lambda row: row["series"])
    out.sort(key=lambda row: row["period"], reverse=True)
    return out


def read_numeric_feed(feed_id, since=None, *, raw):
    """Fetch an approved, explicitly supported structured numeric feed."""
    _options(100, since, None)
    feed = _catalog_feed(feed_id)
    feed_url, _, _, _, _ = _numeric_config(feed)
    return parse_numeric_feed(raw(feed_url), feed=feed, since=since)
