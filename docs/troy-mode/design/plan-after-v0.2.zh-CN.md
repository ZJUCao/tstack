# 计划：recipe-menu v0.2.0 之后 tstack 的下一批工作

> 本文件是 [`plan-after-v0.2.md`](plan-after-v0.2.md) 的中文镜像，同步自英文版 1.4（2026-12-06）。两者如有出入，以英文版为准。

| | |
| --- | --- |
| 计划 | F17 的第 3 步和第 4 步及 `interrogate` 重放、recipe-menu v0.2.0 回顾得出的七条适用于每个项目的规则（tstack #146 到 #152），以及 tstack issue #145 |
| 版本 | 1.4 |
| 日期 | 2026-12-06 |
| 状态 | Troy 已于 2026-11-30 批准（"全按推荐"），含 D296 到 D303，全部采用推荐答案，按原文的需求文字提议 P1 到 P8，以及 $217.20 到 $424.40 的预算。需求 1.74 记录这些决定；每条 P 随第 6 节写明的那一步落地。1.1 版在第 5.1 节记下 S1 的状态，1.2 版记下 S2 的，1.3 版记下 S3 的，1.4 版记下 S4 的。 |
| 事实来源 | 英文版 [`plan-after-v0.2.md`](plan-after-v0.2.md)。本文件是中文镜像。 |

## 1. 范围

