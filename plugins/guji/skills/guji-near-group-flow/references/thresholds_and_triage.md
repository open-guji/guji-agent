# 形近字待审分析：判别矩阵与常见误判

> 配合 [SKILL.md](pending-audit.md) 使用。所有阈值、字段名与口径对齐 `guji-scada/guji_scada/near_steps.py` 与 `open-guji-cv/open_guji_cv/groups/pair_thresholds.py`。

## 一、快速分桶矩阵（看完数据怎么分类处理）

| 现象 | 怎么核实 | 结论归桶 | 下一步动作 |
|---|---|---|---|
| `pair_clf` 的 `wi`/`wo` 很大，但 `admit_wi`、`admit_wo` ≈ 0 | 查 `group` 是否多字组（>2 字）及 `conf[shape]`/`conf[admit]` 的错字是否在字对内 | **统计假象（多字组串扰 / 组外字）** | 不优先重训；标注口径注明是 `near_steps` 跨字统计现象 |
| 老 `flow_shape`/`pair_shape` 的 `wi`/`wo` 高，但同组 `pair_clf` 几乎 0 错 | 对比 `models` 表中同组不同 `method` 的 `ok`/`wi`/`wo` | **老模型落后** | 核实是否仍在放行链上，评估停用老方法、切到 `pair_clf` |
| 现行 `p_min`（常见 `0.98`）错不少，但曲线在 `0.99`/`0.995` 准确率显著跃升（`≥99.5%`） | 看 `curves` 在 `0.98 → 0.99 → 0.995 → 0.999` 的 `ok/bad` 变化 | **门槛偏低（无需补标）** | 写入 `th_config.json` 草案收紧该对 `p_min`（走按册留出 + `decide-bench`） |
| 高分档准确率持平甚至反降（如 `0.98: 97% → 0.995: 95%`） | 反查 D1 `text_decision` 该对来源批次 + 抽看原图与上下文 | **标签脏 / 样本极偏 / 难分字对** | 先洗历史误标批次（剔除污染），再补少见形正例重训；若物理不可分则转文意 |
| `admit_wi` 或 `admit_wo` 集中且 `NO_PAIR_CLF` | 查 `pair_clf.json` 是否缺少该两字对 | **缺模型高优对** | 异义：补标建对；异体：出「整行选字」页只收用户点选 |
| `pair_clf` 里 `tier=0` 或 `min(n) < 8` | 查 `pair_clf.json` 中 `n=[n_a, n_b]` 和 `tier` | **死对 / 极小样本对** | 草案中 `"off": true`，有足够量时再进 P1 补标 |
| 属于 `wenyi.json` `global mixed`，但不在 `pair_clf.context` 或仍在 `pairs` 中 | 对比 `wenyi.json` 与 `pair_clf.json` | **混用组定义漂移** | 移出 `pairs`、补进 `context`，改走 3a 文意判别 |
| 某个 `book-text` PR 合并后不久又被自动提交改回旧错字 | 查 `book-text` 提交历史（`收单 items` / `land-web`）与 D1 `text_decision` 最新 `human` 行 | **旧 `human` 裁定静默回滚** | 严禁反复裸改 `book-text`；列出明细请用户授权写新 `level='human'` 覆盖裁定 |

## 二、`near_steps.json` 关键字段速查

- `fields`:
  - `cells`（触及该组的格数）、`hard`（易混格数）、`st_open`（现仍待审格数）
  - 四步：`top`（字形首选）、`shape`（按图分类）、`admit`（自动放行）、`ai`（AI 识别）
  - 每步后缀：`in`（进入）、`pass`（过槛给出）、`ok`（对）、`var`（同字异体）、`wi`（**组内判错**）、`wo`（**组外判错**）、`unv`（无真值可核）、`hum`（真值来自人裁）
- `model_fields`: `in`, `pass`, `ok`, `var`, `wi`, `wo`, `unv`
- `curve_bins`: `[0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999]`（12 个区间，第 `i` 档表示不低于 `curve_bins[i-1]` 且低于 `curve_bins[i]`；`i=11` 为 `≥0.999`）
- `curve_kinds`: `["ok", "bad", "unv"]`（`bad = wi + wo`）

## 三、`pair_thresholds.py` 门槛配置键（建模时 `--th-config`）

```json
{
  "default": {
    "margin_diff": 2.5,
    "floor_diff": 0.90,
    "rate_same": 0.015,
    "margin_same": 0.5,
    "stop_same": 0.03,
    "min_per_form": 8
  },
  "kinds": {
    "diff": {"margin_diff": 2.5, "floor_diff": 0.90},
    "same": {"rate_same": 0.015, "margin_same": 0.5, "stop_same": 0.03}
  },
  "groups": {"<登记表组号>": {"margin_diff": 3.0}},
  "pairs": {
    "<两字>": {"p_min": 0.995},
    "<两字>": {"off": true}
  }
}
```

- 覆盖顺序：`default` → `kinds` → `groups` → `pairs`（后面盖前面）。
- 异义对默认尽量保准（没把握交 3a 文意）；异体对可适当放宽（不要求零错）。
- 正式跑 `build_pair_clf.py` 前，去掉仅供人类阅读的 `$comment` 说明键（或确认脚本版本允许 `$comment`）。

## 四、选字与训练数据红线

1. **异体对**：**禁止使用字形库人裁标签**（常按通行字标、不跟刻形）；只用「整行选字」页用户**看过**或**点出不对后改过字**的格。
2. **没展示的格不能进训练**（同簇未展示格实测误率约 4%）。
3. **本分类器自己放行的格不能收回当刻例**（会形成自强化回音室）。
4. **不同相似度模型之间不能借权重**（只能借做法和独立人裁标签）。
5. **改 `book-text` 前必查 D1 `text_decision`**：若旧 `human` 裁定值冲突且未获用户授权覆盖，不要盲目提 PR。
