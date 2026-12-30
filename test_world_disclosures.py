"""Offline tests for public DART, OpenDART routing and global registers."""
import datetime as dt
import io
import json
import os
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

import datahub


class PublicDataTests(unittest.TestCase):
    def setUp(self):
        self.fetch, self.raw = Mock(), Mock()
        env = patch.dict(os.environ, {"DART_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)

    def cli(self, command, failed=False):
        output, err = io.StringIO(), io.StringIO()
        status = datahub.main(command.split(), fetch=self.fetch, raw=self.raw, out=output, err=err)
        self.assertEqual(bool(status), failed, err.getvalue())
        if failed:
            self.assertEqual(output.getvalue(), "")
            return err.getvalue()
        return output.getvalue() if "--format rss" in command else json.loads(output.getvalue())

    @staticmethod
    def page(code):
        date = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y.%m.%d")
        return f"""<tbody id="tbody"><tr><td><a href="javascript:openCorpInfoNew('{code}', 'win')">A</a></td>
        <td><a href="/dsaf001/main.do?rcpNo=20261101000111">Test &amp; Notice</a></td>
        <td>{date}</td></tr></tbody>""".encode()

    def test_public_with_company_validation(self):
        self.raw.return_value = self.page("00160144")
        rows = self.cli("kr-disclosures 00160144")
        self.assertEqual(rows[0]["metadata"]["via"], "dart-public")
        self.assertEqual(rows[0]["metadata"]["title"], "Test & Notice")
        self.assertEqual(self.raw.call_args.args[1]["textCrpCik"], "00160144")
        self.fetch.assert_not_called()
        self.raw.return_value = self.page("00160145")
        self.cli("kr-disclosures 00160144", True)

    def test_empty_and_unrecognized_are_different(self):
        self.raw.return_value = '<tbody id="tbody"><tr>조회 결과가 없습니다.</tr></tbody>'.encode()
        self.assertEqual(self.cli("kr-disclosures 00160144"), [])
        self.raw.return_value = b"<html>Service unavailable</html>"
        self.cli("kr-disclosures 00160144", True)

    @patch("institutions.time.sleep")
    @patch("institutions.getpass.getpass", return_value="x"*40)
    def test_api_batch_prompts_once(self, prompt, sleep):
        self.fetch.return_value = {"status": "013"}
        rows = self.cli("kr-disclosures non-rss --prompt-key --days 365")
        self.assertEqual(len(rows), 27)
        self.assertEqual(len({r["series"] for r in rows}), 27)
        self.assertTrue(all(r["metadata"]["status"] == "empty" for r in rows))
        self.assertNotIn("x"*40, str(rows))
        prompt.assert_called_once()
        self.assertEqual(self.fetch.call_count, 27)
        self.raw.assert_not_called()

    @patch("institutions.time.sleep")
    def test_authenticated_batch_preserves_company_and_never_uses_search(self, sleep):
        os.environ["DART_API_KEY"] = "a"*40
        def api(url, args):
            self.assertEqual(url, "https://opendart.fss.or.kr/api/list.json")
            self.assertEqual(args["page_count"], 3)
            self.assertEqual(args["crtfc_key"], "a"*40)
            return {"status":"000", "list":[dict(corp_code=args["corp_code"],
                    report_nm="Example", rcept_no="20261101000001", rcept_dt="20261101")]}
        self.fetch.side_effect = api
        rows = self.cli("kr-disclosures non-rss --days 365 --limit 3")
        codes = {x["metadata"]["corp_code"] for x in rows}
        self.assertEqual(len(codes), 27)
        self.assertTrue({"00307897", "00332565"} <= codes)
        self.assertTrue(all(x["metadata"]["via"] == "opendart" for x in rows))
        self.raw.assert_not_called()

    def test_auth_rejection_does_not_silently_switch_to_public(self):
        os.environ["DART_API_KEY"] = "z"*40
        self.fetch.return_value = {"status": "010", "message": "z"*40}
        msg = self.cli("kr-disclosures non-rss", True)
        self.assertNotIn("z"*40, msg)
        self.fetch.assert_called_once()
        self.raw.assert_not_called()

    def test_rss_xml(self):
        self.raw.return_value = self.page("00160144")
        feed = ET.fromstring(self.cli("--format rss kr-disclosures 00160144"))
        self.assertIn("Test & Notice", feed.findtext("channel/item/title"))
        self.assertEqual(len(feed.findall("channel/item")), 1)
        self.cli("--format rss co-supervised", True)
        self.fetch.assert_not_called()

    def test_empty_not_exported(self):
        self.assertEqual(ET.fromstring(datahub.disclosure_rss(
            [{"metadata": {"status": "empty"}}])).findall("channel/item"), [])

    def test_fr_no_query_parameters(self):
        self.fetch.return_value = {"results": [], "total_results": 0}
        self.cli("financial-register FR nonlife")
        self.assertEqual(self.fetch.call_args.args[1]["activite_principale"], "65.12Z")
        self.fetch.return_value = {"page": {"totalElements": 0}}
        self.cli("financial-register NO broker --page 2")
        self.assertEqual(self.fetch.call_args.args[1], {"naeringskode":"66.120", "size":20, "page":1})

    def test_brokers_roc_date(self):
        self.fetch.return_value = [{"出表日期":"1151230", "證券代號":"0010",
                                    "實收資本額（仟元）":"123", "券商(證券IB)簡稱":"Test"}]
        row = self.cli("tw-brokers")[0]
        self.assertEqual((row["period"], row["value"], row["unit"]), ("2026-12-30", "123", "TWD_thousands"))

    def test_supervised(self):
        self.fetch.return_value = [dict(tipo_entidad="1", cod_entidad="01", razon_social="Test", email="private")]
        row = self.cli("co-supervised --limit 5 --page 2")[0]
        self.assertEqual(self.fetch.call_args.args[1]["$offset"], 5)
        self.assertNotIn("private", str(row))
        self.assertEqual(row["series"], "1-01")

    def test_invalid_options(self):
        for command in ("kr-disclosures non-rss --via rss", "kr-disclosures non-rss --days 0",
                        "financial-register FR asset --limit 26", "kr-disclosures non-rss --via api"):
            self.cli(command, True)
        self.raw.assert_not_called()
        self.fetch.assert_not_called()
