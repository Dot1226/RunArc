<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/wordmark-dark.svg">
  <img alt="RunArc" src="docs/wordmark-light.svg" width="234">
</picture>

**交付时，核对代码是否与测试时一致。**

RunArc 在本地运行你指定的 pytest 或 unittest 测试。接手 AI 写的代码时，可以查看哪些测试在同一次运行中通过，以及测试后文件有没有变化。

[English](README.md) · [接入项目](#接入项目) · [给 AI 的指令](docs/handoff.md) · [测试记录](docs/verification.md) · [MIT](LICENSE)

## 测试通过后，又改了一行

四项测试全部通过。假设 AI 接着又改了笔记的保存逻辑。下面是[演示脚本的输出节选](docs/transcript.txt)。

```console
$ python3 runarc.py run
VERIFIED  4/4

# 交付前又改了一行 notes.py
$ python3 runarc.py verify
STALE

$ python3 runarc.py run
BLOCKED  3/4
```

`verify` 不重跑测试。它发现文件和上次记录不一致，标记为 `STALE`。重新跑完才知道，笔记保存后再打开，标题又变回了原名。

**复现这个例子**　从仓库根目录运行，需 Git、Python 3.9+ 和 POSIX `fcntl`。

```sh
python3 examples/handoff.py
```

[查看实验脚本](examples/handoff.py) · [判定与退出码](docs/transcript.txt) · [查看实际失败的测试](examples/notes/checks_notes.py)

<details>
<summary>直接看 Git diff 或重跑测试可以吗？</summary>

可以。完整 diff 能看出改动。这个例子里，两次 `git diff --name-only` 都只列出 `notes.py`。RunArc 把最近一次测试记录与工作区文件、清单、Python 解释器路径及版本关联起来，方便换人或换会话时核对。若清单变了，需要重新审阅。环境依赖与测试断言仍需人工检查。

</details>

## 接入项目

适合全量测试较慢、AI 经常分批跑测试的项目。先指定这次交付必跑的回归用例。**先跑三项，再单跑第四项，不能算四项一起通过。** 每次运行会替换上次记录。用 `python3 demo.py` 可以复现这种情况，也可以[看 21 秒演示](docs/demo-cn.mp4)。

如果重跑整套测试很快，直接重跑更简单。RunArc 不会自动补写测试、审查断言或替代 CI。请只在可信项目中执行测试。

1. **选测试。** 把 [runarc.py](runarc.py) 放进可信 Git 项目的根目录，在旁边新建 [runarc.json](examples/notes/runarc.json)。每条要求对应项目里一个已有的测试，ID 不能重复。
2. **自己确认清单。** 逐项核对后，在项目根目录运行 `python3 runarc.py approve`。
3. **让 AI 跑测试。** 把[这段指令](docs/handoff.md)发给 AI，让它在最后一次改动后运行 `python3 runarc.py run`。
4. **接手时复核。** 在同一工作区、同一 Python 环境中运行 `python3 runarc.py verify`，核对运行编号，并检查测试代码的改动。

`verify` 只比对 RunArc 最近一次运行的记录与当前文件，不会重新跑测试，也不会读取之前的其他测试日志。清单之外的需求、测试里的断言是否正确，仍需你来判断。

核对范围包括 Git 已跟踪的文件及未忽略的新文件。已安装的依赖与外部服务不在比对范围内。

<details>
<summary><strong>怎么写 pytest 或 unittest 清单？</strong></summary>

一份清单只选一种测试框架。使用 **pytest** 时，在项目的 Python 环境中安装 pytest，执行 `python3 -m pytest --collect-only -q`，复制完整用例 ID。参数化用例要带上参数后缀。

```json
{
  "重开后保留新标题": "test_notes.py::test_round_trip"
}
```

使用 **unittest** 时，填写可以导入的名称。下面两项取自[笔记示例](examples/notes/checks_notes.py)。

```json
{
  "写入文件": "checks_notes.Notes.test_save",
  "重开后保留新标题": "checks_notes.Notes.test_round_trip"
}
```

排查问题时，可以用 `python3 runarc.py run --only checks_notes.Notes.test_save` 单跑其中一项。交付前要把整份清单一起重跑。

</details>

<details>
<summary><strong>如何读懂结果和退出码？</strong></summary>

| 结果 | 下一步 |
| --- | --- |
| `REVIEW` | 清单首次使用或有变更。先看差异，只确认你接受的修改。 |
| `MISSING` | 没有完整记录，请先跑测试。如果出现在某一行，表示这条测试没跑。 |
| `BLOCKED` | 检查漏跑、跳过、重复、多跑、失败的用例或运行器错误，修复后重跑整份清单。 |
| `STALE` | 记录与当前输入不一致，检查改动后重跑。 |
| `VERIFIED` | 本轮每项恰好通过一次，运行成功，比对的输入一致。继续复核其他交付条件。 |

命令成功退出码为 `0`，未满足条件或工作区正忙为 `1`，参数或环境错误为 `2`。`approve` 成功只代表清单已确认。

</details>

<details>
<summary><strong>会比对哪些文件？测试通过能证明什么？</strong></summary>

- 测试以当前用户权限运行。请先审代码。工具本身不需要网络，不上报数据，工程代码和插件仍可能联网或修改文件。
- 对比 Git 跟踪和未忽略的新文件、可执行位、工具和清单。每次需要读取可见文件，大仓库可能慢。遇到可见软链接、子模块或特殊文件会停止。把测试生成物放在忽略目录。
- 比对工作区实际文件，不单独比对暂存区、提交号、忽略文件、已装依赖、外部服务和大部分环境变量。两次采样之间修改后又恢复的内容无法发现。复核还会比对工作区路径、解释器路径和版本。
- 清单基线与最新记录保存在当前工作树 Git 目录的 `runarc-v1/`。同权限人员或 AI 可以修改记录或自行批准清单。用例名称不变时，断言也可能被削弱。仍须人工看差异。
- 同轮运行不能证明测试操作了同一对象。要验证完整路径，必须写对应的集成测试。工具不证明真机来源、外部写入次数或整个产品可发布。首版面向常规单进程测试，分布式运行和自动重试尚未验证。

</details>

## 参与开发

[本地实测环境与复现步骤](docs/verification.md)

```sh
python3 -B -m unittest discover -s tests -v
```

没安装 pytest 时会跳过对应适配测试。反馈请用可公开的最小合成样例，避免提交真实日志与业务数据。
