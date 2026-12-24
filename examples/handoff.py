"""Reproduce a passing run invalidated by a one-line edit. No network or commits."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def reproduce(folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def output(*cmd, expected=0, contains=""):
        proc = subprocess.run(cmd, cwd=folder, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode != expected or contains not in proc.stdout:
            raise RuntimeError(f"Unexpected result for {cmd!r}\n{proc.stdout}")
        return proc.stdout.strip()

    def check(action, status, code):
        print(f"$ python3 runarc.py {action}")
        log = output(sys.executable, "-B", "runarc.py", action,
                     expected=code, contains=status)
        for line in log.splitlines():
            if line.startswith(("VERIFIED ", "BLOCKED ", "STALE ", "  FAIL ")):
                print(line)
        print(f"[exit {code}]")
        return log

    def changed():
        print("$ git diff --name-only")
        result = output("git", "diff", "--name-only")
        if result != "notes.py":
            raise RuntimeError(f"Unexpected unstaged changes: {result}")
        print(result)

    for name in ("notes.py", "checks_notes.py", "runarc.json"):
        shutil.copyfile(ROOT / "examples" / "notes" / name, folder / name)
    shutil.copyfile(ROOT / "runarc.py", folder / "runarc.py")
    output("git", "init", "-q")
    output("git", "add", "notes.py", "checks_notes.py", "runarc.json", "runarc.py")
    output(sys.executable, "-B", "runarc.py", "approve", contains="APPROVED")

    source = folder / "notes.py"
    good = source.read_text().replace("write_text(self.original,", "write_text(self.title,")
    source.write_text(good)
    changed()
    check("run", "VERIFIED  4/4", 0)

    # Simulate an edit that accidentally writes the original title.
    print("\n# Edit notes.py after the passing run")
    source.write_text(good.replace("write_text(self.title,", "write_text(self.original.strip(),"))
    changed()
    check("verify", "STALE  ", 1)
    log = check("run", "BLOCKED  3/4", 1)
    if "FAIL       Keep the new title after reopening" not in log:
        raise RuntimeError(log)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        reproduce(Path(temp))
