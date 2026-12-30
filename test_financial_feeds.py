"""Synthetic, offline tests for official financial feed metadata and FX XML."""
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

import datahub
import financial_feeds as feeds


RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RSS_NS = "http://purl.org/rss/1.0/"
DC_NS = "http://purl.org/dc/elements/1.1/"
ATOM_NS = "http://www.w3.org/2005/Atom"
CB11_NS = "http://www.cbwiki.net/wiki/index.php/Specification_1.1"
CB12_NS = "http://www.cbwiki.net/wiki/index.php/Specification_1.2/"
PUBLIC_URL = "https://official.example.invalid/releases/synthetic"


def descriptor(feed_id="synthetic-release", **changes):
    item = {"id": feed_id, "title": "Synthetic official releases", "provider": "Synthetic institution",
            "region": "international", "category": "statistics", "format": "rss2",
            "data_kind": "release_metadata", "access": "no_key", "settings": [],
            "feed_url": "https://official.example.invalid/feeds/releases.xml",
            "discovery_url": "https://official.example.invalid/feeds/"}
    return {**item, **changes}


def rss_item(title="Synthetic release", *, published="Tue, 02 Jan 2024 10:30:00 +0900",
             link=PUBLIC_URL, guid=None, permalink=False, categories=(), extra=""):
    parts = ["<item>"]
    if title is not None:
        parts.append("<title>" + escape(title) + "</title>")
    if link is not None:
        parts.append("<link>" + escape(link) + "</link>")
    if guid is not None:
        parts.append("<guid isPermaLink=" + quoteattr("true" if permalink else "false") + ">" +
                     escape(guid) + "</guid>")
    if published is not None:
        parts.append("<pubDate>" + escape(published) + "</pubDate>")
    parts.extend("<category>" + escape(value) + "</category>" for value in categories)
    return "".join(parts) + extra + "</item>"


def rss2(*items):
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" '
            'xmlns:dc="' + DC_NS + '" xmlns:content="http://purl.org/rss/1.0/modules/content/">'
            '<channel><title>Synthetic channel</title>' + "".join(items) + '</channel></rss>').encode()


def rdf_feed(*items, cb_namespace=CB11_NS):
    return ('<rdf:RDF xmlns:rdf="' + RDF_NS + '" xmlns:rss="' + RSS_NS +
            '" xmlns:dc="' + DC_NS + '" xmlns:cb="' + cb_namespace + '">'
            '<rss:channel rdf:about="https://official.example.invalid/feeds/releases.xml">'
            '<rss:title>Synthetic channel</rss:title></rss:channel>' + "".join(items) + '</rdf:RDF>').encode()


def numeric_descriptor(parser):
    feed_id = {"rba-cb12": "rba-fx", "boc-cb11": "boc-fx", "ecb-cb11": "ecb-fx"}[parser]
    convention = "base_per_target" if parser == "boc-cb11" else "target_per_base"
    return descriptor(feed_id, data_kind="fx_rates", format="rss1", numeric_parser=parser,
                      quote_convention=convention, feed_url="https://official.example.invalid/" + feed_id + ".xml")


def rate_item(contents, *, published="2024-01-03T01:00:00Z", link=PUBLIC_URL):
    date = "<dc:date>" + escape(published) + "</dc:date>" if published is not None else ""
    url = "<rss:link>" + escape(link) + "</rss:link>" if link is not None else ""
    return ('<rss:item><rss:title>SYNTHETIC_TITLE_RATE_999999</rss:title>' + url + date +
            '<rss:description>SYNTHETIC_RATE_ARTICLE_12345</rss:description>'
            '<cb:statistics><cb:exchangeRate>' + contents + '</cb:exchangeRate></cb:statistics></rss:item>')


def rba_rate(value="1.2345", *, target="USD", base="AUD", unit="AUD", decimals="4",
             period="2024-01-02", frequency="daily", **item_options):
    contents = ('<cb:observation><cb:value>' + escape(value) + '</cb:value><cb:unit>' + escape(unit) +
                '</cb:unit><cb:decimals>' + escape(decimals) + '</cb:decimals></cb:observation>'
                '<cb:baseCurrency>' + escape(base) + '</cb:baseCurrency><cb:targetCurrency>' + escape(target) +
                '</cb:targetCurrency><cb:rateType>Synthetic reference rate</cb:rateType>'
                '<cb:observationPeriod><cb:frequency>' + escape(frequency) + '</cb:frequency><cb:period>' +
                escape(period) + '</cb:period></cb:observationPeriod>')
    return rate_item(contents, **item_options)


def boc_rate(value="0.4567", *, target="AUD", base="CAD", decimals="4",
             period="2024-01-02T16:30:00-05:00", frequency="daily", **item_options):
    contents = ('<cb:value decimals=' + quoteattr(decimals) + '>' + escape(value) + '</cb:value>'
                '<cb:baseCurrency>' + escape(base) + '</cb:baseCurrency><cb:targetCurrency>' + escape(target) +
                '</cb:targetCurrency><cb:rateType>Synthetic reference rate</cb:rateType>'
                '<cb:observationPeriod frequency=' + quoteattr(frequency) + '>' + escape(period) +
                '</cb:observationPeriod>')
    return rate_item(contents, **item_options)


