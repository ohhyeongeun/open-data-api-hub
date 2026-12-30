"""Offline fixtures and registry integrity checks for institution commands."""
import io
import json
import os
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

import datahub
import institutions


class InstitutionTests(unittest.TestCase):
    def invoke(self, command, response=None, *, fail=False, raw=None):
        self.fetch = Mock(return_value=response)
        output, err = io.StringIO(), io.StringIO()
        code = datahub.main(command.split(), fetch=self.fetch, raw=raw, out=output, err=err)
        self.assertEqual(code == 0, not fail, err.getvalue())
        if fail:
            self.assertEqual(output.getvalue(), "")
            return err.getvalue()
        return json.loads(output.getvalue())

    def test_directory(self):
        rows = self.invoke("institutions")
        self.fetch.assert_not_called()
        self.assertEqual(len(rows), len({r["series"].casefold() for r in rows}))
        self.assertTrue(all(r["metadata"]["url"].startswith("https://") for r in rows))
        self.assertEqual(len(self.invoke("institutions --market KR --search 삼성증권")), 1)
        self.assertTrue(self.invoke("institutions --market AU --sector mutual"))

    def test_dart(self):
        xml = """<rss version="2.0"><channel><title>DART : (유가)삼성증권의 공시</title>
        <item><title>공시</title><link>https://dart.fss.or.kr/example</link>
        <pubDate>Tue, 02 Jan 2024 10:30:00 +0900</pubDate></item></channel></rss>"""
        raw = Mock(return_value=xml.encode())
        result = self.invoke("kr-disclosures dart-00104856", raw=raw)
        self.assertEqual(result[0]["metadata"]["corp_code"], "00104856")
        raw.assert_called_once_with("https://dart.fss.or.kr/api/companyRSS.xml?crpCd=00104856")
        self.invoke("kr-disclosures 00104856", raw=lambda _: xml.replace("삼성증권", "다른회사").encode(), fail=True)

    def test_fixed_endpoints_and_bounds(self):
        for cmd in ("au-products https://example.com", "kr-disclosures 1234", "sec-edgar-api ../x",
                    "au-products teachers-mutual-bank --page 0", "co-fogacoop --limit 999",
                    "gleif-search A", "kr-fsc-sector life 202613"):
            self.invoke(cmd, fail=True)
            self.fetch.assert_not_called()

    @patch.dict(os.environ, {"SEC_USER_AGENT": "Example test@example.invalid"})
    def test_sec_and_length_mismatch(self):
        recent = dict(accessionNumber=["0000000001-24-000001"], filingDate=["2024-03-30"], form=["10-K"])
        data = dict(cik="0000000001", name="Example", filings=dict(recent=recent))
        self.assertEqual(self.invoke("sec-edgar-api 1", data)[0]["metadata"]["form"], "10-K")
        recent["form"] = []
        self.invoke("sec-edgar-api 1", data, fail=True)

    def test_products(self):
        product = dict(productId="ABC", name="Term deposit", lastUpdated="2024-02-01T01:00:00Z",
                       productCategory="TERM_DEPOSITS")
        rows = self.invoke("au-products teachers-mutual-bank", dict(data=dict(products=[product]),
                                                                   meta=dict(totalPages=2)))
        self.assertEqual(self.fetch.call_args.kwargs["headers"]["x-v"], "5")
        self.assertEqual(rows[0]["metadata"]["pages"], 2)

    def test_coop(self):
        data = [dict(nit="01", razonsocial="Coop", fechainscripcion="2020-11-01T00:00:00", telefono="123")]
        self.assertNotIn("telefono", str(self.invoke("co-fogacoop", data)))

    def test_lei(self):
        entity = dict(legalName=dict(name="Example"), legalAddress=dict(country="KR"), status="ACTIVE")
        data = dict(meta=dict(goldenCopy=dict(publishDate="2026-01-01")), data=[
            dict(id="LEI", attributes=dict(entity=entity, registration=dict(status="LAPSED")))])
        row = self.invoke("gleif-search Example --country kr", data)[0]
        self.assertEqual(row["metadata"]["registration"], "LAPSED")

    def test_eps(self):
        x = {"年度":"115", "季別":"3", "公司代號":"012", "公司名稱":"Example",
             "基本每股盈餘（元）":"-0.32", "出表日期":"1151230"}
        r = self.invoke("tw-financials broker", [x])[0]
        self.assertEqual((r["period"], r["value"]), ("2026-Q3", "-0.32"))

    @patch.dict(os.environ, {"DATA_GO_KR_KEY": "synthetic_token"})
    def test_all_fsc_sectors(self):
        item = dict(fncoCd="0001", fncoNm="금융회사", basYm="202609", xcsmCnt=5)
        response = dict(header=dict(resultCode="00"), body=dict(items=dict(item=item), totalCount=1))
        for sector, spec in institutions.fsc_catalog().items():
            rows = self.invoke("kr-fsc-sector "+sector+" 202609", dict(response=response))
            self.assertEqual(self.fetch.call_args.args[0], spec["endpoint"])
            self.assertEqual(rows[0]["metadata"]["fields"]["xcsmCnt"], "5")
            self.assertNotIn("synthetic_token", str(rows))
        response["header"]["resultCode"] = "99"
        self.assertNotIn("synthetic_token", self.invoke("kr-fsc-sector life 202609", dict(response=response), fail=True))

    def test_optional_subscriptions(self):
        urls = {x["url"] for x in institutions.directory()["companies"] if x.get("rss_status") == "verified_live"}
        tree = ET.parse(datahub.ROOT / "dart_companies.opml")
        self.assertEqual(urls, {x.attrib["xmlUrl"] for x in tree.findall(".//outline[@xmlUrl]")})
