#!/usr/bin/env python3
"""把 runtime.lock.json 换到某个 guji-manager 正式版。

用法：python3 scripts/update_lock.py 0.7.24
下载该版 wheel，自己算 sha256，与 Release 的 SHA256SUMS 对上才写；commit 取 tag 指向的提交（要有 git）。
只改锁文件，不安装。改完跑 scripts/check.py，再用 runtime.py setup 实装一次。
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "guji" / "mcp"))
import runtime  # noqa: E402


def tag_commit(version: str) -> str:
    """annotated tag 取 ^{} 那一行（真正的提交），不是 tag 对象。"""
    ref = f"refs/tags/v{version}"
    out = subprocess.run(["git", "ls-remote", f"https://github.com/{runtime.REPO}", ref, ref + "^{}"],
                         capture_output=True, text=True, check=True, timeout=60).stdout
    refs = {name: sha for sha, name in (line.split("\t") for line in out.splitlines())}
    sha = refs.get(ref + "^{}") or refs.get(ref)
    if not sha:
        sys.exit(f"没有 tag v{version}")
    return sha


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    version = sys.argv[1].lstrip("v") if len(sys.argv) == 2 else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit("用法：python3 scripts/update_lock.py X.Y.Z（只收正式版）")
    name, url = runtime.wheel_name(version), runtime.wheel_url(version)
    with tempfile.TemporaryDirectory() as tmp:
        whl, sums = Path(tmp) / name, Path(tmp) / "SHA256SUMS"
        runtime._download(url, whl)
        runtime._download(url.rsplit("/", 1)[0] + "/SHA256SUMS", sums)
        got = runtime.sha256_file(whl)
        listed = {ln.split()[-1].lstrip("*"): ln.split()[0] for ln in sums.read_text().splitlines() if ln.strip()}
    if listed.get(name) != got:
        sys.exit(f"sha256 与 SHA256SUMS 不符：{listed.get(name)} ≠ {got}")
    lock = {"lock_version": 1, "manager": {"version": version, "wheel_sha256": got, "commit": tag_commit(version)}}
    runtime.LOCK_FILE.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(runtime.load_lock(), indent=2))


if __name__ == "__main__":
    main()
