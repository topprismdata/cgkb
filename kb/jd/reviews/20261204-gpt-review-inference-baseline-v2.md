CGKB P6 确定性推理基线 v2 · Round-2 独立复审裁决（2026-12-04）

**裁决：CONDITIONAL PASS · 尚不批准正式收口**

## 总体判断
四项原始裁决的修正方向基本正确，首匹配、范围划分、两轴报告和链字段均有实质性进展。但本轮报告仍存在 4 项语义或证据问题，其中 2 项直接影响推理结果的正确表达。不要求推翻 P6、不增加模块、不重新设计规则。

## 一、四项原始裁决复核

| 检查项 | 裁决 | 复审意见 |
|---|---|---|
| #1 两轴报告口径 | 基本通过 | 两轴已分离，但 §1.2 存在明显的轴间统计错位 |
| #2 首匹配生效 | 通过（报告层） | 29 RB-001 + 8 RC-001，数量关系成立。8 社区均只 1 链（cond-2，MUST_REMAIN_UNRESOLVED），无双结论。但只能确认报告层符合，不能仅凭报告确认 rules.py 实际执行路径（代码及运行产物未提供） |
| #3 Core/Extended | 基本通过 | 15+14 范围划分明确，DoD 边界明确 |
| #4 链身份 | 有条件通过 | 增加 matched_condition_id 正确，但复合身份键仍有碰撞风险。建议 entity_id 纳入全局链身份，run_id 作为运行上下文（不混入规则匹配签名） |

## 二、发现的其他语义问题

### P0-1（最需要修正）：MUST_REMAIN_UNRESOLVED 仍被标记为 CANDIDATE
多个推导链使用「结论: MUST_REMAIN_UNRESOLVED / 判定: CANDIDATE」（清江村|中和镇、繁荣村|坝塘镇、兴联社区、新安寺社区…）。但硬约束：前提缺失/冲突 → 必须弃权（ABSTAIN），不输出弱结论。不能一边输出 MUST_REMAIN_UNRESOLVED，一边把判定状态标成 CANDIDATE。
建议：conclusion=MUST_REMAIN_UNRESOLVED、decision_status=ABSTAIN、abstention_reason=对应缺失或冲突原因、proof_chain=支持为何必须弃权的规则及前提链。ABSTAIN 不意味着没有推导链，而是推导链证明了当前条件下不应作实体判断。
**注意：如果只修改报告但不修正实际产物中的 decision_status，P0-1 不能算真正收口。**

### P0-2（证据可追溯性）：RC-001 声称连续年份，但证据列表没覆盖这些年份
以兴联社区为例：报告声称「兴联社区」在快照年份 2009、2010…2021 出现，但证据列表只有 SNAPSHOT-2009、2019、2020、2021。其他社区同现象。必须区分：(a) 实际有全部年份快照只是没完整列出（证据展示不完整）；(b) 实际只有 4 个观测年份却在报告中扩展成连续年份（超出证据支持范围）。
整改：若底层确实有 13 个年度快照必须可追溯每个年份；若只有 4 个快照只能报告 4 个年份，不得自动补齐。NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT 的名称必须与实际观测语义一致。不需要新增模块，核对 RC-001 输入和报告序列化即可。

### P1-1：§2「能报」容易弃权与实体判断混淆
把 INFERABLE/PARTIALLY_INFERABLE/MUST_REMAIN_UNRESOLVED 全放进「能报（29 实体）」。MUST_REMAIN_UNRESOLVED 不是可推断的实体事实。建议把第二节改名「RB-001：29 个实体的可报告结果（含明确弃权）」，结果表里前两类与弃权类分开。

### P1-2：确定性分级与证据等级需明确分层
报告有「最高前提等级=B、rule_cap=C、result_grade=C」。符合序数 min-closure（Gresult=min(B,C,C)=C）。但建议明确区分：INFERABILITY_GRADE（结论类型）、EVIDENCE_GRADE（证据等级）、DECISION_STATUS（CANDIDATE/ABSTAIN）。别让读者误以为 PARTIALLY_INFERABLE 的 C 是概率/置信度，也别让 MUST_REMAIN_UNRESOLVED 的 C 被理解为弱实体判断。

## 三、最终整改清单（4 项，不扩大范围）

| 优先级 | 整改 | 验收标准 |
|---|---|---|
| P0 | MUST_REMAIN_UNRESOLVED 的 decision_status 改为 ABSTAIN | 不再出现 UNRESOLVED + CANDIDATE |
| P0 | RC-001 年份证据逐项核对 | 每个报告年份都有对应观测依据 |
| P1 | 修复 §1.2 两轴统计错位 | Core 15 个 RB 结果与 RC 弃权分别呈现 |
| P1 | 完善链身份定义 | entity_id 纳入全局链身份 |

不要求重跑全部研究、不要求增加规则、不改变冻结层。

## 四、最终裁决
CONDITIONAL PASS。P6 确定性基线 v2：暂不批准正式收口（待上述 4 项收口）。
