"""managerapi.py 与 guji_api_read 的离线测试：现造带替身 `api` 子命令的假 wheel 装进锁定环境，不联网、不连库。

用法：python3 -m unittest discover -s tests -v
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_runtime import COMMIT, fake_wheel  # 同目录；顺带把 mcp/ 加进 sys.path

import managerapi
import runtime
import server

# 替身 manager：把收到的参数、请求、环境记下来，按环境变量给定的内容回话。
FAKE_CLI = r'''
import json, os, sys
def main():
    from . import __version__
    if sys.argv[1:2] != ["api"]:
        print("guji-manager", __version__)
        return 0
    request = sys.stdin.buffer.read().decode("ascii")
    with open(os.environ["GUJI_TEST_DUMP"], "w", encoding="utf-8") as f:
        json.dump({"argv": sys.argv[1:], "request": request, "env": dict(os.environ), "cwd": os.getcwd()}, f)
    sys.stderr.write(os.environ.get("GUJI_TEST_STDERR", ""))
    reply = os.environ.get("GUJI_TEST_REPLY")
    if reply is None:
        reply = json.dumps({"api_version": 1, "ok": True, "op": sys.argv[2], "data": {"title": "史記"}})
    sys.stdout.write(reply + "\n")
    return int(os.environ.get("GUJI_TEST_EXIT", "0"))
'''

READ_TOKEN = "central-read-token-123456"
JOBS_TOKEN = "jobs-read-token-abcdef"
# 一个都不许进子进程
FORBIDDEN = {
    "GUJI_DATA_TOKEN": "central-write-secret", "GUJI_DATA_TOKEN_PROD": "prod-write-secret",
    "GUJI_DATA_TOKEN_EXP": "exp-write-secret", "JOBSDB_TOKEN": "jobs-write-secret",
    "JOBSDB_TOKEN_RW": "jobs-rw-secret", "JOBSDB_PASSWORD": "jobs-password-secret",
    "GUJI_SOME_API_KEY": "key-secret", "GITHUB_TOKEN": "github-secret", "ANTHROPIC_API_KEY": "anthropic-secret",
    "CLAUDE_RELAY_TOKEN": "relay-secret", "CATALOG_DSN": "postgres://u:dsn-secret@h/db",
    "DATABASE_URL": "postgres://u:url-secret@h/db", "AWS_ACCESS_KEY_ID": "aws-secret",
}


def reply(op="describe", ok=True, **extra) -> str:
    body = {"api_version": 1, "ok": ok, "op": op, **extra}
    if ok:
        body.setdefault("data", {})
    return json.dumps(body)


def install(tmp: Path, version: str, with_api: bool) -> dict:
    files = {}
    if with_api:
        files = {"guji_manager/cli.py": FAKE_CLI, "guji_manager/api/__init__.py": "", "guji_manager/api/cli.py": ""}
    whl = tmp / runtime.wheel_name(version)
    fake_wheel(whl, version, files)
    lock = {"version": version, "wheel_sha256": runtime.sha256_file(whl), "commit": COMMIT}
    with mock.patch.object(runtime, "_download", side_effect=lambda url, dest: shutil.copy(whl, dest)):
        runtime.setup(lock)
    return lock


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(tmp.cleanup)
        cls.tmp = Path(tmp.name)
        cls.home = cls.tmp / "含 空格的目录"
        with mock.patch.dict(os.environ, {"GUJI_RUNTIME_HOME": str(cls.home)}):
            cls.new = install(cls.tmp, "2.0.0", True)
            cls.old = install(cls.tmp, "1.0.0", False)

    def setUp(self):
        self.dump = self.tmp / "dump.json"
        self.dump.unlink(missing_ok=True)
        env = mock.patch.dict(os.environ, {
            "GUJI_RUNTIME_HOME": str(self.home), "GUJI_TEST_DUMP": str(self.dump),
            "GUJI_DATA_TOKEN_READ": READ_TOKEN, "JOBSDB_TOKEN_RO": JOBS_TOKEN,
            "GUJI_DATA_URL": "https://example.invalid", "HTTPS_PROXY": "http://127.0.0.1:9", **FORBIDDEN})
        env.start()
        self.addCleanup(env.stop)
        for key in ("GUJI_TEST_REPLY", "GUJI_TEST_EXIT", "GUJI_TEST_STDERR", "GUJI_CV_BIN"):
            os.environ.pop(key, None)
        self.use(self.new)

    def use(self, lock):
        p = mock.patch.object(runtime, "load_lock", return_value=lock)
        p.start()
        self.addCleanup(p.stop)

    def sent(self) -> dict:
        return json.loads(self.dump.read_text(encoding="utf-8"))

    def answer(self, text: str, code: int = 0, stderr: str = ""):
        os.environ.update(GUJI_TEST_REPLY=text, GUJI_TEST_EXIT=str(code), GUJI_TEST_STDERR=stderr)

    # ---------- 请求与环境 ----------

    def test_success_and_request(self):
        text, is_error = managerapi.call("volume_status", {"book_id": "书一", "limit": 5})
        self.assertFalse(is_error, text)
        self.assertIn("史記", text)
        self.assertEqual(json.loads(text)["data"], {"title": "史記"})
        got = self.sent()
        self.assertEqual(got["argv"], ["api", "volume_status", "--input", "-", "--json"])
        self.assertEqual(json.loads(got["request"]), {"api_version": 1, "params": {"book_id": "书一", "limit": 5}})
        self.assertEqual(Path(got["cwd"]).resolve(), runtime.runtime_dir(self.new).resolve())

    def test_child_gets_only_read_credentials(self):
        managerapi.call("job_list")
        sent = self.sent()["env"]
        # 外层环境可能同时带小写 https_proxy（如云端代理）；大小写同名时以大写为准，别让小写覆盖
        env = {k.upper(): v for k, v in sent.items()}
        env.update({k: v for k, v in sent.items() if k == k.upper()})
        self.assertEqual(env["GUJI_DATA_TOKEN_READ"], READ_TOKEN)
        self.assertEqual(env["JOBSDB_TOKEN_RO"], JOBS_TOKEN)
        self.assertEqual(env["GUJI_DATA_URL"], "https://example.invalid")
        self.assertEqual(env["HTTPS_PROXY"], "http://127.0.0.1:9")
        self.assertEqual(env["GUJI_NO_ENSURE_MANAGER"], "1")
        self.assertFalse(set(FORBIDDEN) & set(env))
        values = "\n".join(env.values())
        for secret in FORBIDDEN.values():
            self.assertNotIn(secret, values)

    def test_missing_read_token_is_not_replaced(self):
        os.environ.pop("GUJI_DATA_TOKEN_READ")
        managerapi.call("volume_status")
        env = {k.upper() for k in self.sent()["env"]}
        self.assertNotIn("GUJI_DATA_TOKEN_READ", env)
        self.assertNotIn("GUJI_DATA_TOKEN", env)

    def test_refused_before_running(self):
        bad = [("pack_delete", None), (None, None), (["describe"], None), ("describe", []), ("describe", "x"),
               ("describe", {"name": ["x"]}), ("describe", {"name": {}}), ("job_list", {"limit": float("nan")}),
               ("describe", {"name": "x" * managerapi.MAX_REQUEST})]
        for op, params in bad:
            with self.subTest(op=op), mock.patch.object(runtime, "ensure_ready") as ready:
                self.assertTrue(managerapi.call(op, params)[1])
                ready.assert_not_called()
        self.assertFalse(self.dump.exists())

    # ---------- 版本 ----------

    def test_locked_version_without_api(self):
        self.use(self.old)
        text, is_error = managerapi.call("describe")
        self.assertTrue(is_error)
        self.assertIn("1.0.0 没有 `api` 子命令", text)
        self.assertFalse(self.dump.exists())

    def test_not_installed(self):
        self.use({**self.new, "version": "3.0.0"})
        text, is_error = managerapi.call("describe")
        self.assertTrue(is_error)
        self.assertIn("还没装好", text)

    # ---------- 返回 ----------

    def test_error_replies(self):
        cases = [("internal_error", 1), ("invalid_params", 2), ("credential_missing", 3), ("not_found", 4),
                 ("dependency_missing", 5), ("upstream_unavailable", 6), ("some_new_code", 6)]
        for code, exit_code in cases:
            with self.subTest(code=code):
                error = {"code": code, "message": "说明", "details": {"env": "JOBSDB_TOKEN_RO"}}
                self.answer(reply("job_list", False, error=error), exit_code)
                text, is_error = managerapi.call("job_list")
                body = json.loads(text)
                self.assertTrue(is_error)
                self.assertEqual((body["error"], body["exit_code"]), (error, exit_code))
                self.assertEqual("hint" in body, code in managerapi.HINTS)

    def test_error_before_op_is_known(self):
        self.answer(json.dumps({"api_version": 1, "ok": False, "op": None,
                                "error": {"code": "invalid_request", "message": "x"}}), 2)
        self.assertEqual(json.loads(managerapi.call("describe")[0])["error"]["code"], "invalid_request")

    def test_off_contract_replies(self):
        good_error = {"code": "not_found", "message": "x"}
        cases = [
            ("not json leaked-text", 0, "没有返回约定的 JSON"),
            (reply() + "\n" + reply(), 0, "没有返回约定的 JSON"),
            ("[1]", 0, "没有返回约定的 JSON"),
            ("", 2, "没有返回约定的 JSON"),
            (json.dumps({"api_version": 2, "ok": True, "op": "describe", "data": {}}), 0, "api_version 是 2"),
            (json.dumps({"ok": True, "op": "describe", "data": {}}), 0, "缺失或不是整数"),
            (json.dumps({"api_version": True, "ok": True, "op": "describe", "data": {}}), 0, "缺失或不是整数"),
            (reply(), 3, "对不上"),
            (reply(ok=False, error=good_error), 0, "对不上"),
            (reply("job_list"), 0, "对不上"),
            (reply(data=None), 0, "对不上"),
            (reply(ok=False, error="leaked-text"), 4, "对不上"),
        ]
        for text, code, expect in cases:
            with self.subTest(text=text, code=code):
                self.answer(text, code, stderr="leaked-text " + READ_TOKEN)
                out, is_error = managerapi.call("describe")
                self.assertTrue(is_error)
                self.assertIn(expect, out)
                self.assertNotIn("leaked-text", out)
                self.assertNotIn(READ_TOKEN, out)

    def test_tokens_are_redacted(self):
        self.answer(reply(data={"note": f"贴过 {READ_TOKEN} 和 {JOBS_TOKEN}", "log": "Bearer other-token-xyz"}),
                    stderr=READ_TOKEN)
        text, is_error = managerapi.call("describe")
        self.assertFalse(is_error)
        for secret in (READ_TOKEN, JOBS_TOKEN, "other-token-xyz"):
            self.assertNotIn(secret, text)
        self.assertEqual(json.loads(text)["data"]["log"], "Bearer ***")

    def test_timeout_and_unrunnable(self):
        real = subprocess.run

        def fail(error):
            def run(cmd, *a, **kw):
                if "api" in cmd:
                    raise error
                return real(cmd, *a, **kw)
            return mock.patch.object(managerapi.subprocess, "run", side_effect=run)

        with fail(subprocess.TimeoutExpired("x", 1)):
            self.assertIn("没返回", managerapi.call("describe")[0])
        with fail(PermissionError("secret path")):
            text, is_error = managerapi.call("describe")
        self.assertTrue(is_error)
        self.assertNotIn("secret path", text)

    # ---------- MCP 工具与命令行 ----------

    def tool(self, arguments) -> dict:
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "guji_api_read", "arguments": arguments}}
        return server.handle(msg)["result"]

    def test_mcp_tool(self):
        spec = next(t for t in server.TOOLS if t["name"] == "guji_api_read")
        self.assertEqual(spec["inputSchema"]["properties"]["op"]["enum"], list(managerapi.READ_OPS))
        self.assertTrue(spec["annotations"]["readOnlyHint"])
        self.assertFalse(self.tool({"op": "describe"})["isError"])
        self.assertTrue(self.tool({})["isError"])
        extra = self.tool({"op": "job_list", "limit": 3})
        self.assertTrue(extra["isError"])
        self.assertIn("放进 params", extra["content"][0]["text"])

    def test_cli(self):
        params = self.tmp / "params.json"
        params.write_text('{"limit": 2}', encoding="utf-8-sig")
        with mock.patch.object(managerapi.sys, "stdout", new_callable=io.StringIO) as out:
            self.assertEqual(managerapi.main(["job_list", str(params)]), 0)
        self.assertTrue(json.loads(out.getvalue())["ok"])
        self.assertEqual(json.loads(self.sent()["request"])["params"], {"limit": 2})
        with mock.patch.object(managerapi.sys, "stderr", new_callable=io.StringIO):
            self.assertEqual(managerapi.main(["job_list", str(self.tmp / "没有.json")]), 2)
            self.assertEqual(managerapi.main([]), 2)


if __name__ == "__main__":
    unittest.main()
