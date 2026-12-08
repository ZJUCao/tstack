---
troy-doc: "rules"
lang: "zh-CN"
version: "1.0"
updated: "{{init-date}}"
status: "由 troy-init 根据 troy-mode 初始化。"
mirror-of: "rules.md"
---

# {{project-name}} 规则

<!-- template: troy-init 填写 {{project-name}} 和 {{init-date}}。R01 到 R31 来自 troy-mode。本项目自己的规则通过规则变更流程（troy-mode 需求文档 5.8）加在它们后面，编号为 P01、P02，依此类推。没有内容的章节、字段或表格写“无”。文档合入前，删除所有 template 注释和所有 {{标记}}。 -->

## 1. 规则类型

- **硬规则**：不满足就不能合入。
- **软规则**：PR 描述里写明原因就可以合入。
- **审查**：由某个角色检查。
- **流程**：由 troy-mode 自己遵守。

## 2. 规则

| 编号 | 规则 | 类型 | 由什么保证 | 适用范围 | 起始日期 |
| --- | --- | --- | --- | --- | --- |
| R01 | 每个 PR 只有一个 commit，且它的标题行等于 PR 标题。审查后的修改通过修改那个 commit 完成，或者用 squash 合并。 | 硬 | CI | troy-mode | {{init-date}} |
| R02 | 每个 PR 只包含一个阶段的产出：文档、源码或测试之一。 | 硬 | CI | troy-mode | {{init-date}} |
| R03 | 源码 PR 最多改动 500 行（新增加删除，不算锁文件和自动生成的文件），最多涉及 5 个文件。测试 PR 不限。只拆分文件的 PR 可以超限，但要写明。 | 软 | CI | troy-mode | {{init-date}} |
| R04 | 函数体最多 50 行，不算注释、文档注释和空行。复杂的对外接口调用多个功能单一的内部函数。 | 硬 | Lint | troy-mode | {{init-date}} |
| R05 | 文档注释使用 Google 风格。代码注释只用英文。 | 硬 | Lint | troy-mode | {{init-date}} |
| R06 | 源码文件最多 500 行（总行数，含注释）。超过就拆分文件。 | 软 | Lint | troy-mode | {{init-date}} |
| R07 | 模块之间只能按架构允许的方向依赖，只通过对外接口调用，不能有循环。 | 硬 | 依赖检查工具 | troy-mode | {{init-date}} |
| R08 | 开发工程师永远不改测试文件。 | 硬 | Hook 和 CI | troy-mode | {{init-date}} |
| R09 | 测试 PR 里的每个新测试对着 mock 都失败。 | 硬 | CI | troy-mode | {{init-date}} |
| R10 | 每个测试都标上它的用例编号或 bug 编号：测试自己的名字以编号开头，例如 `test_f04_t07_writes_header`。尚未验收的功能、尚未修复的 bug，它们的测试失败记为预期失败。其余测试必须通过。 | 硬 | 测试运行器配置和 CI | troy-mode | {{init-date}} |
| R11 | 实现 PR 中，改动代码的行覆盖率不低于 90%，分支覆盖率不低于 80%。95% 是目标，不是门槛。排除的代码行必须写明原因，并经测试经理批准。 | 硬 | CI | troy-mode | {{init-date}} |
| R12 | 英文文档是事实来源。改英文文档的 PR 必须同时更新中文镜像。中文镜像的文档头注明它对应的英文版本。 | 硬 | CI | troy-mode | {{init-date}} |
| R13 | 状态标签要如实说明功能做到哪一步，比如"在 main 上通过测试"和"在 Troy 的设备上可用"要区分开。 | 审查 | 产品经理 | troy-mode | {{init-date}} |
| R14 | 只有带性能指标的接口才写性能测试。在固定的机器上运行，留出余量，和上一次的基线比较。 | 审查 | 测试经理 | troy-mode | {{init-date}} |
| R15 | 每个修过的 bug 都保留它的重现测试。 | 审查 | 测试经理 | troy-mode | {{init-date}} |
| R16 | 引入新的第三方依赖需要架构师批准。 | 审查 | 架构师。CI 会标出所有依赖文件的改动，`[version]` PR 对版本号那一行的改动除外（R28）。 | troy-mode | {{init-date}} |
| R17 | 审查循环到 3 轮仍未达成一致时，由架构师裁定（如果这个循环就是架构师自己的审查，则由产品经理裁定），并把理由记在 PR 里。Troy 可以推翻裁定。 | 流程 | troy-mode | troy-mode | {{init-date}} |
| R18 | 前几个功能的 PR 1 和 PR 2 由 Troy 批准，方式是在聊天里回复或合并它们。在聊天里批准之后，由 Claude 合并。其他 PR 在检查和审查都通过后由 Claude 合并。什么时候全部交给 Claude 合并，由 Troy 决定。开启抽查后，后续功能的 PR 1 和 PR 2 也由 Claude 合并，有风险的除外。 | 流程 | troy-mode | troy-mode | {{init-date}} |
| R19 | commit 使用 Troy 全局 CLAUDE.md 里规定的邮箱。commit 信息、PR 标题和描述、PR 评论和评审、issue 以及发布说明不带任何 Claude 署名，也完全不提 Claude 或 Anthropic，除非 `.troy-mode/config.toml` 把署名检查模式设为 `trailers`。发到 GitHub 的文字在发出前检查，因为 GitHub 会保留每次编辑的历史。 | 硬 | Hook 和 CI。评论、评审、issue 和发布说明只由 hook 在发出前检查。 | troy-mode | {{init-date}} |
| R20 | 合并的文档和 PR 描述里没有模板标记或填写说明。 | 硬 | CI | troy-mode | {{init-date}} |
| R21 | 每个改动都通过从单独分支发起的 PR 进入 `main`。永远不要在 `main` 上提交、推送 `main`，或从 `main` 开 PR。 | 硬 | Hook，以及 troy-init 在 GitHub 允许时（公开仓库或付费套餐）给 `main` 加上的分支规则：只能通过 PR 改动，禁止强制推送和删除 | troy-mode | {{init-date}} |
| R22 | 每个接口设计、测试计划、需求和架构 PR 的描述都以给 Troy 的摘要开头，先中文后英文：对 Troy 有什么变化、需要 Troy 决定的每一件事及推荐，以及风险。每种语言最多 2,000 个字符（`.troy-mode/config.toml` 里的 `[summary] max_chars`），不含内部编号。 | 硬 | CI | troy-mode | {{init-date}} |
| R23 | 在 troy-mode 运行的命令里，Python 永远不从标准输入读取程序：不用 `python -`，不用 `python -i`，也不在没有脚本、`-c` 或 `-m` 的情况下运行 `python`，无论标准输入来自 heredoc、管道、`/dev/null`，还是什么都没有。这样的运行可能卡在 Python 的交互提示符上。把脚本写到 scratchpad 里的一个文件中，再用项目的 Python 运行这个文件。 | 硬 | Hook（命令启动前就拒绝） | troy-mode | {{init-date}} |
| R24 | 只有当 PR 的分支包含最新的 `origin/main`、并且检查在这个头提交上通过时，PR 才能合并。推送之后 `main` 变了的话，troy-mode 先 rebase、推送，再等一遍检查，这样两个各自通过的 PR 合在一起也不会弄坏 `main`。 | 流程 | troy-mode | troy-mode | {{init-date}} |
| R25 | 审查把留给以后 PR 的工作列在 `Outside this PR:` 下，不放进审查意见：每项一行，写明要做的修改、文件和行号或章节，以及由哪个角色来做。每一行是一个后续事项。troy-mode 从那条评论起把它记为未完成，直到某个已合并的 PR 在描述的 `Follow-ups:` 行里点名它、一条给后续功能的备注接手它，或者 troy-mode 写明理由放弃它。`status`、进度文件和回顾列出所有未完成的后续事项。 | 流程 | troy-mode：审查报告的字段和读取它的引擎 | troy-mode | {{init-date}} |
| R26 | 上一次完整测试运行超过 100 秒时（以 `reports/junit.xml` 里记的时间为准），要跑代码检查的角色，brief 只给它这个 PR 的测试：名字以 PR 的功能编号或 bug 编号开头的测试，以及 PR 改动的测试文件；brief 还说明完整测试、覆盖率和 `troy-check code` 由主会话来跑。角色的命令运行超过两分钟就会转到后台，角色拿不到结果就交了报告。还没有完整运行的时间时，brief 照常给出完整测试。 | 流程 | troy-mode：引擎的 brief | troy-mode | {{init-date}} |
| R27 | bug 的测试 PR（`[B<n> A/B test]`）在描述里附上一个模型修复：一个补丁，按设计和测试经理的分类结论修复这个 bug，并且只改修复 PR 可以改的文件。打上这个补丁后，这个 bug 的每个测试都通过，其他每个必须通过的测试也仍然通过。模型修复永远不合入：真正的修复由开发工程师在 PR B 里写。 | 硬 | CI；测试经理和代码审查员审查补丁 | troy-mode | {{init-date}} |
| R28 | 每次发布（补丁发布也一样）都先用一个标题为 `[version] Raise the version to <tag>` 的 PR 把项目的版本号提高到这次发布的标签，排在版本测试和发布 PR 之前。这个 PR 只改版本号，而且要改遍存有版本号的每个文件：语言包的构建文件，以及 `.troy-mode/config.toml` 中 `[version] files` 列出的每个文件。其他 PR 都不改版本号；只有这些文件都存有标签对应的版本号时，发布 PR 才能合并。 | 硬 | CI；troy-mode 的发布步骤会开 `[version]` PR | troy-mode | {{init-date}} |
| R29 | Troy 可以不运行部分或全部设备测试场景就验收一个版本。这时验收记录写明每个没运行的场景，这个版本的功能保留原来的状态标签，因为没有人在 Troy 的设备上用过这个版本（R13）。只有之后的设备测试让每个没运行的场景都通过，这些功能才变成“在 Troy 的设备上可用”。 | 流程 | troy-mode：`accept-version` 记录没有运行的场景，并设置状态 | troy-mode | {{init-date}} |
| R30 | 修复一个 bug 需要改动已批准的架构、ADR、接口设计或测试方案时（例如安全审查发现的问题正是 Troy 接受过的风险），由架构师在一次运行里规划所有文档和测试的改动，并在 PR A 之前用一个 `[docs]` PR 承载全部文档改动。这个 PR 改动架构或 Troy 做过的决定时，Troy 只在这个 PR 上决定一次。之后 PR A 包含重现测试和对已有测试的改动，PR B 包含修复。 | 流程 | troy-mode：引擎保证顺序 | troy-mode | {{init-date}} |
| R31 | 功能的测试合入之后，如果某个角色发现其中某个测试有错，要先由测试经理裁定，再改测试或代码，第 5 阶段、第 6 阶段和验收之后都一样；产品经理不能自己决定。测试有错，就在这个功能的 test-fix PR 里修正，PR 描述以这个裁定开头。代码有错：实现合入之前交回开发工程师，合入之后走修 bug 流程。 | 流程 | troy-mode | troy-mode | {{init-date}} |

<!-- template: troy-mode 的规则变更流程把本项目自己的规则加在这里，放在 R 行之后，每条一行，用下一个空闲编号（P01、P02，依此类推），适用范围填 "project"。示例行：| P01 | {{rule}} | {{type}} | {{enforced-by}} | project | {{YYYY-MM-DD}} |。停用的规则保留它的行：规则一栏以“已于 <日期> 停用。”开头，由什么保证一栏写“无”，它的编号不再使用。已有代码违反新检查时，工具的配置为每个违规文件写一行豁免，带注释 baseline: P01，直到清理 PR 修好该文件并删掉这一行。 -->

## 3. 修改记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| 1.0 | {{init-date}} | 初始化，包含来自 troy-mode 的 R01 到 R31。 |
