#!/usr/bin/env python3
"""RunArc. A local, same-run acceptance check for trusted Python projects."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import uuid


HERE = Path(__file__).resolve()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args])


def snapshot():
    """Fingerprint current content, including new files but excluding ignored output."""
    raw = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    manifest = {}
    for name in sorted(set(raw.split(b"\0")) - {b""}):
        path = Path(os.fsdecode(name))
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Unsupported link, submodule or special file: {path}")
        h = hashlib.sha256()
        with path.open("rb") as fp:
            for block in iter(lambda: fp.read(1024 * 1024), b""):
                h.update(block)
        manifest[str(path)] = (info.st_mode & 0o111, h.hexdigest())
    return digest([manifest, hashlib.sha256(HERE.read_bytes()).hexdigest()])


def unique(items):
    data = dict(items)
    if len(items) != len(data):
        raise ValueError("Duplicate requirement name in runarc.json")
    return data


def contract():
    data = json.loads(Path("runarc.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or not data:
        raise ValueError("runarc.json must map requirements to exact test IDs")
    for label, key in data.items():
        if not label.strip() or not isinstance(key, str) or not key.strip() or key.startswith("-"):
            raise ValueError("Expected a nonempty requirement and test ID")
    if len(set(data.values())) != len(data):
        raise ValueError("Duplicate test ID in runarc.json")
    engines = {"pytest" if "::" in key else "unittest" for key in data.values()}
    if len(engines) != 1:
        raise ValueError("Use one test runner per checklist")
    return {"runner": engines.pop(), "checks": data}


def save(path, obj):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as stream:
        json.dump(obj, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    os.replace(stream.name, path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


class Observed(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.events = []

    def startTest(self, test):
        self.events.append([test.id(), "INCOMPLETE"])
        super().startTest(test)

    def addSuccess(self, test):
        self.events[-1][1] = "PASS"
        super().addSuccess(test)

    def addSkip(self, test, reason):
        if self.events and self.events[-1][0] == test.id():
            self.events[-1][1] = "SKIP"
        super().addSkip(test, reason)

    def addFailure(self, test, err):
        self.events[-1][1] = "FAIL"
        super().addFailure(test, err)


class PytestObserver:
    def __init__(self):
        self.phases = {}

    def pytest_runtest_logreport(self, report):
        self.phases.setdefault(report.nodeid, []).append((report.when, report.outcome,
                                                          hasattr(report, "wasxfail")))

    def results(self):
        ideal = [(phase, "passed", False) for phase in ("setup", "call", "teardown")]
        for key, phases in self.phases.items():
            outcomes = [result for _, result, _ in phases]
            status = "INCOMPLETE"
            if phases == ideal:
                status = "PASS"
            elif "failed" in outcomes:
                status = "FAIL"
            elif "skipped" in outcomes or any(x[2] for x in phases):
                status = "SKIP"
            elif len(phases) > 3:
                status = "REPEATED"
            yield [key, status]


def worker(request):
    spec = read(request)
    sys.path.insert(0, os.getcwd())
    if spec["runner"] == "pytest":
        import pytest
        observer = PytestObserver()
        code = int(pytest.main(["-q", "-p", "no:cacheprovider", *spec["ids"]], plugins=[observer]))
        events = list(observer.results())
    else:
        suite = unittest.defaultTestLoader.loadTestsFromNames(spec["ids"])
        result = unittest.TextTestRunner(resultclass=Observed).run(suite)
        events = result.events
        code = 0 if result.wasSuccessful() else 1
    save(request.parent / "events.json", {"events": events, "code": code, "id": spec["id"]})


def outcome(plan, evidence):
    grouped = {}
    for key, state in evidence["events"]:
        grouped.setdefault(key, []).append(state)
    rows = {}
    for label, key in plan["checks"].items():
        states = grouped.get(key, ["MISSING"])
        rows[label] = states[0] if len(states) == 1 else "REPEATED"
    extra = sorted(set(grouped) - set(plan["checks"].values()))
    passed = sum(state == "PASS" for state in rows.values())
    print()
    for label, state in rows.items():
        print(f"  {state:10} {label}")
    if extra:
        print("  Unexpected test IDs:", ", ".join(extra))
    if evidence["code"]:
        print("  Runner exit:", evidence["code"])
    ok = not extra and passed == len(rows) and evidence["code"] == 0
    print(f"{'VERIFIED' if ok else 'BLOCKED'}  {passed}/{len(rows)} required checks in this run")
    if not ok:
        print("Review failures and run the whole checklist: python3 runarc.py run")
    return 0 if ok else 1


def execute(state, args):
    plan = contract()
    approved, latest = state / "approved.json", state / "latest.json"
    baseline = read(approved)
    if args.command == "approve":
        for k, v in plan["checks"].items():
            print(f"  {k} -> {v}")
        if baseline != plan:
            save(latest, None)
            save(approved, plan)
        print("APPROVED  local checklist", digest(plan)[:12])
        return 0
    if baseline != plan:
        before = (baseline or {}).get("checks", {})
        for k in sorted(before.keys() | plan["checks"].keys()):
            if before.get(k) != plan["checks"].get(k):
                print(f"  {k}: {before.get(k, '—')} -> {plan['checks'].get(k, '—')}")
        print("REVIEW  inspect runarc.json before running python3 runarc.py approve")
        return 1
    binding = digest([plan, sys.executable, sys.version, str(Path.cwd())])
    if args.command == "run":
        save(latest, None)
        ids = args.only or list(plan["checks"].values())
        if len(ids) != len(set(ids)) or not set(ids) <= set(plan["checks"].values()):
            raise ValueError("Select each approved test ID at most once")
        initial = snapshot()
        token = uuid.uuid4().hex
        with tempfile.TemporaryDirectory(dir=state) as folder:
            request = Path(folder) / "request.json"
            save(request, {"runner": plan["runner"], "id": token, "ids": ids})
            child = subprocess.run([sys.executable, "-B", "-X", f"pycache_prefix={folder}/cache",
                                    str(HERE), "_worker", str(request)], stdin=subprocess.DEVNULL)
            result = read(Path(folder) / "events.json")
        if child.returncode or not result or result.get("id") != token:
            print("BLOCKED  runner ended without a complete result")
            return 1
        if initial != snapshot() or contract() != plan or read(approved) != plan:
            print("STALE  workspace or checklist changed during testing. Review and rerun.")
            return 1
        receipt = {"schema": 1, "binding": binding, "snapshot": initial, "result": result,
                   "utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        save(latest, receipt)
    else:
        receipt = read(latest)
        if not receipt or receipt.get("schema") != 1:
            print("MISSING  no completed run. Try python3 runarc.py run")
            return 1
        if receipt["binding"] != binding or receipt["snapshot"] != snapshot():
            print("STALE  workspace, interpreter or checklist changed. Run python3 runarc.py run")
            return 1
        result = receipt["result"]
    print("Run", result["id"][:12], receipt["utc"])
    return outcome(plan, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    cmds.add_parser("approve", help="accept the current checklist locally after human review")
    run = cmds.add_parser("run", help="run the approved tests and replace the last receipt")
    run.add_argument("--only", nargs="+", metavar="TEST_ID", help="diagnostic subset, cannot cover missing tests")
    cmds.add_parser("verify", help="check the latest receipt against this workspace")
    args = parser.parse_args()
    if git("rev-parse", "--show-prefix").strip() or not git("rev-parse", "--show-toplevel").strip():
        raise ValueError("Run at the root of a Git working tree")
    state = Path(os.fsdecode(git("rev-parse", "--absolute-git-dir").rstrip(b"\n"))) / "runarc-v1"
    state.mkdir(mode=0o700, exist_ok=True)
    if os.name != "posix":
        raise ValueError("This preview requires a POSIX system with fcntl")
    import fcntl
    with (state / "lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return execute(state, args)


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["_worker"]:
            worker(Path(sys.argv[2]))
        else:
            sys.exit(main())
    except BlockingIOError:
        sys.exit("BUSY  another check is running")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR  {exc}", file=sys.stderr)
        sys.exit(2)
