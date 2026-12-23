# AI 交付的这版代码，通过了你指定的测试吗？

用 **RunArc** 在本地运行你选好的 Python 测试，支持 **pytest** 和 **unittest**。接手代码时，你可以核对两件事。**这些测试是否在同一次运行中全部通过？手里的文件是否仍和测试时一致？**

[English](README.md) · [看 21 秒中文演示](docs/demo-cn.mp4) · [复制给 AI 的指令](docs/handoff.md)

![RunArc 演示。修改标题、保存、重新打开三项通过，漏跑了“重开后仍保留新标题”，结果为 BLOCKED 3/4。](docs/checks-zh.png)

**跑了三项，三项都过了。清单上还有第四项。** 你把笔记标题从「春天」改成「夏天」。单独测改名、保存、打开，都没问题。第四项把这三步连起来测，才发现重新打开后，标题又变回了「春天」。

## 亲手试一次

[下载 ZIP](https://github.com/Dot1226/RunArc/archive/refs/heads/main.zip)，解压后在项目根目录运行下面的命令。需要 Git 和 Python 3.9 以上版本（含 3.9），适用于 macOS、Linux 等提供 `fcntl` 的 POSIX 系统。演示无需额外安装 Python 包，也无需 AI 账号。

```sh
python3 demo.py
```

演示会在临时 Git 仓库里修好这个问题。接下来，看看**修好后**的四次结果。

| 你做了什么 | RunArc 的结果 |
| --- | --- |
| 先跑前三项，全部通过 | `BLOCKED 3/4` |
| 单独补跑第四项，也通过了 | `BLOCKED 1/4` |
| 四项一起跑，全部通过 | `VERIFIED 4/4` |
| 再改一行代码，重新核对 | `STALE` |

最后的 `STALE` 是预期结果，表示上次的测试记录已经过期。**为什么不能把两次通过的结果加起来？** 因为修第四项时，可能又改坏了第一项。RunArc 只看最近一次运行。

## 在自己的项目里用

当全量测试耗时太长，AI 每次只跑一部分时，你可以先挑出这次交付必须通过的测试。如果每次交付前，持续集成系统已经会对最终版本跑完全套测试，就可以沿用原流程。

1. **选测试。** 把 [runarc.py](runarc.py) 放进可信 Git 项目的根目录，在旁边新建 [runarc.json](examples/notes/runarc.json)。每条要求对应项目里一个已有的测试，ID 不能重复。
2. **自己确认清单。** 逐项核对后，在根目录运行 `python3 runarc.py approve`。
3. **让 AI 跑测试。** 把[这段指令](docs/handoff.md)发给 AI，让它在最后一次改动后运行 `python3 runarc.py run`。
4. **接手时复核。** 在同一工作区、同一 Python 环境中运行 `python3 runarc.py verify`，核对运行编号，并检查测试代码的改动。

`verify` 只比对 RunArc 最近一次运行的记录与当前文件，不会重新跑测试，也不会读取之前的其他测试日志。清单之外的需求、测试里的断言是否正确，仍需你来判断。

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

运行自身回归测试用 `python3 -B -m unittest discover -s tests -v`。没安装 pytest 时会跳过对应适配测试。反馈请用可公开的最小合成样例，避免提交真实日志与业务数据。
