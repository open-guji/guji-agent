# 文意判字小批（书线自判）脚本示例

全唐文天/夭 52 格（2026-12-09）实际跑的脚本，**写死了天夭与全唐文路径**，换字组、换书要改：`ctx.py`（取每格前后 25 字、遮格，出 blind.txt）、`gate.py`（汇总两路结果并按机器首选／整理本字分档，两路结果当字符串写在文件头）、`mkconfirm.py`（给过闸的格写 kind=confirm）、`mknotes.py`（出 ai_notes tsv，再交 manager `tools/dianjiao/write_notes.py`）。流程见 skill `guji-step3a-wenyi-batch` 与 knowledge 页「小批待审格按文意自判」。
