#!/usr/bin/env python3
"""新书首次进 book-text：建 Book/<末三位>/<书id>/manifest.json 与 default/index.json 骨架。

用法（缺省只打印要写的内容；加 --apply 才写，且已有文件不覆盖）：
    book_text_init.py <书id> --book-text <book-text 检出> --source-name "開源古籍CV整理（文淵閣四庫全書本後漢書）" \
        --total 32 [--note "..."] [--apply]

路径＝书 ID 末三位各一级（988g25ri0x → Book/i/0/x/988g25ri0x），用 book-index 的 Book id。
只写条目骨架，不碰章文件；之后每册 `guji text launch prepare`、`guji uid init`（见《首次落字》页）。
首发前请设 GUJI_AUTO_ONLINE_LISTS=0。只用标准库。
"""
import argparse
import datetime as dt
import json
import os
import sys


def entry_dir(root: str, book_id: str) -> str:
    if len(book_id) < 4 or not book_id.isalnum():
        raise SystemExit(f"书 ID 不对：{book_id!r}（要 book-index 的 Book id，如 988g25ri0x）")
    a, b, c = book_id[-3:]
    return os.path.join(root, "Book", a, b, c, book_id)


def build(book_id, source_name, total, note, today):
    manifest = {
        "id": book_id,
        "versions": [{
            "key": "default", "kind": "self_collated", "label": "開源古籍自校本", "source": "original",
            "source_name": source_name, "source_url": None, "license": "CC BY-SA 4.0", "quality": "rough",
            "chapters_total": total, "is_original": True,
            "note": note or "default 即 original：本项目从书影自做的文本（char／cord／norm 真源，见 docs/ORIGINAL.md）。粗校 v0.1（待人审），尚未上站。",
        }],
    }
    index = {
        "version_label": "開源古籍自校本", "revision": "0.1.0", "book_id": book_id, "guji_markdown": "0.2.0",
        "chapters": [], "total_chapters": total,
        "source": {"name": source_name, "license": "CC BY-SA 4.0"}, "fetched_at": today,
    }
    return manifest, index


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("book_id")
    ap.add_argument("--book-text", required=True, help="book-text 检出根（要在 dev 分支）")
    ap.add_argument("--source-name", required=True)
    ap.add_argument("--total", type=int, required=True, help="全书章数（一册一章时＝册数）")
    ap.add_argument("--note")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--apply", action="store_true", help="真写；缺省只打印")
    a = ap.parse_args(argv)
    d = entry_dir(a.book_text, a.book_id)
    manifest, index = build(a.book_id, a.source_name, a.total, a.note, a.date)
    files = {os.path.join(d, "manifest.json"): manifest, os.path.join(d, "default", "index.json"): index}
    for p, obj in files.items():
        txt = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
        if os.path.exists(p):
            print(f"✗ 已有，不覆盖：{p}", file=sys.stderr)
            return 1
        print(f"{'写' if a.apply else '将写'} {p}\n{txt}")
        if a.apply:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
