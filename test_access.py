"""Offline tests for credential-free access checks and saved catalog evidence."""
import copy
import csv
import datetime as dt
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import check_access as checks
import datahub


CHECKED_AT = "2024-03-04T05:06:07+00:00"


def profile(provider="boc", *, scope="finance", access="no_key", delivery="remote",
            settings=(), probes=None):
    return {"id": provider, "scope": scope, "access": access, "delivery": delivery,
            "settings": list(settings), "probes": probes if probes is not None else [
                {"id": provider + "-synthetic", "args": [provider, "SYNTHETIC"],
                 "description": "Offline synthetic example",
                 "expectation": "metadata" if scope == "news" else "numeric"}]}


def observation(value="824.938462501", *, period="2024-01-02", metadata=None):
    return {"source": "synthetic_source", "series": "SYNTHETIC_SERIES", "period": period,
            "value": value, "unit": None,
            "metadata": {"label": "SYNTHETIC_METADATA_DO_NOT_STORE"} if metadata is None else metadata}


def evidence(item, index=0, status="verified_live"):
    probe = item["probes"][index]
    return {"provider": item["id"], "probe_id": probe["id"], "args": list(probe["args"]),
            "status": status, "row_count": 1, "non_null_values": 1,
            "first_period": "2024-01-02", "last_period": "2024-01-02", "checked_at": CHECKED_AT}


def report(results):
    return {"schema_version": 1, "mode": "live", "checked_at": CHECKED_AT,
            "timezone": "UTC", "scope": "all", "personal_credentials_used": False,
            "results": results}


def forbidden_request(*args, **kwargs):
    raise AssertionError("This offline test must not start a request or subprocess.")


class AccessCheckTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.profiles_path = self.root / "access_profiles.json"
        self.snapshot_path = self.root / "access_checks.json"
        self.profiles = [
            profile(),
            profile("waedge-news", scope="news"),
            profile("azure-gpu", scope="compute"),
            profile("fred", access="personal_setup", settings=["FRED_API_KEY"]),
            profile("waisod-prices", access="personal_setup",
                    settings=["WAISOD_PRODUCT_KEY", "WAISOD_AUTHORIZATION"], probes=[]),
            profile("sovereign-events", delivery="local"),
        ]
        self.write_profiles()

    def write_profiles(self):
        self.profiles_path.write_text(json.dumps({"schema_version": 1, "profiles": self.profiles}),
                                      encoding="utf-8")

    def write_snapshot(self, payload):
        self.snapshot_path.write_text(json.dumps(payload), encoding="utf-8")

    def cli(self, argv=(), run_command=forbidden_request):
        out, err = io.StringIO(), io.StringIO()
        code = checks.main(list(argv), profiles_path=self.profiles_path,
                           snapshot_path=self.snapshot_path, run_command=run_command,
                           out=out, err=err)
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def live_response(self, stdout, *, returncode=0, stderr=""):
        def run(command, **kwargs):
            return subprocess.CompletedProcess(command, returncode, stdout, stderr)
        code, payload, errors = self.cli(["--live", "--provider", "boc"], run)
        self.assertEqual(code, 0, errors)
        return payload["results"][0], payload

    def test_repository_profiles_cover_all_implemented_handlers(self):
        current = checks.read_profiles()
        self.assertEqual({item["id"] for item in current}, set(datahub.HANDLERS))
        for item in current:
            for probe in item["probes"]:
                if item["delivery"] == "local":
                    continue
                expected = "metadata" if item["scope"] in ("news", "releases") else "numeric"
                self.assertEqual(probe["expectation"], expected)

    def test_default_reads_finance_snapshot_without_requests(self):
        saved = report([evidence(item) for item in self.profiles if item["probes"]])
        self.write_snapshot(saved)
        code, payload, errors = self.cli()
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(payload["mode"], "snapshot")
        self.assertEqual(payload["checked_at"], CHECKED_AT)
        self.assertIs(payload["personal_credentials_used"], False)
        results = {item["provider"]: item for item in payload["results"]}
        self.assertEqual(set(results), {"boc", "fred", "waisod-prices", "sovereign-events"})
        self.assertEqual(results["boc"]["status"], "verified_live")
        # Saved or forged success cannot turn a configured/local source into a keyless remote API.
        self.assertEqual(results["fred"]["status"], "requires_setup")
        self.assertEqual(results["sovereign-events"]["status"], "local_only")
        self.assertIsNone(results["sovereign-events"]["checked_at"])

    def test_missing_snapshot_remains_not_tested_without_requests(self):
        code, payload, errors = self.cli(["--provider", "boc"])
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(payload["results"][0]["status"], "not_tested")
        self.assertIsNone(payload["checked_at"])
        self.assertIn("notice", payload)

    def test_snapshot_matches_exact_probe_arguments(self):
        prior = evidence(self.profiles[0])
        prior["args"].append("CHANGED_ARGUMENT")
        self.write_snapshot(report([prior]))
        code, payload, errors = self.cli(["--provider", "boc"])
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(payload["results"][0]["status"], "not_tested")
        self.assertIsNone(payload["results"][0]["checked_at"])

    def test_snapshot_rejects_personal_credential_evidence(self):
        saved = report([evidence(self.profiles[0])])
        saved["personal_credentials_used"] = True
        self.write_snapshot(saved)
        code, payload, errors = self.cli()
        self.assertEqual((code, payload), (1, None))
        self.assertIn("report", errors)

    def test_snapshot_preserves_prior_failure_without_raw_response_fields(self):
        previous = evidence(self.profiles[0], status="failed")
        previous.update(row_count=0, non_null_values=0, first_period=None, last_period=None,
                        error="boc: Connection timeout at https://example.invalid/?token=SYNTHETIC_SECRET",
                        raw_response="SYNTHETIC_PRIVATE_RESPONSE", value="SYNTHETIC_VALUE")
        current = evidence(self.profiles[0])
        current["checked_at"] = "2024-03-04T05:07:08+00:00"
        unrelated = {**previous, "args": ["boc", "OTHER_COMMAND"]}
        current["previous_checks"] = [previous, unrelated]
        saved = report([current])
        saved["initial_batch_completed_at"] = CHECKED_AT
        saved["checked_at"] = current["checked_at"]
        self.write_snapshot(saved)
        code, payload, errors = self.cli(["--provider", "boc"])
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(payload["initial_batch_completed_at"], CHECKED_AT)
        self.assertEqual(payload["checked_at"], current["checked_at"])
        result = payload["results"][0]
        self.assertEqual(result["status"], "verified_live")
        self.assertEqual(len(result["previous_checks"]), 1)
        prior = result["previous_checks"][0]
        self.assertEqual((prior["status"], prior["checked_at"]), ("failed", CHECKED_AT))
        self.assertIn("Connection timeout", prior["error"])
        self.assertNotIn("boc: boc:", prior["error"])
        rendered = json.dumps(payload)
        for forbidden in ("SYNTHETIC_PRIVATE_RESPONSE", "SYNTHETIC_VALUE", "SYNTHETIC_SECRET", "https://"):
            self.assertNotIn(forbidden, rendered)

    def test_live_uses_fixed_command_and_strips_all_profiles_settings(self):
        calls = []

        def run(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, 0, json.dumps([observation()]), "")

        secrets = {"FRED_API_KEY": "SYNTHETIC_FRED_SECRET",
                   "WAISOD_PRODUCT_KEY": "SYNTHETIC_WAISOD_KEY",
                   "WAISOD_AUTHORIZATION": "SYNTHETIC_AUTHORIZATION_VALUE"}
        with patch.dict(os.environ, {**secrets, "PATH": "SYNTHETIC_PATH"}, clear=True):
            code, payload, errors = self.cli(["--live", "--provider", "boc"], run)
        self.assertEqual(code, 0, errors)
        self.assertEqual(len(calls), 1)
        command, options = calls[0]
        self.assertEqual(command, [sys.executable, str(checks.ROOT / "datahub.py"),
                                   "--format", "json", *self.profiles[0]["probes"][0]["args"]])
        self.assertIs(options["shell"], False)
        self.assertGreater(options["timeout"], 0)
        self.assertLessEqual(options["timeout"], 90)
        self.assertEqual(options["cwd"], str(checks.ROOT))
        self.assertEqual(options["env"]["PATH"], "SYNTHETIC_PATH")
        self.assertTrue(set(secrets).isdisjoint(options["env"]))
        self.assertIs(payload["personal_credentials_used"], False)
        self.assertEqual(payload["results"][0]["status"], "verified_live")
        when = dt.datetime.fromisoformat(payload["results"][0]["checked_at"])
        self.assertEqual(when.utcoffset(), dt.timedelta(0))
        rendered = json.dumps(payload) + errors
        for secret in secrets.values():
            self.assertNotIn(secret, rendered)
        self.assertNotIn("824.938462501", rendered)
        self.assertNotIn("SYNTHETIC_METADATA_DO_NOT_STORE", rendered)

    def test_live_skips_setup_and_local_sources_and_preserves_profile_order(self):
        called = []

        def run(command, **kwargs):
            called.append(command[4])
            row = observation(None if command[4] == "waedge-news" else "0")
            return subprocess.CompletedProcess(command, 0, json.dumps([row]), "")

        code, payload, errors = self.cli(["--live", "--scope", "all"], run)
        self.assertEqual(code, 0, errors)
        self.assertEqual(set(called), {"boc", "waedge-news", "azure-gpu"})
        self.assertEqual([item["provider"] for item in payload["results"]],
                         [item["id"] for item in self.profiles])
        statuses = {item["provider"]: item["status"] for item in payload["results"]}
        self.assertEqual(statuses["fred"], "requires_setup")
        self.assertEqual(statuses["waisod-prices"], "requires_setup")
        self.assertEqual(statuses["sovereign-events"], "local_only")
        self.assertEqual(statuses["waedge-news"], "verified_live")

    def test_success_empty_and_null_only_results_are_distinct(self):
        examples = [([], "empty", 0, 0), ([observation(None)], "no_numeric_data", 1, 0),
                    ([observation("0", period="2024-01-04"),
                      observation(None, period="2024-01-02")], "verified_live", 2, 1)]
        for rows, status, count, numeric in examples:
            with self.subTest(status=status):
                result, _ = self.live_response(json.dumps(rows))
                self.assertEqual((result["status"], result["row_count"], result["non_null_values"]),
                                 (status, count, numeric))
                if rows:
                    self.assertEqual(result["first_period"], "2024-01-02")
                if count == 2:
                    self.assertEqual(result["last_period"], "2024-01-04")

    def test_scope_requires_numeric_finance_compute_or_news_metadata(self):
        for scope in ("finance", "compute"):
            result = checks.summarize_rows(json.dumps([observation(None)]), profile(scope=scope))
            self.assertEqual(result["status"], "no_numeric_data")
        result = checks.summarize_rows(json.dumps([observation(None)]), profile(scope="news"))
        self.assertEqual((result["status"], result["non_null_values"]), ("verified_live", 0))
        result = checks.summarize_rows(json.dumps([observation(None, metadata={})]), profile(scope="news"))
        self.assertEqual(result["status"], "failed")

    def test_malformed_truncated_or_nonfinite_observations_do_not_verify(self):
        examples = ["[", json.dumps({"error": "SYNTHETIC_UPSTREAM_BODY"}),
                    json.dumps([observation(), {"value": "123"}]),
                    json.dumps([observation(True)]), json.dumps([observation("NaN")]),
                    json.dumps([observation("Infinity")]), json.dumps([observation("not numeric")])]
        for stdout in examples:
            with self.subTest(stdout=stdout):
                result, payload = self.live_response(stdout)
                self.assertEqual(result["status"], "failed")
                self.assertEqual((result["row_count"], result["non_null_values"]), (0, 0))
                self.assertNotIn("SYNTHETIC_UPSTREAM_BODY", json.dumps(payload))
                self.assertNotIn("824.938462501", json.dumps(payload))

    def test_failed_cli_redacts_url_and_known_secrets_without_raw_output(self):
        secret = "SYNTHETIC_PERSONAL_SECRET"
        stderr = ("Traceback: SYNTHETIC_RAW_TRACEBACK\n"
                  "boc: HTTP 403 at https://example.invalid/path?token=" + secret +
                  " with Authorization=" + secret)
        with patch.dict(os.environ, {"FRED_API_KEY": secret}):
            result, payload = self.live_response("SYNTHETIC_RAW_BODY", returncode=1, stderr=stderr)
        self.assertEqual(result["status"], "failed")
        self.assertIn("HTTP 403", result["error"])
        self.assertLessEqual(len(result["error"]), 300)
        rendered = json.dumps(payload)
        for forbidden in (secret, "https://", "example.invalid", "SYNTHETIC_RAW_BODY", "SYNTHETIC_RAW_TRACEBACK"):
            self.assertNotIn(forbidden, rendered)

    def test_timeout_is_bounded_and_never_exposes_partial_output(self):
        def run(command, **kwargs):
            raise subprocess.TimeoutExpired(command, kwargs["timeout"],
                                            output="SYNTHETIC_PARTIAL_RESPONSE", stderr="SYNTHETIC_ERROR_BODY")
        code, payload, errors = self.cli(["--live", "--provider", "boc"], run)
        self.assertEqual(code, 0, errors)
        result = payload["results"][0]
        self.assertEqual(result["status"], "failed")
        self.assertIn("timeout", result["error"])
        self.assertNotIn("SYNTHETIC_PARTIAL_RESPONSE", json.dumps(payload))
        self.assertNotIn("SYNTHETIC_ERROR_BODY", json.dumps(payload))

    def test_live_output_file_roundtrips_only_report_metadata(self):
        output = self.root / "saved_report.json"

        def run(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, json.dumps([observation()]), "")
        code, payload, errors = self.cli(["--live", "--provider", "boc", "--output", str(output)], run)
        self.assertEqual(code, 0, errors)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), payload)
        self.assertEqual(payload["mode"], "live")
        self.assertNotIn("value", payload["results"][0])
        self.assertNotIn("metadata", payload["results"][0])

    def test_invalid_profile_commands_fail_before_execution(self):
        original = copy.deepcopy(self.profiles)
        for arguments in (["python", "arbitrary.py"], ["boc", "bad\nargument"],
                          ["boc", "--format", "csv"]):
            with self.subTest(arguments=arguments):
                self.profiles = copy.deepcopy(original)
                self.profiles[0]["probes"][0]["args"] = arguments
                self.write_profiles()
                code, payload, _ = self.cli(["--live"])
                self.assertEqual((code, payload), (1, None))

    def test_malformed_profile_documents_return_a_safe_error(self):
        documents = [[], {"schema_version": 1, "profiles": [{"id": []}]},
                     {"schema_version": 1, "profiles": [{**self.profiles[0], "scope": []}]}]
        for document in documents:
            with self.subTest(document=document):
                self.profiles_path.write_text(json.dumps(document), encoding="utf-8")
                code, payload, errors = self.cli(["--live"])
                self.assertEqual((code, payload), (1, None))
                self.assertNotIn("Traceback", errors)

    def test_local_start_errors_do_not_disclose_exception_values(self):
        for exception in (ValueError, OSError):
            with self.subTest(exception=exception.__name__):
                def run(command, **kwargs):
                    raise exception("SYNTHETIC_PRIVATE_EXCEPTION_VALUE")
                code, payload, errors = self.cli(["--live", "--provider", "boc"], run)
                self.assertEqual(code, 0, errors)
                self.assertEqual(payload["results"][0]["status"], "failed")
                self.assertNotIn("SYNTHETIC_PRIVATE_EXCEPTION_VALUE", json.dumps(payload) + errors)

    def test_unknown_or_out_of_scope_provider_fails_before_execution(self):
        for args in (["--live", "--provider", "unrecognized"],
                     ["--live", "--provider", "waedge-news"]):
            with self.subTest(args=args):
                code, payload, _ = self.cli(args)
                self.assertEqual((code, payload), (1, None))


