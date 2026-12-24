# Local verification · 本地测试记录

2026-12-24 · macOS 27.3.1 · Apple silicon · pytest 8.4.2

One Mac, four CPython interpreters. Both runners exercised the same 11 regression tests. The two example scripts ran separately. These are local observations, with no hosted CI or independent certification implied.

在同一台 Mac 上分别运行两个示例和同一套 11 项回归测试。下表为本地记录，未经过托管 CI 或独立第三方验证。

| CPython | unittest | pytest | examples/handoff.py | demo.py |
| --- | --- | --- | --- | --- |
| 3.9.6 | 11/11 | 11/11 | OK | OK |
| 3.10.22 | 11/11 | 11/11 | OK | OK |
| 3.11.18 | 11/11 | 11/11 | OK | OK |
| 3.12.16 | 11/11 | 11/11 | OK | OK |

## Reproduce · 自行复核

From a trusted checkout, with Git and pytest 8.4.2 available in your Python environment, run the following from the repository root. Without pytest, the unittest command skips one adapter test.

在可信仓库根目录运行，需要 Git，测试环境使用 pytest 8.4.2。如果没有安装 pytest，unittest 会跳过一项适配测试。

```sh
python3 -B examples/handoff.py
python3 -B demo.py
python3 -B -m unittest discover -s tests -v
python3 -B -m pytest -p no:cacheprovider -q
```

[Example output](transcript.txt) · [Reproduction script](../examples/handoff.py) · [Regression tests](../tests/test_gate.py) · [Implementation](../runarc.py)

The first example stages a fixture in a disposable repository. Both edits change the same path relative to the index. A full Git diff would distinguish them. The script extracts the verdict lines, annotates the child exit codes and checks for the expected failure. Both examples should exit 0 when the expected rejections occur.

示例在临时仓库里暂存初始文件，两次编辑相对暂存区改动的路径相同。查看完整 Git diff 也能看出差别。脚本摘录判定行并标注子命令退出码，核对指定测试是否如预期失败。两个示例都应在观察到预期的拦截后以 0 退出。

## Limits · 限制

These runs do not cover Windows, Linux, other Python versions, parallel workers, automatic retries, large repositories or changes to ignored dependencies. Local records can be edited by anyone with the same filesystem access.

本轮未覆盖 Windows、Linux、其他 Python 版本、并行执行、自动重试、大型仓库或被忽略的依赖变更。有同等文件权限的人可以更改本地记录。
