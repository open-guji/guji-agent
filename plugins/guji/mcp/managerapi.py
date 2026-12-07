#!/usr/bin/env python3
"""经manager 环境调 `guji-manager api`（只读 JSON 接口，只用标准库）。

约定见 guji-manager 仓 `doc/参考/api只读接口.md`。这里只做插件该做的：操作白名单、请求外形、
子进程环境（只带只读凭据）、按 api_version 和退出码认返回。参数的取值由 manager 校验，读库也在 manager。

    python managerapi.py <操作> [params.json 或 -]    # 没有 MCP 时用；文件内容是 params 对象本身
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import runtime

API_VERSION = 1
# 白名单。manager 以后加写操作也到不了这里：要开放新操作得改插件。
READ_OPS = ("describe", "volume_status", "pack_list", "pack_get",
            "pending_stats", "pending_list", "job_list", "job_get")
READ_TOKEN_VARS = ("GUJI_DATA_TOKEN_READ", "JOBSDB_TOKEN_RO")
MAX_REQUEST = 64 * 1024
TIMEOUT = 360  # manager 连不上时会退避重试，单次请求 45–120 秒

# 子进程环境按名单放行，名单外的一概不带（可写令牌、别的服务的密钥、带口令的连接串）。
_PASS = frozenset((
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR",
    "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "XDG_CONFIG_HOME",
    "USER", "USERNAME", "LANG", "LANGUAGE", "TZ",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE",
    "VIRTUAL_ENV",
))
_PASS_PREFIXES = ("GUJI_", "LC_", "PYTHON")
_SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSWORD|PASSWD|_KEY|DSN|AUTH", re.I)  # 与 manager 的判法一致
_BEARER = re.compile(r"Bearer\s+[^\s\"\\]+", re.I)

HINTS = {
    "unknown_operation": "当前版本的 manager 没有这个操作；用 op=describe 看它支持哪些。",
    "invalid_params": "用 op=describe、params={\"name\": 操作名} 查参数。",
    "credential_missing": "在启动 Claude 的环境里设 details.env 指的只读变量，再重启 Claude。"
                          "不要拿可写令牌代替，也不要把令牌贴进对话。",
    "credential_not_readonly": "details.env 里放的不是只读令牌；换成只读的，再重启 Claude。",
    "credential_rejected": "检查 details.env 指的只读令牌是否过期、复制是否完整。不要把令牌贴进对话。",
    "config_error": "检查本机连库配置（GUJI_DB_CONFIG、~/.config/guji/databases.toml、GUJI_DATA_URL 等）。",
    "dependency_missing": "这个操作要可用的 open-guji-cv 装在manager 环境里；用 guji_runtime_status 看 cv 状态。插件不装 cv。",
    "upstream_unavailable": "可以过一会儿重试，别连续猛试。",
}


class ApiCallError(Exception):
    """插件侧就能判定的失败（请求外形、版本不支持、返回不合约定）。"""


def child_env(env_dir: Path) -> dict:
    """`guji-manager api` 子进程的环境：manager 环境的设置 + 放行名单 + 两个只读令牌变量。"""
    out = {}
    for key, value in runtime.child_env(env_dir).items():
        name = key.upper()
        if name in READ_TOKEN_VARS:
            out[key] = value
        elif not _SECRET_NAME.search(name) and (name in _PASS or name.startswith(_PASS_PREFIXES)):
            out[key] = value
    return out


def _request(op, params) -> bytes:
    if op not in READ_OPS:
        raise ApiCallError(f"op 必须是 {', '.join(READ_OPS)} 之一")
    if params is None:
        params = {}
    if not isinstance(params, dict) or not all(
            v is None or isinstance(v, (str, int, float, bool)) for v in params.values()):
        raise ApiCallError("params 须是对象，值只能是字符串、数字、布尔或 null")
    try:
        data = json.dumps({"api_version": API_VERSION, "params": params}, allow_nan=False).encode("ascii")
    except ValueError:
        raise ApiCallError("params 里有不能写进 JSON 的数字") from None
    if len(data) > MAX_REQUEST:
        raise ApiCallError(f"请求超过 {MAX_REQUEST} 字节")
    return data


def _parse(stdout: bytes, code: int, op: str) -> dict:
    """认返回；不合约定就报错。报错里不带子进程的输出原文。"""
    try:
        body = json.loads(stdout.decode("utf-8"))
    except (ValueError, RecursionError):
        body = None
    if not isinstance(body, dict):
        raise ApiCallError(f"guji-manager api 没有返回约定的 JSON（退出码 {code}）。")
    ver = body.get("api_version")
    if type(ver) is not int or ver != API_VERSION:
        shown = ver if type(ver) is int else "缺失或不是整数"
        raise ApiCallError(f"返回的 api_version 是 {shown}，插件只认 {API_VERSION}；要更新插件。")
    ok, error = body.get("ok"), body.get("error")
    success = ok is True and code == 0 and body.get("op") == op and isinstance(body.get("data"), dict)
    failure = ok is False and code != 0 and isinstance(error, dict) and isinstance(error.get("code"), str)
    if not (success or failure):
        raise ApiCallError(f"guji-manager api 的返回和约定对不上（退出码 {code}）。")
    return body


def _redact(text: str, env: dict) -> str:
    """manager 已经抹过一遍；这里再抹一次本次带下去的令牌值。"""
    for key, value in env.items():
        value = value.strip()
        if key.upper() in READ_TOKEN_VARS and len(value) >= 8:
            for form in (value, json.dumps(value)[1:-1], json.dumps(value, ensure_ascii=False)[1:-1]):
                text = text.replace(form, "***")
    return _BEARER.sub("Bearer ***", text)


def call(op, params=None) -> tuple[str, bool]:
    """→ (给调用方的文字, 是否出错)。manager 有返回时文字是它的 JSON（中文不转义）。"""
    try:
        request = _request(op, params)
        lock = runtime.load_lock()
        env_dir, probe = runtime.ensure_ready(lock)
        if not (Path(probe["file"]).parent / "api" / "cli.py").is_file():
            raise ApiCallError(
                f"要用的 guji-manager {lock['version']} 没有 `api` 子命令，只读接口还用不了。"
                "最新正式版应已带它：用 guji_runtime_setup 安装最新版；不要改用别处装的版本。")
        env = child_env(env_dir)
        try:
            # input= 另开管道，子进程读不到 MCP 的 stdin；cwd 固定在manager 环境，不受调用时所在目录影响
            p = subprocess.run([str(runtime._bin(env_dir, "guji-manager")), "api", op, "--input", "-", "--json"],
                               input=request, capture_output=True, env=env, cwd=env_dir, timeout=TIMEOUT)
        except OSError as e:
            raise ApiCallError(f"跑不起来manager 环境里的 guji-manager：{type(e).__name__}") from None
        except subprocess.TimeoutExpired:
            raise ApiCallError(f"guji-manager api {op} {TIMEOUT} 秒没返回，已停止。过一会儿再试。") from None
        body = _parse(p.stdout, p.returncode, op)
    except (ApiCallError, runtime.RuntimeLockError) as e:
        return str(e), True
    if not body["ok"]:
        body["exit_code"] = p.returncode
        if body["error"]["code"] in HINTS:
            body["hint"] = HINTS[body["error"]["code"]]
    return _redact(json.dumps(body, ensure_ascii=False, separators=(",", ":")), env), not body["ok"]


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    if len(argv) not in (1, 2):
        print(__doc__, file=sys.stderr)
        return 2
    params = None
    if len(argv) == 2:
        try:
            raw = sys.stdin.buffer.read() if argv[1] == "-" else Path(argv[1]).read_bytes()
            params = json.loads(raw.decode("utf-8-sig"))
        except (OSError, ValueError) as e:
            print(f"✗ 读不了 params：{type(e).__name__}", file=sys.stderr)
            return 2
    text, is_error = call(argv[0], params)
    print(text)
    return 1 if is_error else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
