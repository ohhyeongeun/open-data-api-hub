"""WAISOD contract checks using synthetic records and no network or live keys."""
import csv
import datetime as dt
import io
import json
import os
import unittest
from decimal import Decimal
from urllib.error import HTTPError
from unittest.mock import patch

import datahub as d


AUTH = {
    "WAISOD_PRODUCT_KEY": "synthetic-product-key",
    "WAISOD_AUTHORIZATION": "Bearer synthetic.authorization.value",
}
ORIGIN = "https://oapi.waiker.ai"


def security(**updates):
    record = {
        "ticker": "TEST",
        "securityName": "Synthetic company",
        "securityNameKo": "합성 회사",
        "headQuarterCountryCode": "US",
        "exchangeCountryCode": "US",
        "isin": "US0000000000",
        "listingStatus": True,
        "foundationDt": "1980-02-03",
        "listedDt": "1991-05-06",
        "delistedDt": None,
        "exchange": "Synthetic exchange",
        "listedMarket": "Synthetic market",
    }
    return dict(record, **updates)


def price(**updates):
    record = {
        "ticker": "TEST",
        "tradeDate": "2024-03-04",
        "close": Decimal("123.00000000000000001"),
        "open": None,
        "high": Decimal("124.00000000000000002"),
        "low": Decimal("122.00000000000000003"),
        "closeAdj": Decimal("100.00000000000000009"),
        "openAdj": None,
        "highAdj": Decimal("101.5"),
        "lowAdj": Decimal("99.5"),
        "closeDivAdj": Decimal("98.00000000000000007"),
        "openDivAdj": None,
        "highDivAdj": Decimal("99.5"),
        "lowDivAdj": Decimal("97.5"),
        "volume": 9007199254740993,
    }
    return dict(record, **updates)


def financial(**updates):
    record = {
        "ticker": "TEST",
        "ledgerAccount": "SyntheticEarningsPerShare",
        "valueAccount": Decimal("7.00000000000000003"),
        "issuedDt": "2024-05-08",
        "statement": "Synthetic income statement",
        "currency": "USD",
        "filingLink": "https://example.test/synthetic-filing",
        "filingType": "Synthetic filing",
    }
    return dict(record, **updates)


def envelope(records, **updates):
    return dict({
        "code": "OK", "status": 200, "message": "SUCCESS",
        "timestamp": "2024-05-09T00:00:00Z", "data": records,
    }, **updates)


