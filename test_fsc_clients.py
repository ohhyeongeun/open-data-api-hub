"""Offline unit tests for fdic-bankfind, bundesbank-sdmx, and bnm-open-api."""
import csv
import io
import json
import unittest
import datahub


class FscClientTests(unittest.TestCase):
    def cli(self, args, *, payload=None, raw_bytes=None):
        out, err, calls = io.StringIO(), io.StringIO(), []

        def fetch(url, params=None, *, headers=None):
            calls.append(("json", url, params, headers))
            return payload(len(calls)) if callable(payload) else payload

        def raw(url, params=None, *, headers=None):
            calls.append(("raw", url, params, headers))
            return raw_bytes(len(calls)) if callable(raw_bytes) else raw_bytes

        code = datahub.main(args, fetch=fetch, raw=raw, out=out, err=err)
        return code, out.getvalue(), err.getvalue(), calls

    def test_fdic_institutions_json_and_date_normalization(self):
        sample = {
            "data": [
                {
                    "data": {
                        "CERT": 628,
                        "NAME": "JPMorgan Chase Bank, National Association",
                        "CITY": "Columbus",
                        "STALP": "OH",
                        "ASSET": 4174631000,
                        "DEP": 2901316000,
                        "REPDTE": "09/30/2026",
                        "ACTIVE": 1,
                    }
                }
            ]
        }
        code, out, err, calls = self.cli(["fdic-bankfind", "institutions", "--state", "oh", "--limit", "1"], payload=sample)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls[0][2]["filters"], "ACTIVE:1 AND STALP:OH")
        rows = json.loads(out)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "fdic-bankfind")
        self.assertEqual(rows[0]["series"], "CERT:628:ASSET")
        self.assertEqual(rows[0]["period"], "2026-09-30")
        self.assertEqual(rows[0]["value"], "4174631000")
        self.assertEqual(rows[0]["unit"], "USD_thousands")

    def test_fdic_financials_requires_cert_and_formats_metric(self):
        code, _, err, calls = self.cli(["fdic-bankfind", "financials"], payload={})
        self.assertEqual((code, calls), (1, []))
        self.assertIn("--cert", err)

        sample = {
            "data": [
                {
                    "data": {
                        "CERT": 3510,
                        "REPDTE": "20260930",
                        "ASSET": 2657391000,
                        "DEP": 2127248000,
                        "NETINC": 21670000,
                        "ROA": 1.09,
                        "ROE": 11.97,
                    }
                }
            ]
        }
        code, out, err, _ = self.cli(
            ["--format", "csv", "fdic-bankfind", "financials", "--cert", "3510", "--metric", "ROE", "--limit", "1"],
            payload=sample,
        )
        self.assertEqual((code, err), (0, ""))
        parsed = next(csv.DictReader(io.StringIO(out)))
        self.assertEqual((parsed["series"], parsed["period"], parsed["value"], parsed["unit"]),
                         ("CERT:3510:ROE", "2026-09-30", "11.97", "%"))

    def test_bundesbank_sdmx_parses_bom_semicolon_csv_and_missing_dot(self):
        csv_body = (
            "\ufeffDATAFLOW;TIME_PERIOD;OBS_VALUE;BBK_ID;BBK_UNIT;BBK_TITLE;OBS_STATUS\r\n"
            "BBK:BBSSY(1.0);2026-12-15;3.10;BBSSY.D.REN.EUR.A630.000000WT1010.A;PROZENT;10Y Bund;\r\n"
            "BBK:BBSSY(1.0);2026-12-20;.;BBSSY.D.REN.EUR.A630.000000WT1010.A;PROZENT;10Y Bund;K\r\n"
        ).encode("utf-8")
        code, out, err, calls = self.cli(
            ["bundesbank-sdmx", "BBSSY", "D.REN.EUR.A630.000000WT1010.A", "2026-12-15", "2026-12-20"],
            raw_bytes=csv_body,
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls[0][0], "raw")
        self.assertEqual(calls[0][2]["format"], "sdmx_csv")
        rows = json.loads(out)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["period"], rows[0]["value"], rows[0]["unit"]), ("2026-12-15", "3.10", "%"))
        self.assertEqual((rows[1]["period"], rows[1]["value"]), ("2026-12-20", None))

    def test_bundesbank_sdmx_rejects_bad_dates_before_fetch(self):
        code, _, _, calls = self.cli(
            ["bundesbank-sdmx", "BBSSY", "D.REN.EUR.A630.000000WT1010.A", "2026-12-20", "2026-12-15"],
            raw_bytes=b"",
        )
        self.assertEqual((code, calls), (1, []))

    def test_bnm_opr_handles_single_and_year_list(self):
        single = {"data": {"year": 2026, "date": "2026-11-05", "change_in_opr": 0, "new_opr_level": 2.75}}
        code, out, err, calls = self.cli(["bnm-open-api", "opr"], payload=single)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls[0][3]["Accept"], "application/vnd.BNM.API.v1+json")
        rows = json.loads(out)
        self.assertEqual((rows[0]["series"], rows[0]["period"], rows[0]["value"], rows[0]["unit"]),
                         ("OPR", "2026-11-05", "2.75", "%"))

        yearly = {"data": [
            {"year": 2026, "date": "2026-01-22", "change_in_opr": 0, "new_opr_level": 2.75},
            {"year": 2026, "date": "2026-11-05", "change_in_opr": 0, "new_opr_level": 2.75},
        ]}
        code, out, err, calls = self.cli(["bnm-open-api", "opr", "--year", "2026"], payload=yearly)
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(calls[0][1].endswith("/opr/year/2026"))
        self.assertEqual(len(json.loads(out)), 2)

    def test_bnm_fx_preserves_unit_and_session(self):
        sample = {
            "data": {
                "currency_code": "JPY",
                "unit": 100,
                "rate": {"date": "2026-12-29", "buying_rate": 2.5566, "selling_rate": 2.6001, "middle_rate": 2.5784},
            },
            "meta": {"session": "1200"},
        }
        code, out, err, calls = self.cli(["bnm-open-api", "fx", "--currency", "jpy"], payload=sample)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls[0][2], {"session": "1200"})
        rows = json.loads(out)
        self.assertEqual((rows[0]["series"], rows[0]["value"], rows[0]["unit"]),
                         ("MYR/JPY", "2.5784", "MYR per 100 JPY"))


if __name__ == "__main__":
    unittest.main()
