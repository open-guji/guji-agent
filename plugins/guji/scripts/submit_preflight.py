#!/usr/bin/env python3
"""新书／新册交单体检（优化待办 T6，GM2 12-09）。交单（guji job submit）前在书仓根目录跑：

    python3 submit_preflight.py --books 01,02 [--dataset-ref <40 位提交>] [--ws <工作区id>] [--page-rerun]

四项：①events 目录 ②按页补跑是否需 --fresh ③R2 原图指针 ④dataset-ref 完整 sha。
每项输出 ✓ / ！(警告) / ✗(必须先改)；有 ✗ 退出码 1。只读，不写任何东西。
②③需要 guji_manager 可导入（③还要 R2 令牌）；不可用时写「未核」，不算通过。
"""
from __future__ import annotations
import argparse, re, shutil, subprocess, sys
from pathlib import Path

bad = 0


def out(tag: str, msg: str) -> None:
    global bad
    if tag == "✗":
        bad += 1
    print(f"{tag} {msg}")


def vols(root: Path, spec: str) -> list[str]:
    return [v.strip() for v in spec.split(",") if v.strip()]


def check_events(root: Path) -> None:
    hits = [p for p in list(root.glob("feedback/events")) + list(root.glob("*/feedback/events"))
            + list(root.glob("*/*/feedback/events")) if p.is_dir()]
    if hits:
        out("✓", f"events 目录在：{hits[0]}")
    else:
        out("！", "没找到 feedback/events：新书当「没人裁过」没问题（manager ≥0.7.115 执行机自动按空事件跑，#2184）；"
                  "若本该有人裁，先 guji db pull。本机手跑 guji pipeline 不受益，要自己设 GUJI_ALLOW_NO_EVENTS=1")


def check_fresh(root: Path, vs: list[str], page_rerun: bool) -> None:
    if not page_rerun:
        out("✓", "整册交单，不涉及 --fresh")
        return
    out("！", "按页补跑（--pages）：铺底包 cv 版本与册 yaml 钉的不同会被拒（#1578），此时加 --fresh（整页从头跑，不能和 --from/--base 同给）；"
              "新书还没有 main 包同理必须 --fresh 或整册跑。交单前 `guji job precheck --books … --cv <钉>` 核生效版本")
    for v in vs:
        y = next(iter(root.glob(f"**/books/{v}.yaml")), None) or next(iter(root.glob(f"books/{v}.yaml")), None)
        if y is None:
            out("✗", f"册 yaml 找不到：books/{v}.yaml（先写最小册 yaml 再交单）")
        else:
            m = re.search(r"^cv_version:\s*['\"]?([\d.]+)", y.read_text(encoding="utf-8"), re.M)
            out("✓" if m else "！", f"{v}：册 yaml cv_version={m.group(1) if m else '未写（跟基础配置）'}")


def check_r2(ws: str | None, vs: list[str]) -> None:
    if not ws:
        out("！", "没给 --ws，R2 指针未核（指针 key 用工作区 id 不是别名，见常见坑 1c）")
        return
    try:
        from guji_manager.datastore import sources as S
        from guji_manager.cli_source import _src
        src = _src()
    except Exception as e:  # noqa: BLE001
        out("！", f"R2 指针未核（guji_manager/令牌不可用：{type(e).__name__}）")
        return
    for v in vs:
        try:
            bid, vol = S.resolve(src, ws, v)
            out("✓", f"R2 指针 by-ws/{ws}/{v}.json → {bid}/{vol}")
        except Exception as e:  # noqa: BLE001
            out("✗", f"R2 没有 {ws}/{v} 的指针：{str(e)[:120]}（写成了别名？用工作区 id 写）")


def check_ref(ref: str | None) -> None:
    if not ref:
        out("！", "没给 --dataset-ref（bench 单必须 40 位完整提交，短 sha 执行机取不到，45 单作废过）")
        return
    if not re.fullmatch(r"[0-9a-f]{40}", ref):
        out("✗", f"dataset-ref 不是 40 位完整 sha：{ref}")
        return
    if shutil.which("gh"):
        r = subprocess.run(["gh", "api", f"repos/open-guji/open-guji-dataset/commits/{ref}", "--jq", ".sha"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip() == ref:
            out("✓", "dataset-ref 40 位且仓里存在")
        else:
            out("✗", f"dataset-ref 在 open-guji-dataset 里查不到：{ref}")
    else:
        out("✓", "dataset-ref 是 40 位（gh 不可用，没核仓里存在）")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--books", required=True, help="册名，逗号分隔")
    ap.add_argument("--root", default=".", help="书仓根")
    ap.add_argument("--ws", default=None, help="工作区 id（核 R2 指针）")
    ap.add_argument("--dataset-ref", default=None)
    ap.add_argument("--page-rerun", action="store_true", help="这是按页补跑单")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    vs = vols(root, a.books)
    print(f"== 交单体检 {root.name} 册 {','.join(vs)} ==")
    check_events(root)
    check_fresh(root, vs, a.page_rerun)
    check_r2(a.ws, vs)
    check_ref(a.dataset_ref)
    print("结果：" + ("有 ✗，先改再交" if bad else "无 ✗（！项自己判断）"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
