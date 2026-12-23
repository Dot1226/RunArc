# Did the final code pass every required test?

**RunArc** is a local CLI for reviewing AI-generated Python code. Run your chosen **pytest** or **unittest** tests through RunArc. At handoff, check that they all passed in one run and that the files still match what you tested.

[简体中文](README.zh-CN.md) · [Watch the 21-second demo](docs/demo-en.mp4) · [Instructions for your AI agent](docs/handoff.md)

![RunArc demo. Rename, save and reopen passed. The test that checks the new title after reopening did not run. Result blocked, 3 of 4.](docs/checks.png)

**Three tests passed. The fourth never ran.** In the demo, you rename a note from **Spring** to **Summer**. Rename, save and reopen each pass their own tests. The missing test does all three in sequence. Run it and the old title **Spring** comes back.

## Reproduce the bug

[Download the ZIP](https://github.com/Dot1226/RunArc/archive/refs/heads/main.zip), unpack it and run this from the repository root. You need Git and Python 3.9+ on a POSIX system with `fcntl`, such as macOS or Linux. The demo needs no extra packages or AI account.

```sh
python3 demo.py
```

The demo fixes the bug in a temporary Git repository. Watch what happens **after the fix**.

| What you do | RunArc reports |
| --- | --- |
| Run the first three tests | `BLOCKED 3/4` |
| Run only the fourth, which now passes | `BLOCKED 1/4` |
| Run all four together | `VERIFIED 4/4` |
| Edit the code, then verify again | `STALE` |

The final `STALE` is intentional. **Each run replaces the previous result.** If you fixed the fourth test by breaking the first, adding two runs together would hide the regression.

## Use it with your coding agent

RunArc is useful when an agent runs a subset of a slow suite. You choose which existing tests matter for this change. If your CI already runs the full suite on every final revision, you may not need another checklist.

1. **Choose the tests.** Copy [runarc.py](runarc.py) to the root of a trusted Git project. Create [runarc.json](examples/notes/runarc.json) beside it. Map each requirement to a different test ID from your own project.
2. **Approve the list yourself.** Review the mapping, then run `python3 runarc.py approve` from the Git root.
3. **Have the agent run the tests.** Give it the [handoff instructions](docs/handoff.md). After the final edit it runs `python3 runarc.py run`.
4. **Check the result.** In the same working tree and Python environment, run `python3 runarc.py verify`. Compare the run ID and inspect the test changes.

`verify` checks the latest local RunArc result against the current files. It does not rerun tests or import earlier test logs. A passing checklist only covers the tests you selected. You still need to review what they assert.

<details>
<summary><strong>Checklist examples for pytest and unittest</strong></summary>

Use one runner per checklist. For **pytest**, install pytest in the project's Python environment. Copy exact node IDs from `python3 -m pytest --collect-only -q`, including any parameter suffixes.

```json
{
  "Keep the title after reopening": "test_notes.py::test_round_trip"
}
```

For **unittest**, use importable test names. Here are two from the [notes demo](examples/notes/checks_notes.py).

```json
{
  "Write a file": "checks_notes.Notes.test_save",
  "Keep the new title after reopening": "checks_notes.Notes.test_round_trip"
}
```

For a quick diagnostic run with that list, use `python3 runarc.py run --only checks_notes.Notes.test_save`. Run the whole list again before handoff.

</details>

<details>
<summary><strong>Results, next steps and exit codes</strong></summary>

| Result | What to do |
| --- | --- |
| `REVIEW` | Inspect the new or changed checklist. Approve only intended changes. |
| `MISSING` | No completed run is available. On an individual row, this means that test did not run. |
| `BLOCKED` | Check for missing, skipped, repeated, unexpected or failed tests and runner errors. Rerun the full list. |
| `STALE` | The recorded inputs no longer match. Review the changes and rerun. |
| `VERIFIED` | Each required test passed exactly once in one successful run and the observed inputs match. Review the remaining release criteria. |

Exit codes are `0` for success, `1` for an unmet check or busy lock and `2` for setup or usage errors. Approval records the checklist only.

</details>

<details>
<summary><strong>Which files are checked? What can a pass prove?</strong></summary>

- Executes your project's tests with your permissions. Review code first. No sandbox. The tool has no telemetry or API dependency. Tests and plugins may make network calls or change data.
- Compares regular tracked and non-ignored untracked files at the Git root, including executable bits, plus the CLI and checklist. It reads these files on each snapshot. Large repositories may be slow. Visible symlinks, submodules and special files are unsupported. Put generated output in an ignored directory.
- A snapshot covers working files. It excludes the separate staging area, commit identity, ignored files, most environment settings, installed packages, remote services and changes reverted between snapshots. Verification also checks the checkout path and Python executable path and version. A different commit with identical content can match.
- The local baseline and last receipt live under the worktree's Git directory in `runarc-v1/`. Someone with write access can approve changes or edit these files. Approval records a local decision without authenticating the reviewer. Test bodies can change while IDs stay fixed. Review those diffs.
- One runner invocation does not imply one user journey. Write a round-trip test for a round-trip claim. No device attestation, side-effect accounting or release certification. This preview targets ordinary single-process tests. Distributed runners and automatic reruns are outside the tested scope.

</details>

## Development

```sh
python3 -B -m unittest discover -s tests -v
```

The pytest adapter test skips if pytest is unavailable. The intentional demo bug lives under `examples/notes/` outside the regression suite. Feedback is especially useful when a real handoff produced a misleading green result. Share only a synthetic reproducer and the expected verdict.
