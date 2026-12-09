# 版框 hint 与列线覆盖（SGW 全上古文验证）
两种书层办法，用在「整页/整列系统性错相」且算法参数救不了的页，改了不用等 CV：
| 症状 | 脚本 | 写进 |
|---|---|---|
| 粗上框条，首格错相、整页偏半格 | `compute_hints.py` → `apply_hints.py` | `border_detect.hline_hints: {页: {top: y}}` |
| 页内列线整体/右端偏（版心线被抓偏） | `vline_auto.py`（只对坏页） | `border_detect.vline_overrides: {页: [x…]}` |
流程（缺一不可）：本地/云端取包 → 脚本出 json → apply 写册配置 → `db push` → `job submit`（云端，不在会话容器跑）→ 同种子盲样 T8 复测，**无回退**才铺到全册。
约定：hline_hints 的 y 在页宽中点、左上原点像素、取「框内缘」；vline x 右上原点升序。叠图画线要 W−x。
已知局限：标题/签名小字列、中线被笔画穿过的页，书层办法无效，列入 G1 体检的「人审」项。
