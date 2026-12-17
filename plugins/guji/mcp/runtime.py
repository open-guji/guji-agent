#!/usr/bin/env python3
"""安装、核对、调用最新正式版 guji-manager（只用标准库；12-07 起不再锁版本，总是 GitHub 上的 latest）。

    python runtime.py status            # 最新版是哪版、装没装好、cv 能不能用（不改东西）
    python runtime.py setup             # 下载最新正式版的 wheel，核对 sha256，装进独立环境
    python runtime.py run -- <参数…>    # 用最新版跑 guji-manager
    python runtime.py guji -- <参数…>   # 跑环境里的 guji（cv 装进这个环境才有）

- 每个版本一个环境：<GUJI_RUNTIME_HOME，缺省 ~/.guji/runtimes>/manager-<版本>-<sha 前 12 位>/。旧环境不删。
- 「最新」＝ GitHub 上版本号最高的正式版（不用 releases/latest，它按发布时间不按版本号），结果缓存在 <runtime home>/latest.json（1 小时）；查不到时用缓存，
  缓存也没有就用本机已装的最高版本。wheel 的 sha256 取自该版 Release 的 SHA256SUMS（防下载损坏）。
  GUJI_MANAGER_VERSION=X.Y.Z 可临时钉某一版（排查用）。
- 只管 manager。cv（open-guji-cv）单独安装，用哪版由 manager 的依赖声明决定；
  装 manager 时照常解析依赖（不加 --no-deps），这里只报告 cv 的状态，不装也不换 cv。
- 没装好或版本不符就报错，不会改用 PATH 上的其他版本。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

REPO = "open-guji/guji-manager"
LATEST_TTL = 3600
MARKER = ".guji-runtime.json"  # 装完、核对过才写；没有它就当没装好
MAX_WHEEL = 100 * 1024 * 1024
MIN_PYTHON = (3, 10)  # guji-manager 的 requires-python
INSTALL_TIMEOUT = 1800


class RuntimeLockError(Exception):
    """给用户看的错误。"""


# ---------- 版本（不再锁死，取最新正式版） ----------

_RULES = {"version": r"\d+\.\d+\.\d+", "wheel_sha256": r"[0-9a-f]{64}", "commit": r"\S+"}


def _check_fields(m: dict, where: str) -> dict:
    for key, pat in _RULES.items():
        if not isinstance(m.get(key), str) or not re.fullmatch(pat, m[key]):
            raise RuntimeLockError(f"{where} 的 manager.{key} 不对：{m.get(key)!r}（只收正式版）")
    return {k: m[k] for k in _RULES}


def _api_json(path: str):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}",
                                 headers={"User-Agent": "guji-plugin", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_text(url: str) -> str:
    with tempfile.TemporaryDirectory(prefix="guji-sums-") as tmp:
        dest = Path(tmp) / "f"
        _download(url, dest)
        return dest.read_text(encoding="utf-8")


def fetch_version(version: str) -> dict:
    """联网取某个正式版的 {version, wheel_sha256, commit}；sha256 来自该版 Release 的 SHA256SUMS。"""
    sums = _fetch_text(wheel_url(version).rsplit("/", 1)[0] + "/SHA256SUMS")
    listed = {ln.split()[-1].lstrip("*"): ln.split()[0] for ln in sums.splitlines() if ln.strip()}
    sha = listed.get(wheel_name(version))
    if not sha:
        raise RuntimeLockError(f"v{version} 的 SHA256SUMS 里没有 {wheel_name(version)}")
    return _check_fields({"version": version, "wheel_sha256": sha, "commit": f"refs/tags/v{version}"}, f"v{version}")


def latest_version() -> str | None:
    """GitHub 上 guji-manager 最新正式版号（取版本号最高的正式版）；联不上返回 None。

    不用 releases/latest：它指向「最近发布」而不是「版本最高」。12-17 v0.7.148（旧线补丁）比 v0.8.29 晚 3 秒发，
    releases/latest 就指到了 0.7.148，runtime 默认装了旧版。"""
    try:
        rels = _api_json("releases?per_page=50")
    except (OSError, ValueError):
        return None
    best = None
    for r in rels if isinstance(rels, list) else []:
        if not isinstance(r, dict) or r.get("draft") or r.get("prerelease"):
            continue
        tag = str(r.get("tag_name", "")).lstrip("v")
        if re.fullmatch(r"\d+\.\d+\.\d+", tag) and (best is None or ver_tuple(tag) > ver_tuple(best)):
            best = tag
    return best


def _installed_best() -> dict | None:
    best = None
    for mark in home().glob(f"manager-*/{MARKER}"):
        try:
            m = _check_fields(json.loads(mark.read_text(encoding="utf-8")), str(mark))
        except (OSError, ValueError, RuntimeLockError):
            continue
        if best is None or ver_tuple(m["version"]) > ver_tuple(best["version"]):
            best = m
    return best


def ver_tuple(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def load_lock(path: Path | None = None) -> dict:
    """要用哪一版 → {version, wheel_sha256, commit}。名字沿用旧的，但已不是「锁」：

    - 给了 path：读那个文件（测试用）；
    - 设了 GUJI_MANAGER_VERSION：钉那一版（排查用）；
    - 否则取 GitHub 最新正式版（缓存 1 小时）；联不上用缓存，再不行用本机已装的最高版。"""
    if path is not None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise RuntimeLockError(f"读不了文件 {path}：{e}") from e
        if not isinstance(data, dict) or not isinstance(data.get("manager"), dict):
            raise RuntimeLockError(f"{path} 格式不对：要有 manager")
        return _check_fields(data["manager"], str(path))
    cache = home() / "latest.json"
    pinned = os.environ.get("GUJI_MANAGER_VERSION")
    want = pinned
    cached = None
    try:
        cached = json.loads(cache.read_text(encoding="utf-8"))
        _check_fields(cached["manager"], str(cache))
    except (OSError, ValueError, KeyError, RuntimeLockError):
        cached = None
    if cached and not pinned and time.time() - float(cached.get("at", 0)) < LATEST_TTL:
        return cached["manager"]
    if not want:
        want = latest_version()
    try:
        if not want:
            raise OSError("查不到最新版号")
        if cached and cached["manager"]["version"] == want:
            got = cached["manager"]
        else:
            got = fetch_version(want)
    except (OSError, RuntimeLockError) as e:
        if cached and not pinned:
            return cached["manager"]
        best = _installed_best()
        if best and not pinned:
            return best
        raise RuntimeLockError(f"取不到 guji-manager 最新版（{e}），本机也没有已装的版本；联网后重试"
                               f"（或设 GUJI_MANAGER_VERSION=X.Y.Z）") from e
    if not pinned:
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps({"at": time.time(), "manager": got}), encoding="utf-8")
        except OSError:
            pass
    return got


def wheel_name(version: str) -> str:
    return f"guji_manager-{version}-py3-none-any.whl"


def wheel_url(version: str) -> str:
    return f"https://github.com/{REPO}/releases/download/v{version}/{wheel_name(version)}"


# ---------- 路径 ----------

def home() -> Path:
    return Path(os.environ.get("GUJI_RUNTIME_HOME") or Path.home() / ".guji" / "runtimes").expanduser().resolve()


def runtime_dir(lock: dict) -> Path:
    return home() / f"manager-{lock['version']}-{lock['wheel_sha256'][:12]}"


def _bin(env_dir: Path, name: str) -> Path:
    return env_dir / "Scripts" / f"{name}.exe" if os.name == "nt" else env_dir / "bin" / name


def child_env(env_dir: Path) -> dict:
    """子进程环境：不让外面的设置混进 manager 环境。"""
    env = dict(os.environ)
    # cv 的 ensure_manager 会把 manager 换成 main。Python 入口认 GUJI_NO_ENSURE_MANAGER；
    # ensure_manager.sh 不认，它装进 GUJI_MANAGER_PY，所以去掉这个变量，免得指到本环境。
    for key in ("PYTHONPATH", "PYTHONHOME", "GUJI_MANAGER_PY", "GUJI_MANAGER_DIR"):
        env.pop(key, None)
    env.update(GUJI_NO_ENSURE_MANAGER="1", PYTHONNOUSERSITE="1", PYTHONUTF8="1", VIRTUAL_ENV=str(env_dir))
    env["PATH"] = str(_bin(env_dir, "x").parent) + os.pathsep + env.get("PATH", "")
    if not env.get("GUJI_CV_BIN"):  # 空字符串会让 manager 去执行空命令
        env.pop("GUJI_CV_BIN", None)
        if _bin(env_dir, "guji-cv").is_file():
            env["GUJI_CV_BIN"] = str(_bin(env_dir, "guji-cv"))
    return env


def _run(cmd: list, env: dict, timeout: int) -> subprocess.CompletedProcess:
    # stdin 必须断开：MCP 的 stdin 是协议通道
    return subprocess.run([str(c) for c in cmd], stdin=subprocess.DEVNULL, capture_output=True,
                          encoding="utf-8", errors="replace", env=env, timeout=timeout)


# ---------- 核对 ----------

_PROBE = """
import importlib.metadata as md, importlib.util as iu, json
def ver(n):
    try: return md.version(n)
    except md.PackageNotFoundError: return None