class AccessCatalogTests(unittest.TestCase):
    def setUp(self):
        self.boc = profile()
        self.treasury = profile("treasury")
        second = copy.deepcopy(self.treasury["probes"][0])
        second["id"] = "treasury-second"
        second["args"] = ["treasury", "SYNTHETIC_SECOND"]
        self.treasury["probes"].append(second)
        self.personal = profile("fred", access="personal_setup", settings=["FRED_API_KEY"])
        self.local = profile("sovereign-events", delivery="local")
        self.news = profile("waedge-news", scope="news")
        self.profiles = [self.boc, self.treasury, self.personal, self.local, self.news]

    def test_all_probes_must_succeed_and_exact_arguments_must_match(self):
        first = evidence(self.treasury)
        second = evidence(self.treasury, 1)
        for results, expected in (([first, second], "verified_live"),
                                  ([first], "partial"),
                                  ([first, {**second, "status": "failed"}], "partial"),
                                  ([{**first, "status": "empty"},
                                    {**second, "status": "no_numeric_data"}], "not_verified"),
                                  ([{**first, "args": ["treasury", "UNTESTED"]}], "not_tested")):
            with self.subTest(expected=expected, count=len(results)):
                availability = datahub.catalog_availability(self.profiles, report(results))
                self.assertEqual(availability["treasury"]["verification_status"], expected)

    def test_personal_and_local_sources_ignore_forged_verification(self):
        availability = datahub.catalog_availability(
            self.profiles, report([evidence(self.personal), evidence(self.local)]))
        self.assertEqual(availability["fred"]["verification_status"], "requires_setup")
        self.assertEqual(availability["sovereign-events"]["verification_status"], "local_only")
        self.assertEqual(availability["fred"]["settings"], ["FRED_API_KEY"])

    def test_catalog_cli_filters_saved_evidence_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [{"id": item["id"], "area": "synthetic", "category": "synthetic",
                        "mode": "implemented", "access": "synthetic", "auth": "synthetic",
                        "docs": "https://example.invalid", "origin": "synthetic", "note": "synthetic"}
                       for item in self.profiles]
            sources.append({"id": "reference-example", "mode": "reference"})
            (root / "sources.json").write_text(json.dumps({"sources": sources}), encoding="utf-8")
            (root / "access_profiles.json").write_text(
                json.dumps({"schema_version": 1, "profiles": self.profiles}), encoding="utf-8")
            saved = report([evidence(self.boc), evidence(self.treasury), evidence(self.personal),
                            evidence(self.local), evidence(self.news)])
            (root / "access_checks.json").write_text(json.dumps(saved), encoding="utf-8")
            cases = [(["--access", "no-key", "--scope", "finance", "--verified"], {"boc"}),
                     (["--access", "personal-setup"], {"fred"}),
                     (["--access", "local"], {"sovereign-events"}),
                     (["--access", "reference"], {"reference-example"}),
                     (["--scope", "news", "--verified"], {"waedge-news"})]
            with patch.object(datahub, "ROOT", root):
                for options, expected in cases:
                    with self.subTest(options=options):
                        out, err = io.StringIO(), io.StringIO()
                        code = datahub.main(["catalog", *options], fetch=forbidden_request,
                                            raw=forbidden_request, out=out, err=err)
                        self.assertEqual((code, err.getvalue()), (0, ""))
                        payload = json.loads(out.getvalue())
                        self.assertEqual({item["id"] for item in payload["sources"]}, expected)
                        self.assertTrue(all("availability" in item for item in payload["sources"]))
                out, err = io.StringIO(), io.StringIO()
                code = datahub.main(["--format", "csv", "catalog", "--access", "personal-setup"],
                                    fetch=forbidden_request, raw=forbidden_request, out=out, err=err)
                self.assertEqual((code, err.getvalue()), (0, ""))
                row = next(csv.DictReader(io.StringIO(out.getvalue())))
                self.assertEqual((row["id"], row["access_group"], row["verification_status"], row["settings"]),
                                 ("fred", "personal-setup", "requires_setup", "FRED_API_KEY"))


if __name__ == "__main__":
    unittest.main()