def ecb_rate(value="1.246800", *, target="USD", base="EUR", decimals="6", multiplier="0",
             frequency="daily", **item_options):
    contents = ('<cb:value decimals=' + quoteattr(decimals) + ' frequency=' + quoteattr(frequency) + '>' +
                escape(value) + '</cb:value><cb:baseCurrency unit_mult=' + quoteattr(multiplier) + '>' +
                escape(base) + '</cb:baseCurrency><cb:targetCurrency>' + escape(target) +
                '</cb:targetCurrency><cb:rateType>Synthetic reference rate</cb:rateType>')
    return rate_item(contents, **item_options)


def forbidden_request(*args, **kwargs):
    raise AssertionError("An offline feed test attempted an unexpected request.")


class FeedFixture(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.registry = Path(self.directory.name) / "financial_feeds.json"
        self.feed = descriptor()
        self.write_registry(self.feed)
        self.registry_patch = patch.object(feeds, "REGISTRY_PATH", self.registry)
        self.registry_patch.start()
        self.addCleanup(self.registry_patch.stop)

    def write_registry(self, *items):
        self.registry.write_text(json.dumps({"schema_version": 1, "feeds": list(items)}), encoding="utf-8")


class MetadataFeedTests(FeedFixture):
    def test_rss2_normalizes_timezone_and_returns_only_metadata(self):
        payload = rss2(rss_item("Synthetic indicator rises 7.654321%", guid="urn:synthetic:release",
                               categories=("Statistics", "Monthly"), extra=
                               "<description>PRIVATE_DESCRIPTION_946</description>"
                               "<content:encoded><![CDATA[<p>PRIVATE_ARTICLE_381</p>]]></content:encoded>"))
        rows = feeds.parse_feed(payload, feed=self.feed)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(set(row), {"source", "series", "period", "value", "unit", "metadata"})
        self.assertEqual((row["source"], row["series"], row["period"]),
                         ("finance-rss", self.feed["id"], "2024-01-02T01:30:00+00:00"))
        self.assertIsNone(row["value"])
        self.assertIsNone(row["unit"])
        self.assertEqual(row["metadata"]["identifier"], "urn:synthetic:release")
        self.assertEqual(row["metadata"]["format"], "rss2")
        self.assertEqual(row["metadata"]["published_at"], row["period"])
        rendered = json.dumps(rows)
        self.assertNotIn("PRIVATE_DESCRIPTION_946", rendered)
        self.assertNotIn("PRIVATE_ARTICLE_381", rendered)

    def test_english_rss_days_preserve_precision(self):
        for date in ("February 29, 2024", "Feb 29, 2024"):
            rows = feeds.parse_feed(rss2(rss_item(published=date)), feed=descriptor())
            self.assertEqual(rows[0]["period"], "2024-02-29")
        for date in ("February 29, 2023", "Foo 1, 2024"):
            with self.assertRaises(feeds.FeedError):
                feeds.parse_feed(rss2(rss_item(published=date)), feed=descriptor())

    def test_rss1_date_only_retains_day_precision_and_dc_date(self):
        payload = rdf_feed('<rss:item rdf:about="urn:synthetic:date-only">'
                           '<rss:title>Daily release</rss:title><rss:link>' + PUBLIC_URL + '</rss:link>'
                           '<dc:date>2024-01-02</dc:date><dc:subject>Statistics</dc:subject></rss:item>')
        row = feeds.parse_feed(payload, feed=self.feed, since="2024-01-02")[0]
        self.assertEqual(row["period"], "2024-01-02")
        self.assertEqual(row["metadata"]["date_precision"], "day")
        self.assertEqual(row["metadata"]["date_basis"], "dc:date")
        self.assertEqual(row["metadata"]["dc_date"], "2024-01-02")
        self.assertEqual(feeds.parse_feed(payload, feed=self.feed, since="2024-01-03"), [])

    def test_rss1_iso_minute_timestamp_retains_precision_after_utc_conversion(self):
        payload = rdf_feed('<rss:item rdf:about="urn:synthetic:minute">'
                           '<rss:title>Synthetic minutes release</rss:title><rss:link>' + PUBLIC_URL + '</rss:link>'
                           '<dc:date>2024-04-09T15:45+10:00</dc:date></rss:item>')
        row = feeds.parse_feed(payload, feed=self.feed)[0]
        self.assertEqual(row["period"], "2024-04-09T05:45+00:00")
        self.assertEqual(row["metadata"]["dc_date"], row["period"])
        self.assertEqual(row["metadata"]["date_precision"], "minute")

    def test_atom_keeps_published_updated_and_uses_alternate_link(self):
        payload = ('<feed xmlns="' + ATOM_NS + '"><title>Synthetic Atom</title><entry>'
                   '<id>urn:synthetic:atom</id><title>Revised statistics</title>'
                   '<link rel="self" href="https://official.example.invalid/private-atom"/>'
                   '<link rel="alternate" type="text/html" href="../releases/revised"/>'
                   '<published>2024-01-02T09:00:00+09:00</published>'
                   '<updated>2024-01-03T01:00:00Z</updated>'
                   '<category term="statistics" label="Statistical releases"/>'
                   '<summary>PRIVATE_ATOM_SUMMARY</summary><content>PRIVATE_ATOM_BODY</content>'
                   '</entry></feed>').encode()
        row = feeds.parse_feed(payload, feed=self.feed)[0]
        self.assertEqual(row["period"], "2024-01-03T01:00:00+00:00")
        self.assertEqual(row["metadata"]["published_at"], "2024-01-02T00:00:00+00:00")
        self.assertEqual(row["metadata"]["updated_at"], row["period"])
        self.assertEqual(row["metadata"]["date_basis"], "updated")
        self.assertEqual(row["metadata"]["url"], "https://official.example.invalid/releases/revised")
        self.assertEqual(row["metadata"]["categories"], ["Statistical releases"])
        self.assertNotIn("PRIVATE_ATOM", json.dumps(row))

    def test_guid_dedup_keeps_latest_without_merging_distinct_ids(self):
        shared = "https://official.example.invalid/releases/shared"
        payload = rss2(
            rss_item("old identity", guid="urn:one", published="2024-01-01", link=PUBLIC_URL),
            rss_item("new identity", guid="urn:one", published="2024-01-03", link=shared),
            rss_item("distinct identity", guid="urn:two", published="2024-01-02", link=shared),
            rss_item("old fallback", published="2024-01-01", link=PUBLIC_URL),
            rss_item("new fallback", published="2024-01-04", link=PUBLIC_URL))
        rows = feeds.parse_feed(payload, feed=self.feed)
        self.assertEqual([row["metadata"]["title"] for row in rows],
                         ["new fallback", "new identity", "distinct identity"])
        self.assertTrue(all(row["metadata"]["skipped_entries"]["duplicate_identity"] == 2 for row in rows))

    def test_calendar_shared_url_and_time_preserve_distinct_events(self):
        calendar = descriptor(data_kind="calendar_metadata")
        first = rss_item("Synthetic employment release", published="2024-02-01T09:00:00Z")
        second = rss_item("Synthetic price release", published="2024-02-01T09:00:00Z")
        later = rss_item("Synthetic later release", published="2024-02-02T09:00:00Z")
        rows = feeds.parse_feed(rss2(first, second, first, later), feed=calendar)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["metadata"]["title"], "Synthetic later release")
        for row in rows:
            self.assertIsNone(row["value"])
            self.assertEqual(row["metadata"]["data_kind"], "calendar_metadata")
            self.assertEqual(row["metadata"]["timestamp_semantics"], "scheduled_release")
            self.assertEqual(row["metadata"]["scheduled_at"], row["period"])
            self.assertNotIn("published_at", row["metadata"])
            self.assertEqual(row["metadata"]["skipped_entries"]["duplicate_identity"], 1)

    def test_invalid_and_missing_dates_are_skipped_without_invented_times(self):
        payload = rss2(rss_item("usable", guid="valid"),
                       rss_item("no date", guid="missing", published=None),
                       rss_item("invalid date", guid="invalid", published="2024-02-30"),
                       rss_item("no timezone", guid="naive", published="2024-01-02T10:00:00"),
                       rss_item(None, guid="no-title"))
        rows = feeds.parse_feed(payload, feed=self.feed)
        self.assertEqual([row["metadata"]["title"] for row in rows], ["usable"])
        self.assertEqual(rows[0]["metadata"]["skipped_entries"],
                         {"invalid_date": 2, "missing_date": 1, "missing_or_invalid_title": 1})
        with self.assertRaises(feeds.FeedError):
            feeds.parse_feed(rss2(rss_item(published=None)), feed=self.feed)

    def test_filtering_is_inclusive_after_utc_conversion_and_before_limit(self):
        payload = rss2(
            rss_item("other category", guid="other", published="2024-01-04", categories=("Markets",)),
            rss_item("new matching", guid="new", published="2024-01-03", categories=("Monthly Statistics",)),
            rss_item("older matching", guid="older", published="2024-01-02", categories=("Statistics",)),
            rss_item("local day crosses UTC", guid="crosses", published="2024-01-03T01:00:00+14:00",
                     categories=("Statistics",)))
        rows = feeds.parse_feed(payload, feed=self.feed, since="2024-01-03", category="STATISTICS", limit=1)
        self.assertEqual([row["metadata"]["title"] for row in rows], ["new matching"])
        self.assertEqual(feeds.parse_feed(payload, feed=self.feed, category="not present"), [])

    def test_safe_public_links_and_explicit_guid_permalink_semantics(self):
        payload = rss2(
            rss_item("relative", guid="relative", link="../release?id=one#details"),
            rss_item("canonical host", guid="canonical", link="https://OFFICIAL.EXAMPLE.INVALID:443/release"),
            rss_item("public nondefault port", guid="nondefault", link="https://official.example.invalid:444/a"),
            rss_item("opaque GUID", guid="urn:synthetic:opaque", link=None),
            rss_item("non-permalink URL GUID", guid=PUBLIC_URL + "/id", link=None),
            rss_item("permalink GUID", guid=PUBLIC_URL + "/permalink", link=None, permalink=True))
        rows = {row["metadata"]["title"]: row["metadata"] for row in feeds.parse_feed(payload, feed=self.feed)}
        self.assertEqual(rows["relative"]["url"], "https://official.example.invalid/release?id=one#details")
        self.assertEqual(rows["canonical host"]["url"], "https://official.example.invalid/release")
        self.assertEqual(rows["public nondefault port"]["url"], "https://official.example.invalid:444/a")
        self.assertIsNone(rows["opaque GUID"]["url"])
        self.assertIsNone(rows["non-permalink URL GUID"]["url"])
        self.assertEqual(rows["permalink GUID"]["url"], PUBLIC_URL + "/permalink")

    def test_unsafe_item_links_are_discarded(self):
        unsafe = ["javascript:alert(1)", "file:///etc/passwd", "data:text/html,content",
                  "http://127.0.0.1/a", "https://[::1]/a", "http://2130706433/a", "http://0x7f000001/a",
                  "https://localhost/a", "https://private.internal/a", "https://user:password@example.invalid/a",
                  "https://official.example.invalid:0/a", "https://official.example.invalid:65536/a",
                  "https://official.example.invalid\\@127.0.0.1/a",
                  "www.example.invalid/article"]
        payload = rss2(rss_item("usable", guid="valid"),
                       *(rss_item("unsafe", guid="bad-" + str(index), link=url)
                         for index, url in enumerate(unsafe)))
        rows = feeds.parse_feed(payload, feed=self.feed)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["metadata"]["title"], "usable")
        self.assertEqual(rows[0]["metadata"]["skipped_entries"]["unsafe_link"], len(unsafe))

    def test_doctype_and_entity_declarations_are_rejected_in_utf8_and_utf16(self):
        for encoding in ("UTF-8", "UTF-16"):
            xml = ('<?xml version="1.0" encoding="' + encoding + '"?>'
                   '<!DOCTYPE rss [<!ENTITY external SYSTEM "https://example.invalid/never-fetch">]>'
                   '<rss version="2.0"><channel><item><title>&external;</title></item></channel></rss>')
            with self.subTest(encoding=encoding), self.assertRaises(feeds.FeedError):
                feeds.parse_feed(xml.encode(encoding), feed=self.feed)
        valid = rss2(rss_item()).decode().replace('encoding="UTF-8"', 'encoding="UTF-16"').encode("utf-16")
        self.assertEqual(len(feeds.parse_feed(valid, feed=self.feed)), 1)

    def test_empty_supported_feeds_are_distinct_from_malformed_xml(self):
        empty = [rss2(), rdf_feed(), ('<feed xmlns="' + ATOM_NS + '"/>').encode()]
        for payload in empty:
            with self.subTest(payload=payload):
                self.assertEqual(feeds.parse_feed(payload, feed=self.feed), [])
        for payload in (b"", b"<rss><channel>", b"<html><body>Upstream error</body></html>", "not bytes"):
            with self.subTest(payload=payload), self.assertRaises(feeds.FeedError):
                feeds.parse_feed(payload, feed=self.feed)
        with patch.object(feeds, "MAX_BYTES", 32), self.assertRaises(feeds.FeedError):
            feeds.parse_feed(rss2(rss_item()), feed=self.feed)

    def test_bad_options_fail_before_any_fetch(self):
        cases = [{"limit": value} for value in (0, 101, True, "20")]
        cases += [{"since": value} for value in ("", "2024-02-30", "20240102", "2024-01-02T00:00:00Z")]
        cases += [{"category": value} for value in (" ", "bad\ncategory", "x" * 257)]
        for options in cases:
            with self.subTest(options=options), self.assertRaises(feeds.FeedError):
                feeds.read_feed(self.feed["id"], raw=forbidden_request, **options)

    def test_unknown_setup_reference_or_unsafe_registry_url_fail_before_fetch(self):
        for feed_id in ("unknown-feed", "https://example.invalid/arbitrary.xml", "../private"):
            with self.subTest(feed_id=feed_id), self.assertRaises(feeds.FeedError):
                feeds.read_feed(feed_id, raw=forbidden_request)
        for changes in ({"access": "personal_setup", "settings": ["SYNTHETIC_API_KEY"]},
                        {"access": "reference"}, {"feed_url": "http://official.example.invalid/rss.xml"},
                        {"feed_url": "https://127.0.0.1/rss.xml"},
                        {"feed_url": "https://key:secret@official.example.invalid/rss.xml"}):
            with self.subTest(changes=changes), self.assertRaises(feeds.FeedError):
                self.write_registry({**self.feed, **changes})
                feeds.read_feed(self.feed["id"], raw=forbidden_request)

    def test_reader_fetches_exactly_one_registered_url_and_propagates_transport_errors(self):
        calls = []

        def raw(url):
            calls.append(url)
            return rss2(rss_item(extra="<description>https://example.invalid/article-body</description>"))

        self.assertEqual(len(feeds.read_feed(self.feed["id"], raw=raw)), 1)
        self.assertEqual(calls, [self.feed["feed_url"]])
        problem = datahub.DataError("Synthetic transport failure.")

        def fail(url):
            raise problem

        with self.assertRaises(datahub.DataError) as caught:
            feeds.read_feed(self.feed["id"], raw=fail)
        self.assertIs(caught.exception, problem)

    def test_catalog_duplicate_identifiers_are_rejected_before_fetch(self):
        self.write_registry(self.feed, self.feed)
        with self.assertRaises(feeds.FeedError):
            feeds.read_feed(self.feed["id"], raw=forbidden_request)