s = iu.find_spec("guji_manager")
print(json.dumps({"manager": ver("guji-manager"), "file": s.origin if s else None, "cv": ver("open-guji-cv")}))
"""


def _probe(env_dir: Path) -> dict:
    try:
        p = _run([_bin(env_dir, "python"), "-I", "-c", _PROBE], child_env(env_dir), 60)
        if p.returncode:
            raise ValueError(p.stderr.strip()[-300:])
        return json.loads(p.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise RuntimeLockError(f"环境 {env_dir} 里的 Python 跑不起来：{e}") from e


def _verify(lock: dict, env_dir: Path) -> dict:
    """核对环境里实际装的就是要用的版本；返回探测结果。"""
    got = _probe(env_dir)
    if got["manager"] != lock["version"]:
        raise RuntimeLockError(f"锁定环境里的 guji-manager 是 {got['manager']}，应为 {lock['version']}")
    origin = Path(got["file"] or "").resolve()
    if env_dir.resolve() not in origin.parents:  # 被换成了 editable 安装
        raise RuntimeLockError(f"guji_manager 不在 manager 环境里：{origin}")
    return got


def _is_complete(lock: dict, env_dir: Path) -> bool:
    try:
        mark = json.loads((env_dir / MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(mark, dict) and all(mark.get(k) == lock[k] for k in ("version", "wheel_sha256"))


def ensure_ready(lock: dict | None = None) -> tuple[Path, dict]:
    """返回 (环境目录, 探测结果)；没装好或版本不符就报错，不退回其他版本。"""
    lock = lock or load_lock()
    env_dir = runtime_dir(lock)
    if not _is_complete(lock, env_dir):
        raise RuntimeLockError(f"guji-manager {lock['version']} 还没装好。用 MCP 工具 guji_runtime_setup，"
                               f"或运行 python {Path(__file__).name} setup")
    return env_dir, _verify(lock, env_dir)


# ---------- 安装 ----------

def _download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "guji-plugin"})
    size = 0
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as f:
        while chunk := resp.read(1 << 20):
            size += len(chunk)
            if size > MAX_WHEEL:
                raise RuntimeLockError("下载的文件太大，已停止")
            f.write(chunk)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


@contextmanager
def _install_lock(env_dir: Path):
    """同一版本同时只许一个安装。"""
    path = env_dir.with_name(env_dir.name + ".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise RuntimeLockError(f"另一个安装正在进行。确定没有的话（例如上次中途被关掉），删掉 {path} 再试") from None
    try:
        os.write(fd, f"pid={os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}\n".encode())
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)


def _step(what: str, cmd: list, env: dict) -> None:
    try:
        p = _run(cmd, env, INSTALL_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeLockError(f"{what}失败：{e}") from e
    if p.returncode:
        raise RuntimeLockError(f"{what}失败（退出码 {p.returncode}）：{(p.stderr or p.stdout).strip()[-1500:]}")


def setup(lock: dict | None = None) -> str:
    """装好最新正式版。已装好就只核对，不重装。"""
    lock = lock or load_lock()
    env_dir = runtime_dir(lock)
    if sys.version_info < MIN_PYTHON:
        raise RuntimeLockError(f"guji-manager 要 Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} 以上，现在是 "
                               f"{sys.version.split()[0]}；用环境变量 GUJI_PYTHON 指定新一点的 Python")
    with _install_lock(env_dir):
        if _is_complete(lock, env_dir):
            try:
                _verify(lock, env_dir)
                return f"guji-manager {lock['version']} 已经装好，不用重装：{env_dir}"
            except RuntimeLockError:
                pass  # 被改动过，下面重装
        with tempfile.TemporaryDirectory(prefix="guji-setup-") as tmp:
            whl = Path(tmp) / wheel_name(lock["version"])
            url = wheel_url(lock["version"])
            try:
                _download(url, whl)
            except OSError as e:
                raise RuntimeLockError(f"下载失败：{url}：{e}") from e
            got = sha256_file(whl)
            if got != lock["wheel_sha256"]:
                raise RuntimeLockError(f"sha256 不符，拒绝安装 {whl.name}：应为 {lock['wheel_sha256']}，实际 {got}")
            # 下载、核对都过了才动旧目录；目录名固定由版本号和 sha256 推出，只会是本模块建的环境
            if env_dir.exists():
                shutil.rmtree(env_dir)
            try:
                _step("建虚拟环境", [sys.executable, "-I", "-m", "venv", env_dir], dict(os.environ))
                _step("安装 guji-manager", [_bin(env_dir, "python"), "-I", "-m", "pip", "install",
                                          "--disable-pip-version-check", "--no-input", whl], child_env(env_dir))
                _verify(lock, env_dir)
            except RuntimeLockError:
                shutil.rmtree(env_dir, ignore_errors=True)
                raise
            mark = {**lock, "installed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            (env_dir / MARKER).write_text(json.dumps(mark, indent=2) + "\n", encoding="utf-8")
    return f"已装好 guji-manager {lock['version']}（sha256 已核对）：{env_dir}"


# ---------- 状态与调用 ----------

def _cv_status(env_dir: Path, probe: dict) -> dict:
    """cv 的状态，分清没装、不兼容、兼容。只报告，不安装。"""
    env = child_env(env_dir)
    exe = env.get("GUJI_CV_BIN") or shutil.which("guji-cv", path=env["PATH"])
    out = {"in_runtime": probe["cv"], "bin": exe}
    if not exe or not shutil.which(exe, path=env["PATH"]):
        why = f"GUJI_CV_BIN 指的 {exe} 不存在" if exe else "没找到 guji-cv"
        return {**out, "state": "missing", "why": f"{why}。cv 要单独安装；不影响查文档和 guji-manager version"}
    try:
        p = _run([_bin(env_dir, "guji-manager"), "check", "--json"], env, 120)
        info = json.loads(p.stdout.strip().splitlines()[-1])
        version = (info.get("pipeline") or {}).get("cv_version")
        state, why = "compatible" if info["ok"] else "incompatible", info["why"]
        # 拿不到版本号说明 cv 没正常跑起来（或太旧）
        if not info["ok"] and not version:
            state, why = "error", f"cv 跑不起来或版本太旧（只装 wheel、没装资源包时就是这样）。check 的原话：{why}"
        return {**out, "state": state, "version": version, "why": why}
    except (OSError, ValueError, LookupError, TypeError, subprocess.TimeoutExpired) as e:
        return {**out, "state": "error", "why": f"guji-manager check 没有正常返回：{type(e).__name__}: {e}"}


def status(lock: dict | None = None) -> dict:
    lock = lock or load_lock()
    env_dir = runtime_dir(lock)
    out = {"version": lock, "runtime": str(env_dir), "ready": False}
    if env_dir.parent.is_dir():
        out["installed"] = sorted(p.parent.name for p in env_dir.parent.glob(f"manager-*/{MARKER}"))
    try:
        _, probe = ensure_ready(lock)
    except RuntimeLockError as e:
        return {**out, "why": str(e)}
    out.update(ready=True, manager=probe["manager"], cv=_cv_status(env_dir, probe))
    return out


def guji_command() -> tuple[str, dict]:
    """返回 (guji 路径, 环境变量)。guji 命令由 cv 提供，要和 manager 装在同一个环境里才算数。"""
    override = os.environ.get("GUJI_BIN")
    if override:  # 用户明确指定，不受版本约束
        return override, dict(os.environ)
    env_dir, _ = ensure_ready()
    exe = _bin(env_dir, "guji")
    if not exe.is_file():
        raise RuntimeLockError("manager 环境里没有 guji 命令：它由 open-guji-cv 提供，cv 还没装进这个环境。"
                               "只查命令用法可以用 guji_command_lookup；要用别处装好的 guji，设 GUJI_BIN（不受版本约束）。")
    return str(exe), child_env(env_dir)


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):  # 测试里换成了 StringIO
            s.reconfigure(encoding="utf-8")
    cmd, rest = (argv[0] if argv else ""), argv[1:]
    try:
        if cmd == "status" and not rest:
            st = status()
            print(json.dumps(st, ensure_ascii=False, indent=2))
            return 0 if st["ready"] else 1
        if cmd == "setup" and not rest:
            print(setup())
            return 0
        if cmd in ("run", "guji"):
            args = rest[1:] if rest[:1] == ["--"] else rest
            if cmd == "guji":
                exe, env = guji_command()
            else:
                env_dir, _ = ensure_ready()
                exe, env = str(_bin(env_dir, "guji-manager")), child_env(env_dir)
            return subprocess.run([exe, *args], env=env).returncode
    except RuntimeLockError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
