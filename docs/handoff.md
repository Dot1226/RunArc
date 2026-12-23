# A handoff you can check

Review and approve the checklist yourself. Give your coding agent this instruction only in a trusted project where it may run tests.

> Keep the approved runarc.json unchanged. If a test ID needs to change, explain why and wait for a reviewer. Do not approve a new list or edit local receipts. After the final edit, run python3 runarc.py run from the Git root. If blocked, report the exact missing or failing requirements. Hand over the run ID, verified scope and untested risks. Do not claim full-suite or device coverage from this checklist.

At handoff, compare the run ID with `python3 runarc.py verify` in the same working tree. Inspect the test diff. Re-run independently if you need stronger assurance. A different machine needs a fresh local approval and run.

## 给 AI 的指令

由人先审阅确认清单。只在允许执行测试的可信项目中使用。

> 保留已确认的 runarc.json。如果用例 ID 必须调整，说明理由并等负责人复核。不要自行 approve 或改记录。最后一次修改后，在 Git 根目录运行 python3 runarc.py run。若未通过，列出缺失或失败的具体要求。交付时给出本轮编号、核实范围与未测风险，不能据此声称全量测试或真机测试通过。

在同一工作区执行 `python3 runarc.py verify`，核对本轮编号并审查测试代码的修改。需要更强保证时独立重跑。换机器要重新确认并运行。