class NumericFeedTests(FeedFixture):
    def test_rba_precise_values_currency_units_and_twi_exclusion(self):
        value = "1.987654321012345678900"
        payload = rdf_feed(rba_rate(value, decimals="21"), rba_rate("97.6543", target="JPY"),
                           rba_rate("83.4321", target="XXX"), cb_namespace=CB12_NS)
        rows = feeds.parse_numeric_feed(payload, feed=numeric_descriptor("rba-cb12"))
        self.assertEqual({row["series"] for row in rows}, {"rba-fx:AUD/USD", "rba-fx:AUD/JPY"})
        row = next(row for row in rows if row["unit"] == "USD/AUD")
        self.assertEqual((row["source"], row["value"], row["period"]), ("rss-rates", value, "2024-01-02"))
        self.assertEqual(row["metadata"]["date_basis"], "cb_observation_period")
        self.assertEqual(row["metadata"]["date_precision"], "day")
        self.assertEqual(row["metadata"]["feed_dc_date"], "2024-01-03T01:00:00+00:00")
        self.assertEqual(row["metadata"]["provider_decimals"], 21)
        self.assertEqual(row["metadata"]["provider_unit"], "AUD")
        self.assertTrue(all(row["metadata"]["skipped_non_currency_count"] == 1 for row in rows))
        self.assertNotIn("SYNTHETIC_TITLE_RATE_999999", json.dumps(rows))
        self.assertNotIn("SYNTHETIC_RATE_ARTICLE_12345", json.dumps(rows))

    def test_boc_relabels_quote_direction_without_inverting_value(self):
        value = "2.13579024681357902468"
        row = feeds.parse_numeric_feed(rdf_feed(boc_rate(value, decimals="20")),
                                       feed=numeric_descriptor("boc-cb11"))[0]
        self.assertEqual((row["series"], row["unit"], row["value"]), ("boc-fx:AUD/CAD", "CAD/AUD", value))
        self.assertEqual(row["period"], "2024-01-02T21:30:00+00:00")
        self.assertEqual(row["metadata"]["base_currency"], "AUD")
        self.assertEqual(row["metadata"]["quote_currency"], "CAD")
        self.assertEqual(row["metadata"]["provider_base_currency"], "CAD")
        self.assertEqual(row["metadata"]["provider_target_currency"], "AUD")
        self.assertEqual(row["metadata"]["quote_convention"], "base_per_target")
        self.assertEqual(row["metadata"]["date_basis"], "cb_observation_period")

    def test_ecb_explicitly_labels_feed_date_instead_of_claiming_valuation_time(self):
        row = feeds.parse_numeric_feed(
            rdf_feed(ecb_rate(published="2024-01-04T18:00:00+02:00")),
            feed=numeric_descriptor("ecb-cb11"))[0]
        self.assertEqual((row["series"], row["unit"], row["value"]),
                         ("ecb-fx:EUR/USD", "USD/EUR", "1.246800"))
        self.assertEqual(row["period"], "2024-01-04T16:00:00+00:00")
        self.assertEqual(row["metadata"]["date_basis"], "feed_dc_date")
        self.assertEqual(row["metadata"]["timestamp_semantics"], "reference_rate_feed_date")
        self.assertEqual(row["metadata"]["provider_unit_multiplier"], "0")
        self.assertEqual(row["metadata"]["feed_dc_date"], row["period"])
        self.assertNotIn("valuation_time", row["metadata"])

    def test_zero_negative_nonfinite_and_missing_structured_values_fail(self):
        definition = numeric_descriptor("boc-cb11")
        for value in ("0", "-1.2", "NaN", "sNaN", "Infinity", "-Infinity", "not a number", "", "1,234"):
            with self.subTest(value=value), self.assertRaises(feeds.FeedError):
                feeds.parse_numeric_feed(rdf_feed(boc_rate(value)), feed=definition)
        missing = boc_rate().replace('<cb:value decimals="4">0.4567</cb:value>', "")
        with self.assertRaises(feeds.FeedError):
            # The numeric-looking title and description cannot replace a missing CB value.
            feeds.parse_numeric_feed(rdf_feed(missing), feed=definition)

    def test_structured_scale_currency_frequency_and_period_mismatches_fail(self):
        examples = [
            ("rba-cb12", rba_rate(unit="USD"), CB12_NS),
            ("rba-cb12", rba_rate(period="2024-01-02T01:00:00Z"), CB12_NS),
            ("rba-cb12", rba_rate(decimals="-1"), CB12_NS),
            ("ecb-cb11", ecb_rate(multiplier="2"), CB11_NS),
            ("ecb-cb11", ecb_rate(base="USD"), CB11_NS),
            ("ecb-cb11", ecb_rate(published=None), CB11_NS),
            ("boc-cb11", boc_rate(base="USD"), CB11_NS),
            ("boc-cb11", boc_rate(target="CAD"), CB11_NS),
            ("boc-cb11", boc_rate(target="XXX"), CB11_NS),
            ("boc-cb11", boc_rate(target="usd"), CB11_NS),
            ("boc-cb11", boc_rate(frequency="weekly"), CB11_NS),
            ("boc-cb11", boc_rate(period="2024-02-30"), CB11_NS),
            ("boc-cb11", boc_rate(period="2024-01-02T12:00:00"), CB11_NS),
        ]
        for parser, item, namespace in examples:
            with self.subTest(parser=parser, item=item), self.assertRaises(feeds.FeedError):
                feeds.parse_numeric_feed(rdf_feed(item, cb_namespace=namespace), feed=numeric_descriptor(parser))

    def test_wrong_namespace_and_ambiguous_structured_fields_are_rejected(self):
        definition = numeric_descriptor("boc-cb11")
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(rdf_feed(boc_rate(), cb_namespace="https://example.invalid/cb-spoof"),
                                     feed=definition)
        duplicate = boc_rate().replace('</cb:exchangeRate>', '<cb:value decimals="4">0.4567</cb:value></cb:exchangeRate>')
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(rdf_feed(duplicate), feed=definition)
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(rss2(rss_item("Title rate is 7.12345")), feed=definition)

    def test_exact_duplicates_collapse_but_conflicting_values_fail(self):
        definition = numeric_descriptor("boc-cb11")
        one = boc_rate()
        self.assertEqual(len(feeds.parse_numeric_feed(rdf_feed(one, one), feed=definition)), 1)
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(rdf_feed(one, boc_rate("0.9876")), feed=definition)

    def test_validation_precedes_since_filter_and_results_are_ordered(self):
        definition = numeric_descriptor("rba-cb12")
        payload = rdf_feed(rba_rate(target="USD", period="2024-01-02"),
                           rba_rate(target="JPY", period="2024-01-02"),
                           rba_rate(target="CAD", period="2024-01-03"), cb_namespace=CB12_NS)
        rows = feeds.parse_numeric_feed(payload, feed=definition, since="2024-01-02")
        self.assertEqual([row["series"] for row in rows], ["rba-fx:AUD/CAD", "rba-fx:AUD/JPY", "rba-fx:AUD/USD"])
        self.assertEqual(len(feeds.parse_numeric_feed(payload, feed=definition, since="2024-01-03")), 1)
        invalid_old = rdf_feed(rba_rate(period="2024-01-04"), rba_rate("0", period="2024-01-01"), cb_namespace=CB12_NS)
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(invalid_old, feed=definition, since="2024-01-03")

    def test_numeric_reader_requires_supported_schema_before_fetch(self):
        definitions = [self.feed, {**numeric_descriptor("ecb-cb11"), "numeric_parser": "unknown"},
                       {**numeric_descriptor("boc-cb11"), "quote_convention": "target_per_base"},
                       {**numeric_descriptor("rba-cb12"), "access": "reference"}]
        for definition in definitions:
            with self.subTest(definition=definition), self.assertRaises(feeds.FeedError):
                self.write_registry(definition)
                feeds.read_numeric_feed(definition["id"], raw=forbidden_request)
        with self.assertRaises(feeds.FeedError):
            feeds.read_numeric_feed("unknown-feed", raw=forbidden_request)
        with self.assertRaises(feeds.FeedError):
            feeds.read_numeric_feed("rba-fx", since="2024-02-30", raw=forbidden_request)

    def test_declared_currency_constraints_reject_wrong_dataset_and_invalid_catalog(self):
        definition = {**numeric_descriptor("ecb-cb11"), "expected_base_currency": "EUR",
                      "expected_target_currency": "USD"}
        self.assertEqual(len(feeds.parse_numeric_feed(rdf_feed(ecb_rate()), feed=definition)), 1)
        with self.assertRaises(feeds.FeedError):
            feeds.parse_numeric_feed(rdf_feed(ecb_rate(target="JPY")), feed=definition)
        for changes in ({"expected_base_currency": "CAD"}, {"expected_target_currency": "usd"},
                        {"expected_target_currency": "EUR"}, {"expected_target_currency": ["USD"]}):
            with self.subTest(changes=changes), self.assertRaises(feeds.FeedError):
                self.write_registry({**definition, **changes})
                feeds.read_numeric_feed(definition["id"], raw=forbidden_request)

    def test_numeric_empty_or_twi_only_response_is_not_fabricated(self):
        definition = numeric_descriptor("rba-cb12")
        self.assertEqual(feeds.parse_numeric_feed(rdf_feed(cb_namespace=CB12_NS), feed=definition), [])
        self.assertEqual(feeds.parse_numeric_feed(rdf_feed(rba_rate(target="XXX"), cb_namespace=CB12_NS),
                                                 feed=definition), [])


