"""Run a real, disposable example without touching the caller's checkout."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def demo(root):
    here = Path(__file__).resolve().parent
    for name in ("runarc.json", "checks_notes.py", "notes.py"):
        shutil.copyfile(here / "examples" / "notes" / name, root / name)
    shutil.copyfile(here / "runarc.py", root / "runarc.py")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    ids = list(json.loads((root / "runarc.json").read_text()).values())

    def check(title, expected, *args):
        print("\n" + title, flush=True)
        p = subprocess.run([sys.executable, "runarc.py", *args], cwd=root, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(p.stdout, end="")
        if p.returncode != expected[0] or expected[1] not in p.stdout:
            raise RuntimeError(f"Unexpected demo result for {title}")

    check("01   Agree on four requirements", (0, "APPROVED"), "approve")
    check("02   Three tests passed. What did we skip?", (1, "BLOCKED  3/4"), "run", "--only", *ids[:3])
    check("03   Run all four. The old title comes back.", (1, "FAIL      "), "run")
    target = root / "notes.py"
    target.write_text(target.read_text().replace("write_text(self.original,", "write_text(self.title,"))
    check("04   Fix it. All three quick tests pass again.", (1, "BLOCKED  3/4"), "run", "--only", *ids[:3])
    check("05   Just the fourth test passes. We never add runs.", (1, "BLOCKED  1/4"), "run", "--only", ids[3])
    check("06   All four pass together.", (0, "VERIFIED  4/4"), "run")
    check("07   Recheck without running any tests.", (0, "VERIFIED  4/4"), "verify")
    target.write_text(target.read_text() + "\n# one more edit\n")
    check("08   Another edit invalidates the old result.", (1, "STALE"), "verify")
    print("\nDemo complete. The last rejection was expected.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        demo(Path(folder))
