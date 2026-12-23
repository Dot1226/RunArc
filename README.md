# RunArc

![RunArc — All required checks. One run.](docs/runarc.webp)

**Three passing tests. One lost edit.**

RunArc checks whether your agreed Python tests passed together on the code you're handing over. It catches missing tests and stale results. You still decide whether the assertions cover the right behavior.

[中文说明](README.zh-CN.md) · [Use with a coding agent](docs/handoff.md) · [Watch the 21s demo](docs/demo-en.mp4) · [Example checklist](examples/notes/runarc.json)

## Try the broken notes app

Clone or download this repository and run the following command from its root. The demo uses Python 3.9+ and Git on a POSIX system with fcntl. No account, model or pip install is needed.

```sh
python3 demo.py
```

A note is renamed from **Spring** to **Summer**. The rename, save and reopen tests all pass separately. The missing fourth test checks the combination. When we run it, the title is still **Spring**.

The demo fixes one line in a temporary Git repository. Run the three quick tests, then the fourth alone, and the two results still don't add up. Only the complete run qualifies. The last edit deliberately makes that result stale. The video illustrates the missing check and the two separate reruns. The CLI also shows when the last result goes stale.

```text
MISSING    Keep the new title after reopening
BLOCKED  3/4 required checks in this run

AssertionError: 'Spring' != 'Summer'

# After the fix
BLOCKED  3/4 required checks in this run
BLOCKED  1/4 required checks in this run
VERIFIED  4/4 required checks in this run
STALE  workspace, interpreter or checklist changed. Run python3 runarc.py run
```

## Why keep a checklist?

Use it when a coding agent reruns a small subset while fixing a bug, or when the full suite is slow and the reviewer needs a few named regressions checked at handoff. If your full suite is fast and already mandatory for the exact code you ship, keep using it. This local check adds a list to maintain. Keep your CI.

## Use in a trusted project

1. Copy [runarc.py](runarc.py) to the Git root. Run commands there using the project's Python interpreter.
2. Write a nonempty `runarc.json` before the change. Map each requirement to a unique, exact test ID. Replace the examples below with your own.
3. Review the list and approve it locally. Ask the agent to run it. Verify again before accepting the handoff.

For **unittest**, use importable names.

```json
{
  "Write a file": "checks_notes.Notes.test_save",
  "Keep the new title after reopening": "checks_notes.Notes.test_round_trip"
}
```

For **pytest**, install pytest in the same environment and use exact node IDs from `python3 -m pytest --collect-only -q`. Include parameter suffixes. Use one runner per checklist.

```json
{
  "Keep the new title after reopening": "test_notes.py::test_round_trip"
}
```

```sh
python3 runarc.py approve
python3 runarc.py run
python3 runarc.py verify
```

For a diagnostic subset, use `python3 runarc.py run --only checks_notes.Notes.test_save`. Each valid run replaces the previous receipt. A subset cannot inherit earlier passes. Review checklist changes before approving again.

| Status | Meaning | Next step |
| --- | --- | --- |
| REVIEW | No baseline, or the requirement mapping changed | Inspect the diff. Only approve intended changes. |
| BLOCKED | An ID is missing, skipped, repeated or unsuccessful, or the runner failed | Inspect the rows and rerun the checklist together. |
| STALE | Inputs differ across observed snapshots | Review changes and rerun. |
| MISSING | No completed receipt to check | Run the checklist. |
| VERIFIED | Every required ID passed exactly once in the same recorded run and the observed inputs match | Review assertions and any remaining release criteria. |

Exit codes are 0 for successful commands, 1 for an unmet check or busy lock and 2 for usage or setup errors. `approve` alone never verifies a run.

## Boundaries

- Executes your project's tests with your permissions. Review code first. No sandbox. The tool has no telemetry or API dependency. Tests and plugins may make network calls or change data.
- Compares regular tracked and non-ignored untracked files at the Git root, including executable bits, plus the CLI and checklist. It reads these files on each snapshot. Large repositories may be slow. Visible symlinks, submodules and special files are unsupported. Put generated output in an ignored directory.
- A snapshot covers working files. It excludes the separate staging area, commit identity, ignored files, most environment settings, installed packages, remote services and changes reverted between snapshots. Verification also checks the checkout path and Python executable path and version. A different commit with identical content can match.
- The local baseline and last receipt live under the worktree's Git directory in `runarc-v1/`. Someone with write access can approve changes or edit these files. Approval records a local decision without authenticating the reviewer. Test bodies can change while IDs stay fixed. Review those diffs.
- One runner invocation does not imply one user journey. Write a round-trip test for a round-trip claim. No device attestation, side-effect accounting or release certification. This preview targets ordinary single-process tests. Distributed runners and automatic reruns are outside the tested scope.

## Development

```sh
python3 -B -m unittest discover -s tests -v
```

The pytest adapter test skips if pytest is unavailable. The intentional demo bug lives under `examples/notes/` outside the regression suite. Feedback is especially useful when a real handoff produced a misleading green result. Share only a synthetic reproducer and the expected verdict.