class FeedCliTests(FeedFixture):
    def setUp(self):
        super().setUp()
        self.root = Path(self.directory.name)
        self.feed["region"] = "US"
        self.numeric = {**numeric_descriptor("rba-cb12"), "region": "AU", "category": "exchange_rates"}
        self.calendar = descriptor("synthetic-calendar", data_kind="calendar_metadata", region="US", category="calendar")
        self.reference = descriptor("synthetic-reference", access="reference", region="US", category="reference")
        self.write_registry(self.feed, self.numeric, self.calendar, self.reference)
        self.profile_list = []
        results = []
        for provider, scope, definitions in (("finance-rss", "releases", [self.feed, self.calendar, self.reference]),
                                            ("rss-rates", "finance", [self.numeric])):
            probes = []
            for definition in definitions:
                args = [provider, definition["id"]] + (["--limit", "3"] if provider == "finance-rss" else [])
                probes.append({"id": definition["id"], "args": args,
                               "expectation": "metadata" if provider == "finance-rss" else "numeric"})
                results.append({"provider": provider, "probe_id": definition["id"], "args": args,
                                "status": "verified_live", "row_count": 2,
                                "non_null_values": 0 if provider == "finance-rss" else 2,
                                "first_period": "2024-01-02", "last_period": "2024-01-03",
                                "checked_at": "2024-01-04T00:00:00+00:00"})
            self.profile_list.append({"id": provider, "scope": scope, "access": "no_key", "delivery": "remote",
                                      "settings": [], "probes": probes})
        (self.root / "access_profiles.json").write_text(
            json.dumps({"schema_version": 1, "profiles": self.profile_list}), encoding="utf-8")
        self.saved_report = {"schema_version": 1, "mode": "live", "personal_credentials_used": False,
                             "results": results, "checked_at": "2024-01-04T00:00:00+00:00"}
        self.write_report()
        self.root_patch = patch.object(datahub, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def write_report(self):
        (self.root / "access_checks.json").write_text(json.dumps(self.saved_report), encoding="utf-8")

    def cli(self, args, *, payload=None, raw=None):
        out, err, calls = io.StringIO(), io.StringIO(), []

        def source(url):
            calls.append(url)
            if payload is None:
                return forbidden_request(url)
            return payload

        code = datahub.main(args, fetch=forbidden_request, raw=raw or source, out=out, err=err)
        return code, out.getvalue(), err.getvalue(), calls

    def assert_json_csv_roundtrip(self, command, payload, expected_url):
        code, output, errors, calls = self.cli(command, payload=payload)
        self.assertEqual((code, errors, calls), (0, "", [expected_url]))
        expected = json.loads(output)
        code, output, errors, calls = self.cli(["--format", "csv", *command], payload=payload)
        self.assertEqual((code, errors, calls), (0, "", [expected_url]))
        actual = []
        for row in csv.DictReader(io.StringIO(output)):
            row["metadata"] = json.loads(row["metadata"])
            row["value"] = row["value"] or None
            row["unit"] = row["unit"] or None
            actual.append(row)
        self.assertEqual(actual, expected)
        return expected

    def test_metadata_cli_json_csv_parity_with_filters_and_no_extra_requests(self):
        payload = rss2(rss_item("합성 통계 발표", guid="one", categories=("Statistics",)),
                       rss_item("off category", guid="two", published="2024-01-03", categories=("Other",)))
        rows = self.assert_json_csv_roundtrip(["finance-rss", self.feed["id"], "--category", "statistics",
                                              "--since", "2024-01-02", "--limit", "1"],
                                             payload, self.feed["feed_url"])
        self.assertEqual([row["metadata"]["title"] for row in rows], ["합성 통계 발표"])

    def test_numeric_cli_json_csv_preserves_precise_values_and_units(self):
        payload = rdf_feed(rba_rate("1.12345678901234567890", decimals="20"),
                           rba_rate("92.3456", target="JPY"), cb_namespace=CB12_NS)
        rows = self.assert_json_csv_roundtrip(["rss-rates", self.numeric["id"], "--since", "2024-01-02"],
                                             payload, self.numeric["feed_url"])
        self.assertEqual({row["unit"] for row in rows}, {"USD/AUD", "JPY/AUD"})
        self.assertIn("1.12345678901234567890", [row["value"] for row in rows])

    def test_cli_validation_and_parse_failures_never_emit_partial_rows(self):
        commands = [["finance-rss", "unknown"], ["finance-rss", self.feed["id"], "--limit", "0"],
                    ["rss-rates", self.feed["id"]], ["rss-rates", self.reference["id"]],
                    ["rss-rates", self.numeric["id"], "--since", "2024-02-30"]]
        for command in commands:
            with self.subTest(command=command):
                code, output, errors, calls = self.cli(command)
                self.assertEqual((code, output, calls), (1, "", []))
                self.assertTrue(errors)
        payload = rdf_feed(rba_rate(), rba_rate("0", target="JPY"), cb_namespace=CB12_NS)
        code, output, errors, calls = self.cli(["rss-rates", self.numeric["id"]], payload=payload)
        self.assertEqual((code, output, calls), (1, "", [self.numeric["feed_url"]]))
        self.assertNotIn("SYNTHETIC_RATE_ARTICLE", errors)
        self.assertNotIn("1.2345", errors)

    def test_cli_transport_failure_and_bad_xml_surface_safe_errors(self):
        def failure(url):
            raise datahub.DataError("Synthetic transport unavailable.")
        code, output, errors, _ = self.cli(["finance-rss", self.feed["id"]], raw=failure)
        self.assertEqual((code, output), (1, ""))
        self.assertIn("Synthetic transport unavailable", errors)
        code, output, errors, _ = self.cli(["finance-rss", self.feed["id"]],
                                           payload=b"<html>PRIVATE_PROVIDER_ERROR_BODY</html>")
        self.assertEqual((code, output), (1, ""))
        self.assertNotIn("PRIVATE_PROVIDER_ERROR_BODY", errors)

    def test_feeds_catalog_filters_without_network_and_excludes_reference_from_verified(self):
        cases = [(["--kind", "fx_rates"], {self.numeric["id"]}),
                 (["--kind", "calendar_metadata"], {self.calendar["id"]}),
                 (["--region", "au"], {self.numeric["id"]}),
                 (["--category", "STATISTICS"], {self.feed["id"]}),
                 (["--verified"], {self.feed["id"], self.numeric["id"], self.calendar["id"]})]
        for options, expected in cases:
            with self.subTest(options=options):
                code, output, errors, calls = self.cli(["feeds", *options])
                self.assertEqual((code, errors, calls), (0, "", []))
                self.assertEqual({entry["id"] for entry in json.loads(output)["feeds"]}, expected)
        code, output, errors, calls = self.cli(["--format", "csv", "feeds", "--kind", "fx_rates"])
        self.assertEqual((code, errors, calls), (0, "", []))
        row = next(csv.DictReader(io.StringIO(output)))
        self.assertEqual((row["id"], row["command"], row["verification_status"], row["checked_rows"]),
                         (self.numeric["id"], "rss-rates", "verified_live", "2"))

    def test_feeds_verification_requires_exact_args_and_keyless_report(self):
        self.saved_report["results"][-1]["args"] = ["rss-rates", self.numeric["id"], "--since", "1990-01-01"]
        self.write_report()
        code, output, errors, calls = self.cli(["feeds", "--verified"])
        self.assertEqual((code, errors, calls), (0, "", []))
        self.assertEqual({item["id"] for item in json.loads(output)["feeds"]},
                         {self.feed["id"], self.calendar["id"]})
        self.saved_report["personal_credentials_used"] = True
        self.write_report()
        code, output, errors, calls = self.cli(["feeds", "--verified"])
        self.assertEqual((code, errors, calls), (0, "", []))
        self.assertEqual(json.loads(output)["feeds"], [])


class RegistryParityTests(unittest.TestCase):
    def test_keyless_feeds_have_matching_cli_probes(self):
        root = Path(__file__).resolve().parent
        registry = json.loads((root / "financial_feeds.json").read_text(encoding="utf-8"))
        profiles = json.loads((root / "access_profiles.json").read_text(encoding="utf-8"))
        commands = [probe["args"] for profile in profiles["profiles"]
                    if profile["id"] in ("finance-rss", "rss-rates") for probe in profile["probes"]]
        expected = [["rss-rates", feed["id"]] if feed["data_kind"] == "fx_rates"
                    else ["finance-rss", feed["id"], "--limit", "3"]
                    for feed in registry["feeds"] if feed["access"] == "no_key"]
        self.assertCountEqual(commands, expected)

    def test_opml_and_catalog_csv_match_registered_active_feeds(self):
        repository = Path(feeds.__file__).resolve().parent
        document = json.loads((repository / "financial_feeds.json").read_text(encoding="utf-8"))
        registered = {item["id"]: item for item in document["feeds"]}
        self.assertEqual(len(registered), len(document["feeds"]))
        active = {item["feed_url"]: item for item in registered.values() if item["access"] == "no_key"}
        opml = ET.parse(repository / "financial_feeds.opml")
        subscriptions = opml.findall(".//outline[@xmlUrl]")
        self.assertEqual({item.get("xmlUrl") for item in subscriptions}, set(active))
        self.assertEqual(len(subscriptions), len(active))
        for item in subscriptions:
            expected = active[item.get("xmlUrl")]
            self.assertEqual((item.get("title"), item.get("htmlUrl")),
                             (expected["title"], expected["discovery_url"]))
            self.assertEqual(expected["settings"], [])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "financial_feeds.json").write_text(json.dumps(document), encoding="utf-8")
            (root / "access_profiles.json").write_text(json.dumps({"profiles": []}), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with patch.object(datahub, "ROOT", root):
                code = datahub.main(["--format", "csv", "feeds"], fetch=forbidden_request,
                                    raw=forbidden_request, out=out, err=err)
            self.assertEqual((code, err.getvalue()), (0, ""))
            rows = {item["id"]: item for item in csv.DictReader(io.StringIO(out.getvalue()))}
            self.assertEqual(set(rows), set(registered))
            for feed_id, item in registered.items():
                for field in ("title", "provider", "region", "category", "format", "data_kind",
                              "access", "feed_url", "discovery_url"):
                    self.assertEqual(rows[feed_id][field], "" if item[field] is None else str(item[field]))


if __name__ == "__main__":
    unittest.main()
