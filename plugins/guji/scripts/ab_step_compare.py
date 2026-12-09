#!/usr/bin/env python3
"""一键 A/B：同册同页、两组 params，各用全新产物目录跑 --force --from，再对比（CV1 12-09）。

为什么：A/B 的「关」那份常沿用了「开」的上游产物（没清目录／没 --force／共用 GUJI_PRODUCTS_DIR），看不出差别，来回对账。
本脚本：每臂一个新建临时产物目录、各自 --force --from <起步>、并把两臂实际命令与册 yaml 哈希写进报告，保证可复现。

用法（在书仓根跑，GUJI_DATA_HOME 已指向含该册 books/*.yaml 的数据目录）：
  python3 ab_step_compare.py <册> --pages 8,110 --from border_detect --to row_segment \\
      --override '{"period_prior":188}' \\
      --armA '{"border_detect":{"grid_text_fit":false}}' --armB '{"border_detect":{"grid_text_fit":true}}' \\
      [--allow-missing-deps]   # 本机没 torch 时：Step3 走旧规则，结论不能当验收依据，报告里会标出
对比项：row_segment 每页各列格数、kind 计数；border_detect 的 vline_filled。产物与报告在 /tmp/ab_<册>_<时间>/。
"""
import argparse, collections, hashlib, json, os, subprocess, sys, time, glob


def run_arm(name, a, outdir):
    prod = os.path.join(outdir, name)
    os.makedirs(prod)
    env = dict(os.environ, GUJI_PRODUCTS_DIR=prod, PYTHONIOENCODING="utf-8")
    cmd = ["guji", "pipeline", a.pipeline, a.book, "-w", a.workspace, "--pages", a.pages, "--from", a.from_,
           "--to", a.to, "--no-prep", "--no-pack", "--force", "--allow-cv-mismatch", "--why", "ab_step_compare"]
    if a.allow_missing_deps:
        cmd.append("--allow-missing-deps")
    if a.override:
        cmd += ["--override", a.override]
    cmd += ["--params", getattr(a, "arm" + name)]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    open(os.path.join(outdir, f"arm{name}.log"), "w", encoding="utf-8").write(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    return prod, cmd, r.returncode


def columns(o):
    if isinstance(o, dict):
        if "columns" in o:
            return o["columns"]
        for v in o.values():
            r = columns(v)
            if r is not None:
                return r


def summarize(prod, book, pages):
    out = {}
    for p in pages:
        d = {}
        f = glob.glob(f"{prod}/{book}/row_segment/p{p:04d}.json")
        if f:
            cs = columns(json.load(open(f[0], encoding="utf-8"))) or []
            d["cells_per_col"] = [len(c["cells"]) for c in cs]
            d["kinds"] = dict(collections.Counter(x["kind"] for c in cs for x in c["cells"]))
        g = glob.glob(f"{prod}/{book}/border_detect/p{p:04d}.json")
        if g:
            d["vline_filled"] = json.load(open(g[0], encoding="utf-8"))["borders"].get("vline_filled")
        out[p] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("-w", "--workspace", default=".")
    ap.add_argument("--pipeline", default="guji_default")
    ap.add_argument("--pages", required=True)
    ap.add_argument("--from", dest="from_", required=True)
    ap.add_argument("--to", required=True)
    ap.add_argument("--override", default="")
    ap.add_argument("--armA", required=True)
    ap.add_argument("--armB", required=True)
    ap.add_argument("--allow-missing-deps", action="store_true")
    a = ap.parse_args()
    outdir = f"/tmp/ab_{a.book}_{time.strftime('%m%d%H%M%S')}"
    os.makedirs(outdir)
    pages = [int(x) for x in a.pages.split(",") if x.isdigit()]
    res = {}
    for name in ("A", "B"):
        prod, cmd, rc = run_arm(name, a, outdir)
        res[name] = {"rc": rc, "summary": summarize(prod, a.book, pages)}
    ydir = os.path.join(os.environ.get("GUJI_DATA_HOME", ""), "main")
    ys = glob.glob(f"{ydir}/*/books/{a.book}.yaml")
    rep = {"册yaml_sha1": hashlib.sha1(open(ys[0], "rb").read()).hexdigest()[:10] if ys else None,
           "无torch": bool(a.allow_missing_deps), "arms": res}
    json.dump(rep, open(os.path.join(outdir, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for p in pages:
        sa, sb = res["A"]["summary"].get(p, {}), res["B"]["summary"].get(p, {})
        print(p, "A", sa.get("kinds"), "B", sb.get("kinds"), "| 同一结果" if sa == sb else "| 有差异")
    if a.allow_missing_deps:
        print("注意：--allow-missing-deps（无 torch）下 Step3 走旧规则，对比不能当验收依据。")
    print("报告：", os.path.join(outdir, "report.json"))


if __name__ == "__main__":
    sys.exit(main())
