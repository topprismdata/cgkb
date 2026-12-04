# D03 源审计 — WP1 交付（2026-11-28, L-b）

**对应方案**：GPT 方案 §7 WP1 交付物 `D03-schema-audit.md`；本文件为人工读取版。

## 总结果（实测）

| 来源 | 数量 | 唯一性 |
|---|---|---|
| divisions.csv | 3,214 | 3,214（无重复码） |
| townships.csv | 38,749 | 38,749 唯一 township_code；2,827 唯一 county_code |
| villages_v1.json.gz | 604,626 | 604,626 有效（其中 1 条 code=None）；2,840 个 county_code |

层级分布（divisions.csv）：
| level | 数量 |
|---|---|
| 1（省） | 34 |
| 2（市） | 333 |
| 3（县） | 2,847 |

villages_v1.json.gz 结构（实测）：
- type 仅 2 种：行政村 / 社区（无其他值）
- 1 条 code=None：`500231000000` 双路社区（村 name='双路社区'，town='500231001'，type='社区'）

## 关键发现

### 1. `code[:9] ≠ town` 系统性违反（~20%，121,232 条）
村 code 前 9 位 ≠ 乡镇码的记录：**121,232 / 604,626（20.0%）**。集中分布（51→42.0%，13→26.4%，12→34.6%，11→34.1% 等）。例如 昌平区 响潭村：code=11011412121610000007 → code[:9]=110114121（不存在），但是 town=110114002（存在）。

**诊断**：村码的中间段结构在部分省份是过时编码，`town` 字段是可靠的乡镇归属（120,647/121,232 条 mismatch 的 town 能在 townships.csv 找到）。**WP2 应以 town 字段为主、code 为辅**。

### 2. 585 条 `town` 也无法在 townships.csv 找到
全部以集中于个别 county_code 的形式出现，需在 WP2 mapping-conflicts.jsonl 中单列记录，不得静默修复。

### 3. 数量三角不一致
| 来源 | 县级单位数 |
|---|---|
| divisions.csv | 2,847 |
| townships.csv | 2,827（唯一 county_code） |
| villages_v1.json.gz | 2,840（存在 villages 的 county_code） |
三数字相差 ≤ 20，需进一步核对（WP2）。

### 4. villages 字段完整性
code=None 1 条；name/town/type 无非法缺失（1 条也填入了 name/town/type）。

## 与 T02 交叉验证（WP2 任务）
- T02 村界实测记录 875,140；D03 村/社区记录 604,626 — 两者天然不同源（T02 是几何边界，D03 是编码层），数值差异预期
- D03 编码层无法直接与 T02 几何匹配（T02 与 D03 未做 name 对照）；WP2 应不加断言，只记录

## 待 WP2 携带
- 以 town 字段为主做 villages → townships → counties 归属（code[:9] 不可信）
- 585 条断链记录 → mapping-conflicts.jsonl
- code=None 1 条 → mapping-conflicts.jsonl
- 数量三角差异 → 实体映射阶段逐项核对
