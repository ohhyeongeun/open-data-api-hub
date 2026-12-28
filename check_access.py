"""Check curated keyless examples, or read their saved evidence without networking."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

import datahub

ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "access_profiles.json"
SNAPSHOT = ROOT / "access_checks.json"
TIMEOUT_SECONDS = 90
MAX_CAPTURE_BYTES = 16 * 1024 * 1024
SCOPES = {"finance", "news", "compute", "releases"}
STATUSES = {"verified_live", "empty", "no_numeric_data", "failed", "not_tested",
            "requires_setup", "local_only"}


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_profiles(path=PROFILES):
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if (not isinstance(document, dict) or document.get("schema_version") != 1
            or not isinstance(document.get("profiles"), list)):
        raise ValueError("Unsupported access profile format.")
    seen = set()
    for profile in document["profiles"]:
        if (not isinstance(profile, dict) or not isinstance(profile.get("id"), str)
                or profile["id"] not in datahub.HANDLERS or profile["id"] in seen
                or not isinstance(profile.get("scope"), str) or profile["scope"] not in SCOPES
                or profile.get("access") not in ("no_key", "personal_setup")
                or profile.get("delivery") not in ("remote", "local")
                or not isinstance(profile.get("settings"), list)
                or not isinstance(profile.get("probes"), list)):
            raise ValueError("Invalid or duplicate access profile.")
        seen.add(profile["id"])
        if any(not isinstance(name, str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name)
               for name in profile["settings"]):
            raise ValueError("Invalid environment-variable name in access profiles.")
        probe_ids = set()
        for probe in profile["probes"]:
            args = probe.get("args") if isinstance(probe, dict) else None
            if (not isinstance(probe, dict) or not isinstance(probe.get("id"), str)
                    or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", probe["id"])
                    or probe["id"] in probe_ids
                    or not isinstance(args, list) or not 1 <= len(args) <= 32
                    or any(not isinstance(arg, str) or not 1 <= len(arg) <= 256
                           or any(ord(char) < 32 or ord(char) == 127 for char in arg) for arg in args)
                    or args[0] != profile["id"] or "--format" in args
                    or probe.get("expectation") not in ("numeric", "metadata")):
                raise ValueError("Invalid curated probe command.")
            probe_ids.add(probe["id"])
    return document["profiles"]


def select_profiles(profiles, scope, providers):
    requested = set(providers or [])
    known = {profile["id"] for profile in profiles}
    if requested - known:
        raise ValueError("Unknown provider; choose an ID from access_profiles.json.")
    selected = [profile for profile in profiles
                if (scope == "all" or profile["scope"] == scope)
                and (not requested or profile["id"] in requested)]
    if requested - {profile["id"] for profile in selected}:
        raise ValueError("A selected provider is outside the requested scope; use --scope all.")
    return selected


def initial_result(profile, probe):
    status = ("local_only" if profile["delivery"] == "local" else
              "requires_setup" if profile["access"] == "personal_setup" else "not_tested")
    return {"provider": profile["id"], "probe_id": probe.get("id"), "args": probe.get("args", []),
            "status": status, "row_count": 0, "non_null_values": 0,
            "first_period": None, "last_period": None, "checked_at": None}


def jobs_for(profiles):
    return [(profile, probe) for profile in profiles
            for probe in (profile["probes"] or [{"id": None, "args": []}])]


def safe_error(stderr, provider, secrets=()):
    """Retain safe CLI diagnostics, never tracebacks, provider bodies or URLs."""
    lines = str(stderr or "").strip().splitlines()
    message = next((line for line in lines if line.startswith(provider + ": ")), "")
    if not message:
        return "The data CLI failed; no observations were verified."
    for secret in secrets:
        if secret:
            message = message.replace(secret, "[redacted]")
    message = re.sub(r"https?://\S+", "[redacted URL]", message)
    message = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [redacted]", message)
    message = re.sub(r"(?i)\b(api[_-]?key|authorization|token|secret)\s*[=:]\s*\S+",
                     r"\1=[redacted]", message)
    return "".join(char for char in message if ord(char) >= 32 and ord(char) != 127)[:300]


def summarize_rows(stdout, profile):
    if len(stdout.encode("utf-8")) > MAX_CAPTURE_BYTES:
        raise ValueError("The CLI output exceeds the verification size limit.")
    rows = json.loads(stdout)
    if not isinstance(rows, list):
        raise ValueError("The CLI did not return observation rows.")
    numeric, metadata, periods = 0, 0, []
    for row in rows:
        if (not isinstance(row, dict)
                or not {"source", "series", "period", "value", "unit", "metadata"}.issubset(row)
                or any(not isinstance(row[name], str) or not row[name]
                       for name in ("source", "series", "period"))
                or not isinstance(row["metadata"], dict)
                or (row["unit"] is not None and not isinstance(row["unit"], str))):
            raise ValueError("The CLI returned an unsupported observation shape.")
        periods.append(row["period"])
        metadata += bool(row["metadata"])
        value = row["value"]
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (str, int, float)):
                raise ValueError("The CLI returned an invalid numeric observation.")
            try:
                finite = Decimal(str(value)).is_finite()
            except InvalidOperation:
                finite = False
            if not finite:
                raise ValueError("The CLI returned an invalid numeric observation.")
            numeric += 1
    if not rows:
        status = "empty"
    elif profile["scope"] in {"finance", "compute"}:
        status = "verified_live" if numeric else "no_numeric_data"
    else:
        status = "verified_live" if metadata else "failed"
    return {"status": status, "row_count": len(rows), "non_null_values": numeric,
            "first_period": min(periods) if periods else None,
            "last_period": max(periods) if periods else None}


def run_probe(profile, probe, env, secrets, run_command, progress):
    result = initial_result(profile, probe)
    if result["status"] != "not_tested" or not probe.get("args"):
        return result
    progress(profile["id"] + "/" + probe["id"] + ": checking")
    command = [sys.executable, str(ROOT / "datahub.py"), "--format", "json", *probe["args"]]
    try:
        process = run_command(command, shell=False, cwd=str(ROOT), env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=TIMEOUT_SECONDS)
        if process.returncode:
            result.update(status="failed", error=safe_error(process.stderr, profile["id"], secrets))
        else:
            result.update(summarize_rows(process.stdout, profile))
            if result["status"] == "failed":
                result["error"] = "The metadata probe returned no usable metadata."
    except subprocess.TimeoutExpired:
        result.update(status="failed", error=f"The CLI exceeded its {TIMEOUT_SECONDS}-second timeout.")
    except (json.JSONDecodeError, UnicodeError):
        result.update(status="failed", error="The CLI did not return valid UTF-8 JSON.")
    except ValueError:
        result.update(status="failed", error="The CLI returned an invalid or unsupported observation payload.")
    except OSError:
        result.update(status="failed", error="The local data CLI could not be started.")
    result["checked_at"] = utc_now()
    progress(profile["id"] + "/" + probe["id"] + ": " + result["status"])
    return result


def live_report(all_profiles, selected, scope, *, run_command=subprocess.run, err=sys.stderr):
    settings = {name for profile in all_profiles for name in profile["settings"]}
    env = dict(os.environ)
    secrets = [env[name] for name in settings if env.get(name)]
    for name in settings:
        env.pop(name, None)
    env["PYTHONIOENCODING"] = "utf-8"
    jobs = jobs_for(selected)
    results = [None] * len(jobs)
    lock = threading.Lock()

    def progress(message):
        with lock:
            print(message, file=err, flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(run_probe, profile, probe, env, secrets, run_command, progress): index
                   for index, (profile, probe) in enumerate(jobs)}
        for future in as_completed(futures):
            results[futures[future]] = future.result()
    return {"schema_version": 1, "mode": "live", "checked_at": utc_now(), "timezone": "UTC",
            "scope": scope, "personal_credentials_used": False, "results": results,
            "verification_note": "A nonempty curated example was checked; full history, ongoing availability and redistribution rights are not guaranteed."}


def saved_check(profile, probe, prior):
    """Copy only the metadata fields belonging to this exact saved command."""
    if (not isinstance(prior, dict) or prior.get("provider") != profile["id"]
            or prior.get("probe_id") != probe.get("id") or prior.get("args") != probe.get("args")
            or not isinstance(prior.get("status"), str) or prior["status"] not in STATUSES):
        return None
    result = initial_result(profile, probe)
    result["status"] = prior["status"]
    for field in ("row_count", "non_null_values"):
        value = prior.get(field)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            result[field] = value
    for field in ("first_period", "last_period", "checked_at"):
        value = prior.get(field)
        if value is None or isinstance(value, str):
            result[field] = value
    if isinstance(prior.get("error"), str):
        message = prior["error"]
        if not message.startswith(profile["id"] + ": "):
            message = profile["id"] + ": " + message
        result["error"] = safe_error(message, profile["id"])
    return result


def snapshot_report(selected, scope, path=SNAPSHOT):
    path = Path(path)
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(saved, dict) or saved and (
            saved.get("schema_version") != 1 or saved.get("personal_credentials_used") is not False
                  or not isinstance(saved.get("results"), list)):
        raise ValueError("Unsupported saved verification report.")
    evidence = {(row.get("provider"), row.get("probe_id")): row for row in saved.get("results", [])
                if isinstance(row, dict) and isinstance(row.get("provider"), str)
                and (row.get("probe_id") is None or isinstance(row["probe_id"], str))}
    results = []
    for profile, probe in jobs_for(selected):
        result = initial_result(profile, probe)
        prior = evidence.get((profile["id"], probe.get("id")))
        previous = saved_check(profile, probe, prior)
        if result["status"] == "not_tested" and previous:
            result = previous
            history = prior.get("previous_checks", [])
            if isinstance(history, list):
                history = [saved_check(profile, probe, old) for old in history]
                history = [old for old in history if old is not None]
                if history:
                    result["previous_checks"] = history
        results.append(result)
    report = {"schema_version": 1, "mode": "snapshot", "checked_at": saved.get("checked_at"),
              "timezone": "UTC", "scope": scope, "personal_credentials_used": False,
              "results": results, "verification_note": "Saved evidence only; no network requests were made. Use --live to run new checks."}
    if isinstance(saved.get("initial_batch_completed_at"), str):
        report["initial_batch_completed_at"] = saved["initial_batch_completed_at"]
    if not saved:
        report["notice"] = "No saved report is available. Run --live --output access_checks.json to create one."
    return report


def main(argv=None, *, profiles_path=PROFILES, snapshot_path=SNAPSHOT, run_command=None, out=None, err=None):
    out, err = out or sys.stdout, err or sys.stderr
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Make bounded API requests without personal API credentials")
    parser.add_argument("--scope", choices=("finance", "news", "compute", "releases", "all"), default="finance")
    parser.add_argument("--provider", action="append", help="Provider ID; repeat for multiple providers")
    parser.add_argument("--output", type=Path, help="Save a new live verification report (metadata only)")
    args = parser.parse_args(argv)
    if args.output and not args.live:
        parser.error("--output requires --live; snapshot reads do not overwrite saved evidence.")
    try:
        profiles = read_profiles(profiles_path)
        selected = select_profiles(profiles, args.scope, args.provider)
        report = (live_report(profiles, selected, args.scope, run_command=run_command or subprocess.run, err=err)
                  if args.live else snapshot_report(selected, args.scope, snapshot_path))
        rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        out.write(rendered)
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("check_access: Could not read or write the access profile/report file.", file=err)
    except ValueError as exc:
        print("check_access: " + str(exc), file=err)
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    raise SystemExit(main())