class WaisodTests(unittest.TestCase):
    def cli(self, args, payload, *, env=None):
        output, errors, calls = io.StringIO(), io.StringIO(), []

        def fetch(url, params=None, *, headers=None):
            calls.append((url, params, headers))
            return payload

        with patch.dict(os.environ, {**AUTH, **(env or {})}):
            code = d.main(args, fetch=fetch, out=output, err=errors)
        return code, output.getvalue(), errors.getvalue(), calls

    def assert_failed(self, result, *, requests=1):
        code, output, errors, calls = result
        self.assertEqual((code, output, len(calls)), (1, "", requests))
        self.assertTrue(errors)
        for secret in AUTH.values():
            self.assertNotIn(secret, errors)
        return errors

    def test_requests_use_observed_paths_and_headers_only(self):
        examples = (
            ("waisod-security", "/v1/basic/common/security/master", security()),
            ("waisod-prices", "/v1/basic/common/close-price", price()),
            ("waisod-financials", "/v1/basic/common/financial-statement", financial()),
        )
        for command, path, record in examples:
            with self.subTest(command=command):
                code, output, errors, calls = self.cli([command, "TEST"], [record])
                self.assertEqual((code, errors), (0, ""))
                self.assertEqual(len(json.loads(output)), 1)
                self.assertEqual(calls, [(ORIGIN + path, {"ticker": "TEST"}, {
                    "Waiker-Product-Key": AUTH["WAISOD_PRODUCT_KEY"],
                    "Authorization": AUTH["WAISOD_AUTHORIZATION"],
                })])
                for secret in AUTH.values():
                    self.assertNotIn(secret, calls[0][0])
                    self.assertNotIn(secret, json.dumps(calls[0][1]))
                    self.assertNotIn(secret, output)

    def test_authorization_is_not_given_an_invented_prefix(self):
        header = "synthetic.raw.jwt"
        result = self.cli(["waisod-security", "TEST"], [],
                          env={"WAISOD_AUTHORIZATION": header})
        self.assertEqual(result[0], 0)
        self.assertEqual(result[3][0][2]["Authorization"], header)

    def test_invalid_credentials_fail_before_request(self):
        invalid = (
            {"WAISOD_PRODUCT_KEY": ""},
            {"WAISOD_AUTHORIZATION": ""},
            {"WAISOD_PRODUCT_KEY": "synthetic\r\nX-Injected: value"},
            {"WAISOD_AUTHORIZATION": "synthetic\r\nX-Injected: value"},
            {"WAISOD_AUTHORIZATION": "synthetic\tvalue"},
            {"WAISOD_AUTHORIZATION": "synthetic\x7fvalue"},
            {"WAISOD_AUTHORIZATION": "합성"},
            # Exceed the application's 8192-character cap while fitting Windows' environment limit.
            {"WAISOD_AUTHORIZATION": "x" * 8193},
        )
        for env in invalid:
            with self.subTest(env_name=next(iter(env)), size=len(next(iter(env.values())))):
                self.assert_failed(self.cli(["waisod-security", "TEST"], [], env=env), requests=0)

    def test_invalid_ticker_fails_before_request(self):
        for ticker in ("", "TEST&key=secret", "TEST\nInjected", "TEST/../../auths"):
            with self.subTest(ticker=ticker):
                self.assert_failed(self.cli(["waisod-security", ticker], []), requests=0)

    def test_security_is_a_current_snapshot_and_preserves_nulls(self):
        result = self.cli(["waisod-security", "TEST"], [security()])
        self.assertEqual(result[0], 0)
        item = json.loads(result[1])[0]
        self.assertEqual(item["source"], "waisod-security")
        self.assertIsNone(item["value"])
        self.assertIsNone(item["unit"])
        self.assertNotEqual(item["period"], security()["listedDt"])
        self.assertIsNotNone(dt.datetime.fromisoformat(item["period"]).utcoffset())
        self.assertEqual(item["metadata"]["listedDt"], "1991-05-06")
        self.assertIsNone(item["metadata"]["delistedDt"])
        self.assertIs(item["metadata"]["listingStatus"], True)
        self.assertTrue(item["metadata"]["date_basis"])

    def test_price_fields_keep_precision_and_do_not_infer_currency(self):
        expected = {
            "close": "123.00000000000000001",
            "closeAdj": "100.00000000000000009",
            "closeDivAdj": "98.00000000000000007",
        }
        for field, value in expected.items():
            with self.subTest(field=field):
                result = self.cli(["waisod-prices", "TEST", "--field", field], [price()])
                self.assertEqual(result[0], 0)
                item = json.loads(result[1])[0]
                self.assertEqual((item["value"], item["period"]), (value, "2024-03-04"))
                self.assertIsNone(item["unit"])
                self.assertEqual(item["metadata"]["field"], field)
                self.assertEqual(item["metadata"]["volume"], "9007199254740993")
                self.assertIsNone(item["metadata"]["open"])
                self.assertIn("window", item["metadata"]["scope"])

    def test_null_selected_value_is_not_zero(self):
        for command, record in (("waisod-prices", price(close=None)),
                                ("waisod-financials", financial(valueAccount=None))):
            with self.subTest(command=command):
                result = self.cli([command, "TEST"], [record])
                self.assertEqual(result[0], 0)
                self.assertIsNone(json.loads(result[1])[0]["value"])

    def test_price_date_filters_are_local_and_inclusive(self):
        result = self.cli([
            "waisod-prices", "TEST", "--start", "2024-03-04", "--end", "2024-03-05",
        ], [price(tradeDate="2024-03-06"), price(tradeDate="2024-03-05"),
            price(tradeDate="2024-03-03"), price(tradeDate="2024-03-04")])
        self.assertEqual(result[0], 0)
        items = json.loads(result[1])
        self.assertEqual([item["period"] for item in items], ["2024-03-04", "2024-03-05"])
        self.assertEqual(result[3][0][1], {"ticker": "TEST"})
        self.assertEqual(items[0]["metadata"]["local_filter_start"], "2024-03-04")
        self.assertEqual(items[0]["metadata"]["local_filter_end"], "2024-03-05")

    def test_invalid_local_ranges_make_no_request(self):
        for options in (
            ["--start", "2024-03-04"],
            ["--end", "2024-03-04"],
            ["--start", "2024-03-05", "--end", "2024-03-04"],
            ["--start", "2024-02-30", "--end", "2024-03-04"],
        ):
            with self.subTest(options=options):
                self.assert_failed(self.cli(["waisod-prices", "TEST", *options], []), requests=0)

    def test_financials_preserve_issue_date_and_avoid_currency_as_account_unit(self):
        result = self.cli(["waisod-financials", "TEST"], [financial()])
        self.assertEqual(result[0], 0)
        item = json.loads(result[1])[0]
        self.assertEqual((item["period"], item["value"]), ("2024-05-08", "7.00000000000000003"))
        self.assertIsNone(item["unit"])
        self.assertEqual(item["metadata"]["currency"], "USD")
        self.assertEqual(item["metadata"]["ledgerAccount"], "SyntheticEarningsPerShare")
        self.assertIn("issuedDt", item["metadata"]["date_basis"])
        self.assertIn("not a fiscal period", item["metadata"]["date_basis"])

    def test_direct_arrays_and_complete_success_envelopes(self):
        for page in (0, 1):
            payload = envelope([price()], page=page, size=100, totalPage=1, totalCount=1)
            with self.subTest(page=page):
                result = self.cli(["waisod-prices", "TEST"], payload)
                self.assertEqual(result[0], 0)
                self.assertEqual(len(json.loads(result[1])), 1)
                self.assertEqual(len(result[3]), 1)
        for command in ("waisod-security", "waisod-prices", "waisod-financials"):
            for payload in ([], envelope([])):
                with self.subTest(command=command, wrapped=isinstance(payload, dict)):
                    result = self.cli([command, "TEST"], payload)
                    self.assertEqual(result[:2], (0, "[]\n"))

    def test_error_envelopes_and_malformed_rows_have_no_partial_output(self):
        payloads = (
            envelope([price()], code="DENIED", message=AUTH["WAISOD_AUTHORIZATION"]),
            envelope([price()], status=401),
            envelope([price()], message="FAIL"),
            {"data": [price()]},
            envelope({"items": [price()]}),
            [price(), None],
            [price(), {"ticker": "TEST"}],
            envelope([price()], nextPage="https://untrusted.example.test/"),
        )
        for index, payload in enumerate(payloads):
            with self.subTest(case=index):
                self.assert_failed(self.cli(["waisod-prices", "TEST"], payload))

    def test_incomplete_or_invalid_pagination_does_not_guess_next_requests(self):
        cases = (
            {"page": 0, "size": 1, "totalPage": 2, "totalCount": 2},
            {"page": 0, "size": 100, "totalPage": 1, "totalCount": 2},
            {"page": 2, "size": 100, "totalPage": 1, "totalCount": 1},
            {"page": 0, "size": 0, "totalPage": 1, "totalCount": 1},
            {"page": False, "size": 100, "totalPage": 1, "totalCount": 1},
            {"totalPage": 1},
        )
        for paging in cases:
            with self.subTest(paging=paging):
                self.assert_failed(self.cli(["waisod-prices", "TEST"], envelope([price()], **paging)))

    def test_wrong_ticker_never_becomes_a_requested_series(self):
        for command, record in (
            ("waisod-security", security(ticker="OTHER")),
            ("waisod-prices", price(ticker="OTHER")),
            ("waisod-financials", financial(ticker="OTHER")),
        ):
            with self.subTest(command=command):
                self.assert_failed(self.cli([command, "TEST"], [record]))

    def test_duplicate_or_invalid_prices_are_not_hidden_by_local_filters(self):
        options = ["waisod-prices", "TEST", "--start", "2024-03-04", "--end", "2024-03-04"]
        cases = (
            [price(), price(close="999")],
            [price(), price(ticker="OTHER", tradeDate="2024-03-05")],
            [price(), price(tradeDate="2024-03-05", close="invalid")],
        )
        for index, records in enumerate(cases):
            with self.subTest(case=index):
                self.assert_failed(self.cli(options, records))

    def test_undeclared_record_fields_are_not_exported(self):
        for command, record in (
            ("waisod-security", security()),
            ("waisod-prices", price()),
            ("waisod-financials", financial()),
        ):
            with self.subTest(command=command):
                payload = [dict(record, internalSecret=AUTH["WAISOD_PRODUCT_KEY"],
                                rawRequest={"Authorization": AUTH["WAISOD_AUTHORIZATION"]})]
                result = self.cli([command, "TEST"], payload)
                self.assertEqual(result[0], 0)
                for value in ("internalSecret", "rawRequest", *AUTH.values()):
                    self.assertNotIn(value, result[1])

    def test_malformed_dates_and_nonfinite_values_are_rejected(self):
        examples = (
            ("waisod-prices", price(tradeDate="2024-02-30")),
            ("waisod-prices", price(close=Decimal("NaN"))),
            ("waisod-prices", price(close=Decimal("Infinity"))),
            ("waisod-prices", price(volume="unknown")),
            ("waisod-financials", financial(issuedDt="2024-13-04")),
            ("waisod-financials", financial(valueAccount="unavailable")),
        )
        for command, record in examples:
            with self.subTest(command=command, record=record):
                self.assert_failed(self.cli([command, "TEST"], [record]))

    def test_json_and_csv_keep_exact_numbers_and_metadata(self):
        for command, record in (("waisod-prices", price()), ("waisod-financials", financial())):
            with self.subTest(command=command):
                json_result = self.cli([command, "TEST"], [record])
                csv_result = self.cli(["--format", "csv", command, "TEST"], [record])
                self.assertEqual((json_result[0], csv_result[0]), (0, 0))
                json_row = json.loads(json_result[1])[0]
                csv_row = next(csv.DictReader(io.StringIO(csv_result[1])))
                self.assertEqual(csv_row["value"], json_row["value"])
                self.assertEqual(csv_row["unit"], "")
                self.assertEqual(csv_row["period"], json_row["period"])
                self.assertEqual(json.loads(csv_row["metadata"]), json_row["metadata"])

    def test_transport_failure_masks_url_reason_and_credentials(self):
        output, errors = io.StringIO(), io.StringIO()
        failure = HTTPError(
            ORIGIN + "/?secret=" + AUTH["WAISOD_PRODUCT_KEY"], 401,
            AUTH["WAISOD_AUTHORIZATION"], {}, None,
        )
        with patch.dict(os.environ, AUTH), patch.object(d, "build_opener") as opener:
            opener.return_value.open.side_effect = failure
            code = d.main(["waisod-security", "TEST"], out=output, err=errors)
        self.assertEqual((code, output.getvalue()), (1, ""))
        self.assertIn("401", errors.getvalue())
        self.assertNotIn(ORIGIN, errors.getvalue())
        for secret in AUTH.values():
            self.assertNotIn(secret, errors.getvalue())
        self.assertEqual(opener.return_value.open.call_count, 1)
        self.assertIsInstance(opener.call_args.args[0], d.NoRedirect)


if __name__ == "__main__":
    unittest.main()
