<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/wordmark-dark.svg">
  <img alt="RunArc" src="docs/wordmark-light.svg" width="234">
</picture>

**Check that the code you received matches the code that passed your tests.**

RunArc is a local CLI for pytest and unittest. It records which tests passed together and saves a fingerprint of your working files. Check both when your coding agent hands the changes back.

[简体中文](README.zh-CN.md) · [Setup](#setup) · [Agent instructions](docs/handoff.md) · [Test report](docs/verification.md) · [MIT](LICENSE)

## One edit after a passing run

All four tests pass. Then the agent edits how a note is saved. Here’s an [excerpt from the demo](docs/transcript.txt).

```console
$ python3 runarc.py run
VERIFIED  4/4

# One more edit to notes.py
$ python3 runarc.py verify
STALE

$ python3 runarc.py run
BLOCKED  3/4
```

`verify` compares files without rerunning tests. Here, `STALE` means the files changed. The rerun reveals the actual regression. Reopening a saved note brings back the old title.

**Try it from the repository root** · Git, Python 3.9+ and POSIX `fcntl` required.

```sh
python3 examples/handoff.py
```

[Read the script](examples/handoff.py) · [See verdicts and exit codes](docs/transcript.txt) · [Inspect the failing test](examples/notes/checks_notes.py)

<details>
<summary>Could I just read the diff or rerun the tests?</summary>

Yes. A full diff shows the edit. In the example, `git diff --name-only` lists only `notes.py` both times. RunArc ties the latest run to the working files, approved list, checkout path and Python executable path and version. A changed list needs another review. Check dependencies and assertions separately.

</details>

## Setup

Use RunArc when your full suite is slow and an agent keeps rerunning small subsets. Pick the regression tests that matter for this handoff. **Three passes in one run and one in another never count as four together.** Each run replaces the previous result. Try `python3 demo.py` or [watch the 21-second demo](docs/demo-en.mp4).

If the full suite is fast, just rerun it. RunArc cannot find missing requirements, judge assertions or replace CI. Only run tests in projects you trust.

1. **Choose the tests.** Copy [runarc.py](runarc.py) to the root of a trusted Git project. Create [runarc.json](examples/notes/runarc.json) beside it. Map each requirement to a different test ID from your own project.
2. **Approve the list yourself.** Review the mapping, then run `python3 runarc.py approve` from the Git root.
3. **Have the agent run the tests.** Give it the [handoff instructions](docs/handoff.md). After the final edit it runs `python3 runarc.py run`.
4. **Check the result.** In the same working tree and Python environment, run `python3 runarc.py verify`. Compare the run ID and inspect the test changes.

`verify` checks the latest local RunArc result against the current files. It does not rerun tests or import earlier test logs. A passing checklist only covers the tests you selected. You still need to review what they assert.

The comparison covers tracked files and non-ignored new files. Installed dependencies and external services are outside its scope.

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

[Tested environments and reproduction steps](docs/verification.md)

```sh
python3 -B -m unittest discover -s tests -v
```

The pytest adapter test skips if pytest is unavailable. The intentional demo bug lives under `examples/notes/` outside the regression suite. Feedback is especially useful when a real handoff produced a misleading green result. Share only a synthetic reproducer and the expected verdict.