recipe-menu 于 2026-11-29 发布了 v0.2.0，它的回顾提出了一些改动（[回顾报告](https://github.com/ZJUCao/recipe-menu/pull/144#issuecomment-7268694963)）。Troy 选了全部推荐的提议（"全按推荐"）。提议 1 和 6 成了 recipe-menu 自己的规则（P01 的修改和 P02），不需要 tstack 做什么；提议 4 没被选；9d 是三个引擎故障，已是 tstack issue [#145](https://github.com/ZJUCao/tstack/issues/145)。对适用于每个项目的七条提议 2、3、7、8、9a、9b 和 9c，recipe-menu 的架构师（AR6）各提出了执行方式，Troy 在 2026-11-29 每一点都按推荐批准了（[Troy 的批准](https://github.com/ZJUCao/recipe-menu/pull/144#issuecomment-7269098700)），每条都成了一个 tstack issue（#146 到 #152），各是一条新的 R 规则。Troy 还把 F17 的第 3 步（测试行为卡片，D164）、第 4 步（回顾里的 `reflect`，D166）和 `interrogate` 重放（D167）推迟到 v0.2 之后，并在 2026-11-29 决定把它们和这些规则放在一个计划、一个预算里一起安排，好让每个角色的考试用例只跑一次。

**本计划决定什么，不决定什么。** 每个 issue 的规则文字和它的 "How" 都是 Troy 的决定：本计划照写的去构建，不再重问。本计划决定 issue 留给 tstack 的事：这些规则的 R 编号、每条规则给角色的话放在哪里、哪些改动合在一个 PR 里好让用例只跑一次、顺序、#145 的故障、F17 在这批工作里的位置，以及预算。issue 点名了而本计划不改的文件，第 4 节说明原因。

本计划：

1. 列出各项及其 issue 和证据（第 2 节）；
2. 说明各步怎样分组、每条规则给角色的话放在哪里，以及每一步会碰到哪些考试用例（第 3 节）；
3. 对每一项，给出 tstack 在 issue 文字之外要构建的东西，细到另一个代理能根据 issue 和本计划写出测试（第 4 节）；
4. 按顺序给出各步，连同它们的文件、角色、用例、花费、测试和植入的缺陷，以及总预算（第 5 节）；
5. 列出需求文字（第 6 节）、这些 issue（第 7 节）、仍不确定的事（第 8 节）和给 Troy 的决定（第 9 节）。

**为什么单独写一个计划。** 这些项会改动九个功能的设计：F02、F03、F04、F06、F07、F08、F09、F15 和 F18，另外还有 F17 自己的步骤。写成 F17 设计的一节，会把以 pstack 技能为主题的 F17 扩大到七条规则和三个引擎故障；写进每个功能各自的设计，又会把一次批准和一个预算拆散到九份文档里。所以本计划放在各设计旁边，把决定和花费集中在一处；每一步构建时，再把它的改动写进所属功能的设计，和 F17 各步的做法一样（F17 设计第 14 节）。卡片的那行字、`reflect` 和重放仍以 F17 设计为准；本计划只安排它们的顺序。

事实来自仓库的 `d75ca7e`（插件 0.21.0、需求 1.73、指令哈希 `cfdeb6d460d2`）、这次回顾、tstack #145 到 #152、通过 `gh` 读到的 `ZJUCao/recipe-menu` 的 PR 和 issue，以及 `D:\Troy\troy-mode-work\cases\` 里角色考试的用例日志。不需要探测，也没有运行模型：本计划花费 $0。单写 `#<n>` 指 `ZJUCao/recipe-menu` 的 PR 或 issue；tstack 的写作 `tstack #<n>`。

## 2. 各项

| 项 | issue 和 R 编号 | 证据 | 步 |
| --- | --- | --- | --- |
| Troy 回答后就结束的等待 | tstack #145 故障 1 | #144 上的 W6 一直留到下一条 troy-mode 标题评论；#144 合并后 W4 还在 | S1 |
| 完整测试很慢时，角色只跑本 PR 的测试（提议 3） | tstack #147，R26 | `hooks.log: background` 4 次（#130、#151 两次、一次审查）：完整测试要 160 到 167 秒，超过角色每条命令 120 秒的上限 | S2 |
| 留给以后 PR 的审查发现变成后续事项（提议 2） | tstack #146，R25 | 14 个 PR 里有 21 组推后的工作，14 组至今没做，比如 F11-T32 从没检查 `--help` 不向错误流写任何东西（#105） | S3、S4 |
| F17 第 3 步：给 TE1、TE3、TE4 和 TM2 用 `principle-test-behavior-not-implementation` | F17 D164 | F17 设计 2.2：测试查得比它的用例少（#17 到 #89、#105、#117、#119）或多（#105、#115） | S4 |
| 修复要改已批准文档的 bug，用一个计划 PR 规划（9b） | tstack #151，R30 | 修 #145 用了 7 个 PR（#146、#148 到 #152 和变更日志）和两次等 Troy（#144 上的 W6、#146 上的 W2） | S5 |
| 测试合入后发现测试有错，由测试经理裁定（9c） | tstack #152，R31 | #131 在第 5 阶段之后修了 F16-T16，却没有裁定：`brief` 在测试修复 PR 里拒绝 TM4 | S5 |
| `[docs] Change the architecture for B145` 给出 `merged_by: f07` | tstack #145 故障 2 | Troy 把 #146 当作架构 PR 批准（W2），之前 B132 的 #135 也一样 | S5 |
| `brief --task AR6` 只接受下一个 R 编号 | tstack #145 故障 3 | 七条提议都被当作 R25 来写简报 | S5 |
| bug 的测试 PR 附带模型修复，由 CI 施加（提议 7） | tstack #148，R27 | 每个 bug 的 PR A 都审了 3 轮（#136、#151）：不会失败的测试、绑死内部文件布局的测试、任何正确修复都过不了的检查；#151 用模型修复结束了循环 | S6 |
| 版本测试之前用 `[version]` PR 提升版本号（提议 8） | tstack #149，R28 | #139：v0.2 的版本测试里 `--version` 输出 0.1.0；`check-run` 标记了 #141 只改版本号的改动（R16） | S7 |
| Troy 可以不跑部分设备测试场景就接受一个版本（9a） | tstack #150，R29 | Troy 没跑 v0.2-S17 到 v0.2-S19 就接受了 v0.2.0；PM4 本会违反 R13，把状态设成"可在 Troy 的设备上使用" | S8 |
| F17 第 4 步：回顾里的 `reflect` | F17 D166 | F17 设计 2.4：v0.1 的回顾漏掉的四条教训 | S9 |
| F17 的 `interrogate` 重放 | F17 D167 | F17 设计 2.5 | S10 |

不在本计划里：提议 1 和 6，它们在 recipe-menu 里作为项目自己的规则执行；没被选的提议 4；测试行为卡片给 TM1 和 TM7 的那一半（F17 设计 6.3）；以及给 TE2 的卡片（D296）。

## 3. 各步怎样分组

**一步花多少钱。** 角色考试只跑输入有变化的用例：角色的 agent 文件、`common.md`、用例渲染出的简报，以及它们涉及的技能和插件模板（F17 D163、tstack #140）。所以一条规则的价钱取决于它给角色的话写在哪里：

- 写在 `common.md` 里的一行会跑全部十二个用例；
- 写在 agent 文件里的一行会跑这个角色的每个用例，不管它讲的是哪个任务；
- 卡片行或简报里的一句，只跑它所在的任务和场景的用例。

每个用例都是某个功能的一个阶段，只有 te-helper-docs 例外，它是一条规则的测试清理（P01 上的 TE6）：没有哪个用例是 bug、bug 的计划 PR、测试修复 PR、AR4、AR6、AR8、CR2、TM4、TM5 或发布步骤。

**规则给角色的话放在哪里（D297）。** 这些 issue 列出了它们的规则会碰到的 agent 文件，那是 AR6 找到的。本计划把每条规则给角色的话放在它所服务的任务和场景的简报句里，和 F17 的卡片表一样（F17 D162），不改任何 agent 文件，也不改 `common.md`。这样只有 R25 给每次审查的话和 F17 的卡片会碰到用例。改成写进 agent 文件，会跑十个用例，多花 $200.60 到 $401.20（D297）。

**用例缺少的模板。** 用例的项目里没有某个插件模板的副本时，这个模板就算进这个用例（tstack #140）。每个用例项目都有 `progress.md`、`pull-request.md`、`rules.md` 和 `version-test-plan.md` 的副本，所以规则对它们的改动不碰任何用例。没有哪个用例项目有 `device-test-issue.md`、`progress-issue.md` 或 `idea-issue.md`，最早的几个还缺 `summary-for-troy.md`：改其中任何一个，都会让每个用例进考试。没有哪一步打算改它们；某一步发现必须改，就停下问 Troy（第 8 节）。

**每一步碰到哪些用例。**

| 步 | 指令集里的文件 | 输入有变化的用例 |
| --- | --- | --- |
| S1 | 没有：`status.py`、`github.py`、`retro.py`，以及技能两个角色小节以外的部分 | 没有，指令哈希不变 |
| S2 | `checksteps.py`、`brief.py`、`teambrief.py`、`rules.md` | 预计没有：只有 `reports/junit.xml` 显示一次运行超过 100 秒时改动才起作用，而用例的项目里都没有这个文件（recipe-menu 忽略 `reports/`，已在 te-plan-asserts 的提交 `354b317` 上核对） |
| S3 | `progress.md`、`pull-request.md` | 预计没有：每个用例项目都有自己的副本 |
| S4 | `cards.py`、`brief.py`、`rules.md`，以及卡片 `skills/principle-test-behavior-not-implementation/` | te-plan-asserts（TE1，卡片的目标）、tm-test-review（TM2：卡片和 R25）、ar-design-review 和 ar-error-review（AR2：R25）、cr-mock-review 和 cr-test-review（CR1：R25） |
| S5 | `brief.py`、`rulebrief.py`、`rules.md` | 预计没有：每句新话只在 bug、bug 的计划 PR、测试修复 PR、AR4、TM4、TM5 或 AR6 里渲染 |
| S6 | `brief.py`、`checksteps.py`、`pull-request.md`、`rules.md` | 预计没有：新话只在 bug PR A 和 TM5 里渲染 |
| S7 | `rules.md`、`pull-request.md`，以及模板的 `README.md` | 预计没有：`[version]` PR 里没有角色运行，每个用例项目都有自己的副本 |
| S8 | `rules.md`、`version-test-plan.md` | 预计没有 |
| S9 | 没有 | 没有，另有重放 |
| S10 | 没有 PR | 没有 |

所以 S4 的六个用例各只跑一次。别的用例都不跑：开发者的、界面设计师的、te-helper-docs 和 tm-plan-expected 都不跑。每一步都在自己的提交上运行 `troy_exam.py affected --base origin/main`；它点名了上表没列的用例，这一步就停下，带着新数字问 Troy。

## 4. 设计

每条 R 规则的文字、类型和 "How" 都以它的 issue 为准，就是 Troy 批准的样子；测试根据 issue 和本节一起写。本节给出 tstack 补充或定下的东西。

### 4.1 Troy 回答后就结束的等待（tstack #145 故障 1，D301）

**原因。** `status` 从打开的 PR 上 troy-mode 的最后一条评论取等待。当前工作没有打开的 PR 时，只要工作不变，它就沿用进度文件里"Waiting on Troy"的文字（`status.py` 的 `_waiting`）。#144 合并后，`next` 是 `tag`，没有 PR，于是 #144 的 W4 文字一直留着。而 Troy 在聊天里回答的升级，在下一条标题评论出现前一直是该 PR 上 troy-mode 的最后一条评论。

**改动。**

1. 沿用的等待文字里写着 `PR #<n>`，而 PR `<n>` 已经不再打开时，丢掉这条等待。
2. 新的评论标题 `Answer from Troy: <升级的触发原因>`，后面原样附上 Troy 的话。Troy 在聊天里回答升级后，主会话立刻把它发在升级所在的地方：PR，或 bug 的 issue。它是 troy-mode 的标题，所以等待结束；它既不算一轮，也不算 Troy 自己的评论。回顾统计等待时长时，算到它为止。
3. 只在聊天里提出的升级，像现在一样用 `status --waiting ""` 清掉；技能里写明这一点。

**文件。** `troyflow/status.py`、`github.py`、`retro.py`；技能的 "Comments" 和 "Escalation" 小节；F07 设计 8.4 和 9、F18 设计 4。都不在指令集里。

### 4.2 R26：完整测试很慢时角色的检查（tstack #147）

照 issue 写的：时间取自 `reports/junit.xml`（团队读主检出目录里的）；超过 100 秒时，代码任务的简报只给这个 PR 的测试，即名字开头是编号的测试和 PR 改到的测试文件；角色写 `reports/junit-pr.xml`，并在它上面运行不带 `--coverage` 的 `troy-check code --worktree`；简报的报告多一张给主会话的检查清单。tstack 定下：

- **哪些任务。** `checksteps.CODE_TASKS` 里的每个任务：DV1 到 DV5、TE1 到 TE6、TM2 到 TM4 和 CR1。告诉角色这一点的那句话，只在超限时出现在 Task 里。
- **主会话的清单**是简报报告里的新键 `main_checks`，内容是现在的简报给出的语言包完整步骤；技能的 "Local checks" 小节以 10 分钟的时限或在后台运行它们。
- **没有时间就不变。** 没有这个文件，或者不超过 100 秒时，每份简报都和现在一样；文件不存在时报告里加一条说明。

**文件。** `troyflow/checksteps.py`、`brief.py`、`teambrief.py`，一个读 JUnit 时间的模块；技能的 "Local checks" 和 "Running a role" 小节；`troy-mode/templates/rules.md` 及其镜像（R26 那一行）；F07 设计 6.1 和 16、F03 设计 8.3。

### 4.3 R25：后续事项（tstack #146）

照 issue 写的，包括其中 Troy 的决定 D1 到 D3：在审查意见之外的 `Outside this PR:` 一块、编号 `#<PR>.<n>`、后面 PR 的 Why 里由审查者核对的 `Follow-ups:` 一行、`Follow-up dropped:` 标题、给后面功能的备注接手、`status`、进度文件和回顾里的列表，以及发布测试之前处理掉仍打开的后续事项。tstack 分两步构建：

- **S3，引擎和技能。** `followups.py` 从 troy-mode 的审查评论里读这一块。列表放在 GitHub 上：Troy 电脑上保存的任何东西都只是 `status` 能从 PR 评论重建的视图，和进度文件一样（F07 D58）。它改动 `status.py`、`progress.py`、`retro.py`、`releases.py`（发布测试之前处理仍打开的后续事项的发布步骤）、`notecmd.py`、`github.py`、`issuedata.py`、`cli.py`；技能的 "Comments"、"One stage" 第 5 步、"Retrospective" 和 "Version release" 小节，以及新的 "Follow-ups" 小节；还有进度和 PR 描述模板。到 S4 之前，审查没写这一块，就没有后续事项。
- **S4，审查者的话。** 每个审查任务 AR2、AR8、CR1、CR2 和 TM2 在简报里加一句，不写进 agent 文件（D297）："List the work that you leave to a later PR under `Outside this PR:` after your findings, one line each with the change, the file and line or the section, and the role that makes it; never as a finding. For each follow-up that Input names as done by this PR, check that it is done; one that is not is a blocking finding." 之后各轮的 Input 里带上这个 PR 已记录的后续事项，标为"already recorded"。R25 那一行在规则完整时，随 S4 落地。

recipe-menu 升级后，在它那边一次性记下 14 组旧的未完成工作（issue 的 D3）；tstack 不为它们做什么。

### 4.4 F17 的测试行为卡片（F17 D164），以及提议 7（D296）

**卡片**就是 F17 设计第 6 节给出的 F17 第 3 步：卡片表里给 TE1、TE3、TE4 和 TM2 各一行，用它第 6.1 节的那行字；目标是 te-plan-asserts，tm-test-review 不能变差；还有它的停止规则：te-plan-asserts 的基准在 `main` 上 5 次全过，说明陷阱不在，卡片不合并，要先做一个新用例，花费另请 Troy 决定（F17 设计 6.2）。它和 R25 给审查者的话同在 S4，好让 tm-test-review 只跑一次（D298）。卡片没达到目标，就像爬坡的一次尝试那样整个撤回（F16 设计 8.3）；其余五个用例不变差时，R25 的话保留。

**提议 7 不进第 3 步（D296）。** 按 Troy 在 tstack #148 里批准的，模型修复是 bug 测试 PR 里由 CI 施加的补丁，是一条硬性规则，不是卡片。它给角色的话只在 bug PR A 和 TM5 里渲染，没有用例覆盖，所以并进 S4 只会把一个 $0 的改动绑在 S4 的考试和它的停止规则上。它是 S6。给 TE2 的卡片要等有了 TE2 用例再加，就像 TM1 那一半要等 TM1 用例一样（F17 D170）：#136 和 #151 就是能做成用例的实例。

**文件。** `troyflow/cards.py`、`brief.py`；需求 4.1（F17 的 P3）。

### 4.5 R30、R31，以及 tstack #145 的另外两个故障（D300、D302）

**R30：修复要改已批准文档的 bug，用一个计划 PR（tstack #151）。** 照 issue 写的：TM5 的第三种结论；AR4 在 `troy-mode/b<n>-plan` 上做的规划，含 ADR、架构改动和给 Troy 的三个选项；IF2 和 TM1 在同一分支上，AR2 审查，IF3 回答；在完成的 PR 上只问 Troy 一次；PR A 含复现测试和改过的现有用例；然后是 PR B。tstack 定下：

- **给角色的话**放在 bug 各场景的简报句里（D297）：TM5 的第三种结论；计划 PR 里的 AR4、IF2、TM1、AR2 和 IF3；PR A 里 TE2 对现有用例的改动。不改任何 agent 文件。issue 里可选的 CR2 改动不做：CR2 的发现本来就交给 TM5，而 TM5 现在会点名文档。
- **计划 PR 的标题**说明是否由 Troy 决定：规划改架构时是 `[docs] Change the architecture for B<n>`，它等 Troy（W2，D300）；否则是 `[docs] Change the documents for B<n>`，AR2 审查后由 troy-mode 合并，除非它推翻了 Troy 的某个决定：那时照 issue 说的，以 W6 等待。
- **引擎。** `brief` 允许 AR4、IF2、TM1、AR2 和 IF3 在 bug 的计划 PR 里运行，计划 PR 打开时拒绝 TE2；`status` 在 PR A 之前给出计划 PR；troy-check 的 `DOCS_SUMMARIES` 要求计划 PR 有 R22 的摘要。

**R31：测试合入后发现测试有错，由测试经理裁定（tstack #152）。** 照 issue 写的：第 4 阶段合并后，在功能的测试修复 PR 里允许 TM4，已接受的功能也一样，用 issue 给出的 TM4 句子和实现合并之后的那句；记录在 TM4 的 Summary、`status --note` 和测试修复 PR 的 Why 里。issue 里对 agent 文件中 TM4 "When" 的改动不做（D297）：简报里那句话说明了是谁提出的。

**#145 故障 2：谁批准架构改动 PR（D300）。** 对 `[docs] Change the architecture for <ID>`，`<ID>` 是功能或 bug 时，`status` 给出 `merged_by: troy`；P 规则的保持 `f07`，因为 Troy 在规则的提议里已经批准了那个改动（F09 D82）。R30 已经让 bug 的计划 PR 成为 Troy 的唯一一次决定；D300 在需求变更流程里也这样做：AR4 的架构改动直接进它自己的 PR，由这个 PR 等 Troy（W2），取代之前的升级消息。产品经理的等待 W2 变成"架构，以及 Troy 已批准的规则之外对它的每次改动"。

**#145 故障 3：临时 R 编号（D302）。** 给每个项目的规则跑 AR6 时，接受从下一个空闲 R 编号起的任何编号，Task 加上："<ID> is a provisional ID for this proposal; tstack gives the rule its ID when it builds it." 技能给一次回顾里的每条提议依次分配各自的临时编号，tstack issue 的标题写提议。比下一个空闲编号小的 R 编号必须在表里，和现在一样。

**文件。** `troyflow/brief.py`、`rulebrief.py`、`state.py`、`nextstep.py`；`troycheck/summary.py`；`troy-mode/roles/product-manager.md`（W2、W6）；技能的 "Bug fix"、"Security review" 第 5 步、"Failures and bugs"、"Requirement change"、"Side PRs"、"Merging" 和 "A rule for every project" 小节；`rules.md` 及其镜像（R30 和 R31 的两行）；指南第 03、06 和 08 页；F04、F07（8.6、8.7、11.1、11.2）和 F09（D83）设计；需求 3.3、5.2、5.3 和 5.7（P2、P3、P4、P7）。

### 4.6 R27：模型修复（tstack #148）

照 issue 写的：TE2 在仓库外的副本里修好 bug，存成 `reports/model-fix.patch`；主会话把补丁放进 PR 描述的 `## Model fix` 一节，每轮更新；每个语言包的 CI 任务新增一步，对 `[B<n> A/B test]` 标题，用 `troy_check.py model-fix` 从描述里写出补丁、施加、跑测试、再撤回；`troy-check code --model-junit` 在 bug 的测试 PR 没有补丁、没有运行、这个 bug 的测试失败，或某个必须通过的测试失败时失败；R20 跳过补丁那一块；TM2 和 CR1 再跑一遍补丁，设计留有选择时，再试另一种修法。tstack 定下：

- **给角色的话**放在 bug PR A（TE2、TM2、CR1）和 TM5 的简报句里，TM5 说明模型修复必须做到什么（D297）。不改 agent 文件。
- **语言包的 CI 任务**在 `troy-mode/lang/python/` 和 `troy-mode/lang/cpp/` 里改动，不在指令集里；项目通过升级拿到它们和 troy-check 的新命令。改过自己 `troy-mode.yml` 的项目手工解决冲突，和 issue 说的一样。

**文件。** `troycheck/modelfix.py`（新）、`cli.py`、`testpolicy.py`、`markers.py`；两个语言包的 `workflow-job.yml` 和 README；`troyflow/brief.py`、`checksteps.py`；`pull-request.md` 及模板 README；`rules.md`；技能的 "Bug fix" 小节；指南第 04 和 08 页；F02、F03 和 F07 设计；需求 5.3（P3）。

### 4.7 R28：`[version]` PR（tstack #149）

照 issue 写的：版本文件（语言包的构建文件和配置里的 `[version] files`）、`[version]` PR 类型、troy-check 的 `version.py` 及它的三项检查、R16 新的执行者、在版本测试之前（补丁版本也一样）的发布步骤 `version`，以及引擎的 `raise-version`，不跑角色，也不审查。tstack 不再定别的；没有角色的话改变，所以不跑用例。C/C++ 骨架加上 `VERSION 0.1.0`，新的 C/C++ 项目就有了版本文件；已有的项目没有它，就在第一次发布时失败，直到一个 `[refactor]` 加上它，和 issue 说的一样。

**文件。** troy-check：`titles.py`、`classify.py`、`pr_rules.py`、`config.py`、`cli.py`、`version.py`（新）和 `config.default.toml`；troyflow：`releases.py`、一个 `raise-version` 模块、`cli.py`；`troy-mode/lang/cpp/CMakeLists-project.txt` 和语言包的 README；技能的 "Version release" 小节和 `product-manager.md`（PM4）；`rules.md`、模板 README 和 `pull-request.md`；F02、F03、F06、F07 和 F08 设计；需求 5.5 和 R16（P1、P5）。

### 4.8 R29：不跑部分设备测试场景就接受（tstack #150）

照 issue 写的：`accept-version --not-run <IDs>|none` 和 `--notes-zh-file`，由引擎写状态，Troy 接受评论里的 `Not run:` 一行，`release.unticked` 和 `release.not_run`，Troy 要求时的后续设备测试及 `--device-test --ran`，以及 `status`、进度文件和回顾里的列表。tstack 定下：

- 后续设备测试打开的**清单**由 `issuetext.py` 渲染。`device-test-issue.md` 不改：没有哪个用例项目有它的副本，改它会让每个用例都跑（第 3 节）。
- **PM4** 不再改状态，保留给 Troy 的报告，写在没有用例会读的 `product-manager.md` 里。

**文件。** troyflow：`acceptversion.py`、`cli.py`、`versions.py`、`releases.py`、`status.py`、`github.py`、`issuesync.py`、`issuetext.py`、`issuedata.py`、`retro.py`、`progress.py`；`product-manager.md`（PM4、W4）；技能的发布步骤和新的 "Later device test" 部分；`rules.md` 和 `version-test-plan.md` 及其镜像；指南第 05 到 08 页；F08 和 F15 设计；需求 3.3 和 5.5（P2、P5）。

### 4.9 回顾里的 `reflect`（F17 D166）

照 F17 设计第 8 节原样：`retro --tag <tag> --digest`，`reflect` 的三个视角和它的综合者作为只读子代理，troy-mode 对它们输出的分流，以及作为检查的 v0.1 记录重放：提议点出 v0.1 回顾漏掉的四条教训中至少两条，就算通过。它排在同样改 `retro.py` 的 S3 和 S8 之后。F17 的 P3 把 `reflect` 那一行写进需求 4.1，它的 P5 和本计划的 P5 一起改 5.5 的第 6 项。

### 4.10 `interrogate` 重放（F17 D167）

照 F17 设计第 9 节原样：`interrogate` 的对手们在临时副本里对 F15 设计 1.0 和 F14 设计 1.0 发起挑战，不写 GitHub。经过核实的发现点出 #118 的行尾问题或 #103 的两种文件布局之一，就算通过。不通过就没有 PR；通过了，由 F17 后来的一个 PR 加上它，花费另请 Troy 决定。

## 5. 各步

### 5.1 顺序和花费

除了作为探测的 S10，每一步是一个 PR、一个提交。S1 最先。S2 到 S8 每一步都改指令集（至少改规则模板），所以一次一个，每个都要等没有别的这种 PR 打开（F17 设计 12.4）。S9 跟在 S8 后面。S10 可以在任何一步旁边并行，用自己的会话。每个代码 PR 合并时从 0.21.0 起提升插件的次版本号；S1 是修复，提升补丁号到 0.21.1。R 编号现在就按 issue 顺序定下（D299）。

| 步 | 内容 | 项 | 简报有变化的角色 | 重跑的用例 | 考试，低 | 考试，高 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | Troy 回答后就结束的等待 | #145 故障 1 | 无 | 无 | $0 | $0 | 已在 tstack PR #154 构建（插件 0.21.1）：已编写并经测试检查，花费 $0；还没有在真实项目上用过 |
| S2 | 完整测试很慢时角色的检查 | R26（#147） | 每个代码任务，只在超过 100 秒时 | 无 | $0 | $0 | 已在 tstack PR #156 构建（插件 0.22.0）：已编写并经测试检查，花费 $0，没有考试用例受影响；还没有在真实项目上用过 |
| S3 | 后续事项：引擎和技能 | R25（#146）第 1 部分 | 无 | 无 | $0 | $0 | 已在 tstack PR #158 构建（插件 0.23.0）：已在引擎和技能里编写并经测试检查，花费 $0，没有考试用例受影响；S4 之前审查者不会写这个块；还没有在真实项目上用过 |
| S4 | 审查和测试的简报 | F17 第 3 步、R25 第 2 部分 | TE1、TE3、TE4、TM2、AR2、AR8、CR1、CR2 | te-plan-asserts（目标）、tm-test-review、ar-design-review、ar-error-review、cr-mock-review、cr-test-review | $187.20 | $374.40 | 已在 tstack PR #160 构建（插件 0.24.0）：已编写，并经测试和角色考试 2026-12-01-2 检查（te-plan-asserts 从 5 次中 3 次到 5 次中 5 次，tm-test-review 从 5 次中 4 次到 5 次中 5 次，四道架构师和代码审查考题不变差），花费 $273.79；还没有在真实项目上用过 |
| S5 | bug 的计划 PR、测试修复裁定、架构批准、临时 R 编号 | R30（#151）、R31（#152）、#145 故障 2 和 3 | TM4、TM5、AR4，bug 上的 IF2、IF3、TM1、AR2，TE2、AR6 | 无 | $0 | $0 | 未开始 |
| S6 | 模型修复 | R27（#148） | bug PR A 上的 TE2、TM2、CR1，TM5 | 无 | $0 | $0 | 未开始 |
| S7 | `[version]` PR | R28（#149） | 无 | 无 | $0 | $0 | 未开始 |
| S8 | 不跑部分设备测试场景就接受 | R29（#150） | 无 | 无 | $0 | $0 | 未开始 |
| S9 | 回顾里的 `reflect` 及其重放 | F17 第 4 步 | 无 | 无，另有重放 | $15.00 | $25.00 | 未开始 |
| S10 | `interrogate` 重放 | F17 D167 | 无 | 无，不通过就没有 PR | $15.00 | $25.00 | 未开始 |

**这些数字。**

- **S4。** 基准重新跑的首轮是每个用例 10 次运行加一次 $2.00 的评分。来自用例日志的每次运行花费：ar-design-review $2.81、ar-error-review $2.98、cr-mock-review $2.03、cr-test-review $2.87。日志里没有 te-plan-asserts 或 tm-test-review 的运行，所以这两个用考试 2026-11-17-2 的中位数 $4.42 和 $2.41，和 F17 设计 6.2 一样。首轮：$46.20 + $26.10 + $30.10 + $31.80 + $22.30 + $30.70 = $187.20；第二轮翻倍：$374.40。考试自己的估算对没有日志的两个用例用试点的中位数，首轮为 $144.90；它的护栏在 1.5 倍处暂停，Troy 对本计划的同意覆盖这次暂停，上限 $374.40。
- **S9 和 S10。** F17 设计 8.3 和 9：各约 $15 到 $25；S10 约 $20，两个设计各两个对手，每个约一次 AR2 运行（$2.79 到 $2.95），再加核实的运行。
- **其余各步**不碰任何用例（第 3 节），所以在它们改指令集的地方，考试花费 $0。

### 5.2 测试和植入的缺陷

每一步都按 tstack 的构建流程：先由另一个代理根据 issue 和本计划写测试，每个测试先在旧代码上跑，数字写进 PR 描述；然后逐个植入缺陷，每个都必须让某个测试失败。每条规则的那一步还要更新那些把 R24 当作最后一行 R 规则的测试。

| 步 | 测试覆盖 | 植入的缺陷包括 |
| --- | --- | --- |
| S1 | 沿用的等待点名的 PR 已不再打开时被丢掉，PR 还开着或没点名 PR 时保留；`Answer from Troy:` 结束等待，既不算一轮也不算 Troy 的评论；它之后再出现 `Waiting for Troy:` 时重新等待；回顾的等待时长算到它为止 | PR 还开着就丢掉等待；把回答当成 Troy 的评论；troy-mode 自己的标题里漏了它；回答结束了另一个 PR 上的等待；时长一直算到下一条标题 |
| S2 | 时间取自 `reports/junit.xml`，团队取主检出目录的；没有文件就给完整测试并加说明；正好 100 秒时简报不变，超过时只给按编号和改动文件挑出的本 PR 测试；`reports/junit-pr.xml` 和不带 `--coverage` 的 `troy-check code --worktree`；`main_checks` 含完整步骤；非代码任务不变 | 把 `>` 写成 `>=`；把角色自己的报告当成时间；让角色写 `reports/junit.xml`；角色保留覆盖率；`main_checks` 漏了一步；团队读自己工作树里的报告 |
| S3 | 从审查评论里读出这一块，按发布顺序编号为 `#<PR>.<n>`；`Follow-ups:` 一行在合并时关闭它们，点名的编号对不上任何打开的后续事项时报告；`Follow-up dropped:` 和备注接手；`status`、进度文件那一行，以及 `retro` 的新开、关闭、放弃和仍打开；有仍打开的后续事项时，发布测试之前的发布步骤；`retro` 列出这一块以外的推后措辞 | 把这一块之后的审查意见当成后续事项；编号按轮次而不是按 PR 计；PR 没合并就关闭；把已放弃的列为打开；有仍打开的后续事项却跳过发布步骤 |
| S4 | F17 设计 12.2 的第 3 行：卡片只给 TE1、TE3、TE4 和 TM2，TM1 的简报不变；R25 的句子只在 AR2、AR8、CR1、CR2 和 TM2 里；之后各轮的 Input 里带上已记录的后续事项 | 卡片出现在 TM1 或 TE6 的简报里；漏了 TE3；R25 的句子出现在作者的简报里；AR8 或 CR2 里缺这句；缺"already recorded"标记 |
| S5 | TM5 的第三种结论；bug 的计划 PR 里允许 AR4、IF2、TM1、AR2 和 IF3，计划 PR 打开时拒绝 TE2；`status` 在 PR A 之前给出计划 PR；`... architecture for F12` 和 `... for B145` 的 `merged_by` 是 troy，`... for P03` 和 `[docs] Change the documents for B145` 是 f07；第 4 阶段之后的测试修复 PR 里允许 TM4，已接受的功能也一样，第 4 阶段之前和不带标题的第 6 阶段拒绝；AR6 把下一个及之后的 R 编号当临时编号接受，拒绝它之前的空缺 | 计划 PR 打开时允许 TE2；P 规则的 PR 给出 troy；第 4 阶段之前允许 TM4；`next` 跳过计划 PR；接受了下一个编号之前的空缺；已有规则上出现临时编号的句子 |
| S6 | issue 的测试：`model-fix` 从描述里写出补丁，拒绝源码和依赖以外的路径；`--model-junit` 在它的四种情况下都失败；R20 跳过这一块；简报句只在 bug PR A 里 | 施加补丁后不撤回；接受源码以外的路径；没有运行时 `--model-junit` 却通过；PR B 的简报里出现这句 |
| S7 | issue 的测试：`[version]` PR 改了非版本行、漏了文件或降低版本时失败；有文件过时的发布 PR 失败；别的 PR 改版本时失败；R16 只对 `[version]` PR 的版本行不吭声；文件已是标签版本时跳过这一步；`raise-version` 报告仍有旧版本号的其他文件 | 拿 `v0.2.0` 和 `0.2.0` 比较；和版本一起加的依赖被放过；R16 对 `pyproject.toml` 的每次改动都不吭声；这一步排在版本测试之后；补丁版本没有这一步 |
| S8 | issue 的测试：`--not-run` 拒绝不属于 Troy 的场景编号和只有一种语言的备注；两种语言的结果格；只有没有未跑的场景时才提升状态；后续设备测试的清单和它的那一行；`device-test-issue.md` 不变 | 有场景没跑就提升状态；中文备注照抄英文；把旧行当新格式读；清单列出所有场景 |
| S9 | F17 设计 12.2 的第 4 行 | F17 设计 12.2 的第 4 行 |

不在 `ZJUCao/troy-mode-trial` 上试用：用例碰得到的地方由角色考试检查角色的简报，测试检查引擎和 troy-check，S9 的重放检查回顾（和 F17 D169 的选择一样）。每一步第一次真正使用是在 recipe-menu 的 v0.3。

### 5.3 等待，以及 Troy 批准什么

- **Troy 对本计划说同意**，就批准 D296 到 D303、P1 到 P8 和预算：每步最多到它的高数字，合计 $424.40。某一步的花费会超过它的高数字，或者它的 `affected` 点名了第 3 节没列的用例，这一步就停下，带着新数字问 Troy。S4 的停止规则（第 4.4 节）不在这个预算里：新用例的花费另请 Troy 决定。
- **S1 最先做，依据 Troy 2026-11-22 对小问题按推荐选项去做的长期同意**：它修一个引擎故障，花费 $0，不需要需求文字，也不碰指令集。
- **Troy 已于 2026-11-30 批准本计划**（"全按推荐"）。本计划的 PR 记录这次批准：需求 1.74 写入这些决定；F17 设计 1.3 在第 12.4 节指向本计划，说明第 3、4 步和重放的安排。每条 P 随第 6 节写明的那一步落地，每个 issue 随完成它那条规则的 PR 关闭。
- **状态。** 每一步之后，需求 7.2 写明它做到哪一步，比如 S5："bug 的计划 PR、测试经理对测试修复的裁定和 Troy 对架构改动 PR 的批准已写好，并经测试检查；尚未在真实项目上使用。"只有 recipe-menu 用过之后，那一行才写"已在真实项目上使用"。本计划自己的状态列跟着每一步更新。

### 5.4 预算

| | 低 | 高 |
| --- | --- | --- |
| S4，卡片和 R25 那句话的角色考试 | $187.20 | $374.40 |
| S9，`reflect` 的重放 | $15.00 | $25.00 |
| S10，`interrogate` 重放 | $15.00 | $25.00 |
| S1 到 S3、S5 到 S8 | $0 | $0 |
| 合计 | $217.20 | $424.40 |

超过 Troy 的 $60 线，所以要 Troy 同意。其中 F17 的第 3 步、第 4 步和重放占 $102.30 到 $194.60（F17 设计 12.1，重放的"约 $20"按 $15 到 $25 计）；R25 给审查者的话另加 $114.90 到 $229.80，即架构师和代码审查者的四个用例。选 D297 的 B（写进 agent 文件），合计会是 $417.80 到 $825.60。

## 6. 需求文字（提议）

F17 已批准的提议 P3（需求 4.1 的各行）和 P5（5.5 的第 6 项）按 F17 设计第 11 节随 S4 和 S9 落地，这里不再重复。状态的改动不算需求改动。本计划的提议：

| # | 位置 | 提议的文字 | 决定 | 随哪步落地 |
| --- | --- | --- | --- | --- |
| P1 | 第 6 节，规则表 | 新增七行 R25 到 R31，每行用 Troy 在对应 issue（tstack #146 到 #152）里批准的英文规则、类型和执行者，把临时的"R25"换成它的编号（D299）。R16 的执行者改为："架构师。CI 会标出所有依赖文件的改动，`[version]` PR 对版本号那一行的改动除外（R28）。" | D299 | 每行随它那一步；R16 随 S7 |
| P2 | 3.3 第 2 项和第 4 项 | 第 2 项："每个项目的总体架构，以及之后对它的每次改动，Troy 已批准的规则里已含的改动除外（5.8）。" 第 4 项加上："Troy 可以不跑自己的部分场景就接受一个版本；这时它的功能保持原状态，直到 Troy 要求的后续设备测试让这些场景都通过（R29）。" | D300、R29 | S5 和 S8 |
| P3 | 5.3 | 第 2 步加上："它在 PR 附带、由 CI 施加的模型修复上通过（R27）。" 第 3 步之后新增一段："修复一个 bug 需要改已批准的文档时，由架构师在一次运行里规划所有文档和测试的改动，并在 PR A 之前用一个文档 PR 承载它们。这个 PR 改架构或 Troy 做过的决定时，Troy 只在这个 PR 上决定一次（R30）。" | R27、R30 | S6 和 S5 |
| P4 | 5.2：架构师检查清单之后，以及"有争议的测试" | 新增一段"后续事项"："审查把留给以后 PR 的工作和审查意见分开列出。troy-mode 把每一项记为后续事项，直到某个已合并的 PR 点名它、一条给后面功能的备注接手它，或者 troy-mode 写明理由放弃它（R25）。" "有争议的测试"改为："由开发者或审查者提出，包括在功能的测试合入之后。测试经理在测试或代码改动之前裁定（R31）。" 其余不变。 | R25、R31 | S4 和 S5 |
| P5 | 5.5 | 版本测试之前新增一项："每次发布先用一个 `[version]` PR 把项目的版本提升到它的标签（R28）。" 第 3 项加上："Troy 可以不跑部分场景就接受；接受记录列出这些场景（R29）。" 第 6 项在 F17 的 P5 基础上加上："发布测试之前，troy-mode 处理掉仍打开的后续事项，回顾列出它们（R25）。" | R25、R28、R29 | S3、S7、S8 |
| P6 | 5.6，"每个阶段"那一行 | 运行什么："当前功能的测试。完整测试超过 100 秒时，角色只跑本 PR 的测试，完整测试由主会话来跑（R26）。" | R26 | S2 |
| P7 | 5.7 第一项 | 加上："架构的改动以它自己的 PR 等 Troy，Troy 像 3.3 那样批准它。" | D300 | S5 |
| P8 | 7.2，F02、F03、F04、F07、F08 和 F15 的描述 | 每个加一句并注明规则或决定：F02，`[version]` 检查和模型修复检查（R27、R28）；F03，语言包的模型修复步骤和 C/C++ 的版本（R27、R28）；F04，规则给角色的话经由简报传达（D297）；F07，Troy 回答后就结束的等待（D301）、后续事项（R25）、完整测试很慢时角色的检查（R26）、bug 的计划 PR（R30）、测试修复的裁定（R31）、Troy 对架构改动 PR 的批准（D300）和临时 R 编号（D302）；F08，`[version]` PR 和不跑部分场景就接受（R28、R29）；F15，后续设备测试的清单（R29）。 | 全部 | 各随其步 |

需求的其他文字都不改。

## 7. 来自这次回顾的 issue

| issue | 提议 | R 编号 | 步 |
| --- | --- | --- | --- |
| [tstack #145](https://github.com/ZJUCao/tstack/issues/145) | 9d，三个引擎故障 | 无 | S1、S5 |
| [tstack #146](https://github.com/ZJUCao/tstack/issues/146) | 2，后续事项 | R25 | S3、S4 |
| [tstack #147](https://github.com/ZJUCao/tstack/issues/147) | 3，完整测试很慢时角色的检查 | R26 | S2 |
| [tstack #148](https://github.com/ZJUCao/tstack/issues/148) | 7，模型修复 | R27 | S6 |
| [tstack #149](https://github.com/ZJUCao/tstack/issues/149) | 8，`[version]` PR | R28 | S7 |
| [tstack #150](https://github.com/ZJUCao/tstack/issues/150) | 9a，不跑部分场景就接受 | R29 | S8 |
| [tstack #151](https://github.com/ZJUCao/tstack/issues/151) | 9b，改文档的 bug 用一个计划 PR | R30 | S5 |
| [tstack #152](https://github.com/ZJUCao/tstack/issues/152) | 9c，测试合入后测试经理的裁定 | R31 | S5 |

recipe-menu 的会话在 2026-11-30 04:51 UTC 开了 #146 到 #152，每条提议一个；本计划没有开任何 issue。提议 1 和 6 在 recipe-menu 里作为 P01 的修改和 P02 执行，用的是 `.github/workflows/project-rules.yml`，所以 tstack 不为它们改动。

## 8. 仍不确定的事

- **te-plan-asserts 的陷阱在 `main` 上是否还在。** 它的基准在考试 2026-11-17-2 里、在较旧的哈希上过了 5 次中的 4 次。如果 S4 的考试里它的基准 5 次全过，卡片就不合并，要先用 v0.2 的测试做一个新用例，花费届时由 Troy 决定（F17 设计 6.2）。
- **一次考试里两个改动。** S4 在 tm-test-review 上同时测卡片和 R25 的话。这个用例变差时，不另做一次考试就分不清原因；另做一次约多花 $26 到 $52，会先问 Troy。
- **S4 的数字**来自较旧哈希上的考试的中位数；实际花费可能不同，由护栏和高数字限住。
- **$0 各步上的 `affected`。** 本计划读了 `brief.py`、用例和用例项目的模板，预计不碰任何用例。以每一步提交上这个工具的结果为准。某一步必须改用例缺少的模板（第 3 节）时，会让每个用例都跑，或者先要让考试不算没有角色读的模板，那是对考试框架的改动，最近三次那样的锚点验证花了 $11.11 到 $12.40。
- **这些 issue 的规模。** R25、R29 和 R30 各要碰十个以上的文件；某一步如果为了便于审查需要拆成两个 PR，考试不变。
- **C/C++ 里的模型修复**（给副本打补丁再重新构建）还从没跑过；recipe-menu 是 Python 项目。
- **第一次真正使用**每一步，是在 recipe-menu 的 v0.3；在那之前，每一步由测试检查，S4 还有角色考试。

## 9. 给 Troy 的决定

Troy 于 2026-11-30 按推荐批准了每个决定（"全按推荐"）。

| 编号 | 问题 | 选项 | 推荐并已批准 |
| --- | --- | --- | --- |
| D296 | 提议 7 的模型修复要不要并进 F17 的第 3 步？TE2 要不要测试行为卡片？ | A：不并：模型修复按 Troy 在 tstack #148 里批准的做成 S6，是由 CI 施加的补丁，它的话不碰任何用例；TE2 的卡片等有了 TE2 用例再加（F17 D170）。B：A，再加上现在就给 TE2 卡片，先用 #151 第 1 轮做一个 TE2 用例，多花约 $72 到 $118。C：把模型修复放进 S4。 | A。按 #148，模型修复是对每个 bug 测试 PR 的硬性检查，不是卡片，所以不需要考试；放进 S4 只会让它等 S4 的考试和停止规则。B 在卡片还没在 S4 里证明它能改变测试工程师之前，就先为一个 TE2 用例付钱。 |
| D297 | 规则给角色的话放在哪里？ | A：放在每条规则所服务的任务和场景的简报句里，和 F17 的卡片表一样；不改任何 agent 文件，也不改 `common.md`。跑六个用例：连卡片 $187.20 到 $374.40。B：放进 issue 列出的 agent 文件：架构师、代码审查者、测试经理、测试工程师和界面设计师的，于是跑十个用例：连卡片 $387.80 到 $775.60。 | A。Troy 为 F17 批准过同样的理由（D162）：角色在需要的地方读到这些话，只跑那些任务的用例。新话大多是给 bug、测试修复或发布的，没有用例覆盖，写进 agent 文件只会去跑它们改变不了的用例，比如每轮约 $125 的 tm-plan-expected。 |
| D298 | F17 的卡片和 R25 给审查者的话放在同一个 PR 里吗？ | A：是，S4，这样 tm-test-review 只跑一次；卡片没达到目标就撤回，其余用例不变差时保留 R25 的话。B：分成两个 PR，卡片在先：tm-test-review 跑两次，多花 $26.10 到 $52.20，每个改动单独测。 | A。Troy 要求每个角色的用例只跑一次。两个改动碰的是 TM2 简报的不同部分，只有 tm-test-review 同时看到两者。 |
| D299 | 七条规则用哪些编号？ | A：现在就按 issue 顺序定为 R25 到 R31：#146 R25、#147 R26、#148 R27、#149 R28、#150 R29、#151 R30、#152 R31。B：每条规则合并时取下一个空闲编号。C：七条共用一个编号，分成带字母的几部分。 | A。编号在构建前就知道，所以每个 PR、测试和相互引用（比如 R16 提到的 R28）只写一次。B 让编号取决于合并顺序。C 打破了规则表一行一条规则的做法。 |
| D300 | 谁批准 `[docs] Change the architecture for <ID>` PR？（tstack #145 故障 2） | A：Troy，作为它自己的 PR（W2），取代它之前的升级消息，需求变更流程里也一样；功能或 bug 的，`status` 给出 `merged_by: troy`，P 规则的保持 `f07`，因为 Troy 在规则的提议里已经批准（F09 D82）。B：bug 的计划 PR 由 Troy 批准，和 R30 说的一样；但需求变更流程保留它的升级（W6），由 troy-mode 合并它的 PR。C：两者都要，先升级再批准 PR，就像 #144 和 #146 那样。 | A。R30 已经让 bug 的 PR 成为 Troy 的唯一一次决定；A 让需求变更也只等一次，看的是写好的 ADR 和 R22 检查过的摘要。recipe-menu 已经把两个 bug 的架构 PR 都当作 Troy 的来批准（#135 和 #146 上的 W2）。C 是一个决定等两次。 |
| D301 | Troy 在聊天里回答后，等待怎样结束？（tstack #145 故障 1） | A：主会话在升级所在的地方发 `Answer from Troy: <触发原因>`，附 Troy 的话；沿用的等待点名的 PR 已不再打开时丢掉。B：`status --answered` 在本机清掉等待，不发评论。C：只修已合并 PR 的情况；已回答的升级像现在一样等下一条标题。 | A。这样回答就留在 GitHub 上，任何会话都看得到，回顾统计的等待时长也到它为止。B 除了一台电脑上的进度文件，什么记录也不留。C 让 #144 那种 W6 的情况照旧。 |
| D302 | 一次回顾里有多条适用于每个项目的规则时，AR6 怎样写简报？（tstack #145 故障 3） | A：临时 R 编号：AR6 接受从下一个空闲编号起的任何 R 编号，简报说明这是临时编号。B：用点名提议的条目，比如 `retro-v0.2.0-2`。C：一次 AR6 运行处理一次回顾的所有提议。 | A。它保持条目的写法不变，又让每份简报和 issue 有自己的编号；issue 的标题写提议，正式编号由 tstack 给出，就像 D299 现在做的那样。B 给 `brief` 加一种新条目。C 把不相关的提议混在一份报告里，违反 F09"一次一条规则"。 |
| D303 | 这批工作怎样落地、怎样检查？ | A：按第 5.1 节的顺序分十步，S2 到 S8 一次一个，S10 并行；每个 PR 一个提交，先由另一个代理根据 issue 和本计划写测试，再植入缺陷；不试用；Troy 的一次同意覆盖 $217.20 到 $424.40，S1 依据长期同意先做。B：每个 issue 一个 PR，R25 合成一个 PR：tm-test-review 跑两次，多花 $26.10 到 $52.20。C：A，再在 `ZJUCao/troy-mode-trial` 上试用 S5 和 S6，约多花 $35 到 $50。 | A。只有 S4 碰到用例，它的六个用例各跑一次；其余每一步由测试检查，第一次真正使用是在 recipe-menu 的 v0.3。C 的试用会先在样例项目上展示 bug 路径和模型修复，代价是测试和考试本不需要的角色运行。 |

## 10. 修改记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| 0.1 | 2026-11-30 | 初稿，含 D296 到 D303、需求文字提议 P1 到 P8 和预算，交给 Troy。它按 Troy 2026-11-29 的批准构建 tstack #146 到 #152。 |
| 1.0 | 2026-11-30 | Troy 批准（"全按推荐"）：D296 到 D303 全部采用推荐答案，P1 到 P8 按原文，预算 $217.20 到 $424.40。需求 1.74 记录这些决定，F17 设计 1.3 指向本计划。 |
| 1.1 | 2026-11-30 | 第 5.1 节记下 S1 的状态：已在 tstack PR #154 构建（插件 0.21.1），已编写并经测试检查，花费 $0，还没有在真实项目上用过。需求 1.75 记录 F07 的状态和 P8 为 D301 写的子句。 |
| 1.2 | 2026-12-01 | 第 5.1 节记下 S2 的状态：已在 tstack PR #156 构建（插件 0.22.0），已编写并经测试检查，花费 $0，没有考试用例受影响，还没有在真实项目上用过。需求 1.76 加入 R26 那一行（P1），1.77 加入 P6 的文字、P8 为 R26 写的子句和 F07 的状态。 |
| 1.3 | 2026-12-01 | 第 5.1 节记下 S3 的状态：已在 tstack PR #158 构建（插件 0.23.0），已在引擎和技能里编写并经测试检查，花费 $0，没有考试用例受影响；S4 之前审查者不会写这个块，还没有在真实项目上用过。需求文档 1.78 加入 P5 为 R25 写的句子、P8 为后续事项写的子句，以及 F07 的状态。 |
| 1.4 | 2026-12-06 | 第 5.1 节记下 S4 的状态：已在 tstack PR #160 构建（插件 0.24.0），已编写，并经测试和角色考试 2026-12-01-2 检查（te-plan-asserts 从 5 次中 3 次到 5 次中 5 次，tm-test-review 从 5 次中 4 次到 5 次中 5 次，四道架构师和代码审查考题不变差），花费 $273.79，还没有在真实项目上用过。需求文档 1.79 加入 R25 那一行（P1）和 F17 的 P3 那一行，1.80 加入 P4 的"后续事项"一段、P8 为 D297 写的子句，以及 F07 和 F17 的状态。 |
