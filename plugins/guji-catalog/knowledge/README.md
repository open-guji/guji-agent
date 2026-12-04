# guji-catalog 经验仓

目录整理（book-index 的 Work／Book／Collection）中攒下的做法与教训。规格以 book-index 的 `SCHEMA.md`、`schema/` 为准，这里只记**怎么判断、怎么做、怎么验**，不抄规格。

## 怎么查

按「层」找。层的定义见仓库根的 [docs/结构设计.md](https://github.com/open-guji/guji-agent/blob/main/docs/结构设计.md) 第五节：

| 层 | 内容 | 页面 |
|---|---|---|
| 总则 | 先看口径再动手、写域、有意阙载勿回填、完成判据 | （待迁入） |
| 录入 | 从志书、联合目录、图书馆目录批量建 Work／Book | （待迁入） |
| 条目 | 题名、作者、断代、存佚、description | [先秦收官与秦汉精整的做法](条目/先秦收官与秦汉精整的做法.md)；skill `guji-catalog-refine` |
| 版本 | Book、edition、藏所、辑本 | （待迁入） |
| 资源 | 影像与全文链接、policy、镜像 | （待迁入） |
| 关联 | related_works、Collection 圈分母 | （待迁入） |
| 去重 | 并条、拆条、墓碑 | （待迁入） |
| 质检 | 机械检查与假阳性清单 | （待迁入） |

新增页面时在上表补一行链接。

## 页面约定

页面放在以层命名的子目录里（`条目/`、`版本/`……），开头必须有 frontmatter，三个字段都要写：

```
---
layer: 条目
updated: 2026-12-04
source: 先秦收官专项
---
```

| 字段 | 含义 | 格式 |
|---|---|---|
| `layer` | 属于哪一层；跨层用英文逗号隔开 | 总则、录入、条目、版本、资源、关联、去重、质检 |
| `updated` | 最后核实日期 | `YYYY-MM-DD` |
| `source` | 原出处：哪个专项、哪次会话、哪份文档或 PR | 非空文字 |

`knowledge/_profile.json` 声明了以上字段与取值，`python3 scripts/check.py` 按它校验。页面从 [_模板.md](_模板.md) 复制。公开仓，不写令牌、密码、内部地址。
