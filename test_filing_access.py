"""No live credentials, network calls or sleeps."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

import datahub as hub


class FilingAccessTests(unittest.TestCase):
    def run_cli(self, *args, fail=False):
        out, err = io.StringIO(), io.StringIO()
        code = hub.main(list(args), fetch=self.fetch, raw=self.raw, out=out, err=err)
        self.assertEqual(code != 0, fail, err.getvalue())
        if fail:
            self.assertEqual(out.getvalue(), "")
            return err.getvalue()
        return json.loads(out.getvalue())

    def setUp(self):
        self.fetch = Mock()
        self.raw = Mock()
        patcher = patch.dict(os.environ, {"DART_API_KEY": "", "SEC_USER_AGENT": ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch("institutions.time.sleep")
    def test_connection_retry_only(self, sleep):
        xml = '<rss version="2.0"><channel><title>삼성증권의 공시</title></channel></rss>'.encode()
        self.raw.side_effect = [hub.ProviderConnectionError(), xml]
        self.assertEqual(self.run_cli("kr-disclosures", "00104856"), [])
        sleep.assert_called_once_with(3)
        self.raw.reset_mock()
        self.raw.side_effect = hub.DataError("HTTP 429")
        self.run_cli("kr-disclosures", "00104856", fail=True)
        self.assertEqual(self.raw.call_count, 1)
        self.fetch.assert_not_called()

    def test_dart_fallback(self):
        os.environ["DART_API_KEY"] = "A"*40
        self.raw.side_effect = hub.ProviderConnectionError()
        self.fetch.return_value = {"status": "000", "list": [
            dict(corp_code="00104856", rcept_dt="20261201", report_nm="공시", rcept_no="20261201000001")]}
        r = self.run_cli("kr-disclosures", "00104856")[0]
        self.assertEqual((r["period"], r["metadata"]["via"]), ("2026-12-01", "opendart"))
        self.assertEqual(self.fetch.call_args.args[1]["corp_code"], "00104856")
        self.assertNotIn("A"*40, str(r))
        self.fetch.return_value = {"status": "013"}
        self.assertEqual(self.run_cli("kr-disclosures", "00104856", "--via", "api"), [])
        self.fetch.return_value = {"status": "020", "message": "A"*40}
        message = self.run_cli("kr-disclosures", "00104856", "--via", "api", fail=True)
        self.assertNotIn("A"*40, message)
        self.assertIn("quota", message)

    def test_dart_mismatch_fails_closed(self):
        os.environ["DART_API_KEY"] = "A"*40
        self.raw.return_value = '<rss><channel><title>다른 회사의 공시</title></channel></rss>'.encode()
        self.run_cli("kr-disclosures", "00104856", fail=True)
        self.fetch.assert_not_called()

    def test_unsupported_channel_and_local_dart(self):
        self.raw.return_value = '<rss><channel><title>RSS 알람이 제공되지 않습니다.</title></channel></rss>'.encode()
        msg = self.run_cli("kr-disclosures", "00104856", "--via", "rss", fail=True)
        self.assertIn("not provided", msg)
        data = {"status": "000", "list": [
            dict(corp_code="00104856", rcept_dt="20261201", report_nm="공시", rcept_no="20261201000001")]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"list.json"
            path.write_text(json.dumps(data), encoding="utf8")
            result = self.run_cli("kr-disclosures", "00104856", "--input", str(path))
            self.assertEqual(result[0]["metadata"]["via"], "file")
            self.run_cli("kr-disclosures", "00104857", "--input", str(path), fail=True)
        self.fetch.assert_not_called()

    def test_sec_bulk_and_file(self):
        data = dict(cik="0000000001", name="Test", filings=dict(recent=dict(
            accessionNumber=["0000000001-26-000001"], filingDate=["2026-02-01"], form=["10-K"])))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/"company.json").write_text(json.dumps(data), encoding="utf-8")
            with zipfile.ZipFile(base/"submissions.zip", "w") as z:
                z.writestr("CIK0000000001.json", json.dumps(data))
            for file in ("company.json", "submissions.zip"):
                path = str(base/file)
                row = self.run_cli("sec-edgar-api", "1", "--input", path)[0]
                self.assertEqual(row["metadata"]["via"], "file")
                self.run_cli("sec-edgar-api", "2", "--input", path, fail=True)
            self.fetch.assert_not_called()

    def test_sec_denied(self):
        self.run_cli("sec-edgar-api", "SCHW", fail=True)
        self.fetch.assert_not_called()
        os.environ["SEC_USER_AGENT"] = "Example test@example.invalid"
        self.fetch.side_effect = hub.DataError("HTTP 403")
        message = self.run_cli("sec-edgar-api", "SCHW", fail=True)
        self.assertEqual(self.fetch.call_count, 1)
        self.assertNotIn("test@example.invalid", message)
        self.assertIn("403", message)

    @patch("institutions.getpass.getpass", return_value="test@example.invalid")
    @patch("institutions.time.sleep")
    def test_sec_interactive_retry(self, sleep, prompt):
        self.fetch.side_effect = [hub.ProviderConnectionError(), hub.DataError("HTTP 429")]
        msg = self.run_cli("sec-edgar-api", "CB", "--prompt-contact", fail=True)
        self.assertIn("429", msg)
        self.assertNotIn("test@example.invalid", msg)
        self.assertEqual(self.fetch.call_count, 2)
        sleep.assert_called_once_with(3)
        prompt.assert_called_once()

    def test_register_minimal_fields(self):
        self.fetch.return_value = [dict(OrganisationId="A", OrganisationName="First",
                                       CreatedOn="2026-01-01T12:00:00Z", Status="Active", AddressLine1="unused")]
        for region in ("AE", "GB", "BR"):
            result = self.run_cli("open-finance", region, "--search", "FIRST")
            self.assertEqual(result[0]["series"], "A")
            self.assertNotIn("unused", str(result))
            self.assertEqual(self.run_cli("open-finance", region, "--search", "Other"), [])

    def test_deposit_filter(self):
        self.fetch.return_value = dict(status=200, results=[dict(codigoEntidad=7, descripcionEntidad="Bank",
            fechaInformacion="2026-10-01", nombreCompleto="Term", tasaEfectivaAnualMinima=0)])
        self.assertEqual(self.run_cli("ar-deposits", "--bank", "7")[0]["value"], "0")
        self.assertEqual(self.run_cli("ar-deposits", "--bank", "8"), [])

    @patch("datahub.build_opener")
    def test_response_limits_are_endpoint_specific(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = b"{}"
        for url, mb in (("https://data.sec.gov/submissions/CIK0000019617.json", 16),
                        ("https://data.sec.gov.example.org/submissions/CIK0000019617.json", 4),
                        ("https://data.sec.gov/other", 4),
                        ("https://data.directory.openbankingbrasil.org.br/participants", 8)):
            hub.get_bytes(url)
            response.read.assert_called_with(mb * 1024 * 1024 + 1)

    def test_fdic(self):
        record = dict(RESTYPE="FAILURE", FAILDATE="11/27/2026", CERT=123, NAME="Example")
        self.fetch.return_value = dict(data=[dict(data=record)])
        self.assertEqual(self.run_cli("fdic-failures")[0]["period"], "2026-11-27")
        record["RESTYPE"] = "OTHER"
        self.run_cli("fdic-failures", fail=True)
