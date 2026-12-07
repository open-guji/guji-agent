"""runtime.py、docs.py 的离线测试：现造假 wheel，替换下载，不联网。

用法：python3 -m unittest discover -s tests -v
"""
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "guji" / "mcp"))
import docs  # noqa: E402
import runtime  # noqa: E402

COMMIT = "a" * 40


def fake_wheel(path: Path, version: str, extra: dict | None = None) -> None:
    info = f"guji_manager-{version}.dist-info"
    files = {
        "guji_manager/__init__.py": f'__version__ = "{version}"\n',
        "guji_manager/cli.py": "def main():\n    from . import __version__\n    print('guji-manager', __version__)\n",
        f"{info}/METADATA": f"Metadata-Version: 2.1\nName: guji-manager\nVersion: {version}\n",
        f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        f"{info}/entry_points.txt": "[console_scripts]\nguji-manager = guji_manager.cli:main\n",
    }
    files.update(extra or {})
    record ="".join(f"{n},,\n" for n in [*files, f"{info}/RECORD"])
    with zipfile.ZipFile(path, "w") as z:
        for name, body in {**files, f"{info}/RECORD": record}.items():
            z.writestr(name, body)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.home = self.tmp / "含 空格的目录"  # 路径里有空格和中文也要能装
        env = mock.patch.dict(os.environ, {"GUJI_RUNTIME_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        for key in ("GUJI_BIN", "GUJI_CV_BIN", "GUJI_DOCS_DIR", "GUJI_DOCS_REF"):
            os.environ.pop(key, None)
        docs._cache.clear()


class RuntimeTest(Base):
    def lock(self, version: str) -> dict:
        whl = self.tmp / runtime.wheel_name(version)
        if not whl.exists():
            fake_wheel(whl, version)
        return {"version": version, "wheel_sha256": runtime.sha256_file(whl), "commit": COMMIT}

    def serve(self):
        return mock.patch.object(runtime, "_download",
                                 side_effect=lambda url, dest: shutil.copy(self.tmp / url.rsplit("/", 1)[1], dest))

    def offline(self):
        return mock.patch.object(runtime, "_download", side_effect=OSError("offline"))

    def test_install_upgrade_rollback(self):
        old, new = self.lock("1.0.0"), self.lock("1.0.1")
        with self.serve():
            runtime.setup(old)
            runtime.setup(new)
        with self.offline() as dl:  # 退回旧版不用下载
            self.assertIn("已经装好", runtime.setup(old))
            dl.assert_not_called()
        self.assertEqual(runtime.ensure_ready(old)[1]["manager"], "1.0.0")
        self.assertEqual(runtime.ensure_ready(new)[1]["manager"], "1.0.1")
        with mock.patch.object(runtime.shutil, "which", return_value=None):
            st = runtime.status(old)
        self.assertTrue(st["ready"])
        self.assertEqual(st["cv"]["state"], "missing")
        self.assertEqual(len(st["installed"]), 2)
        with mock.patch.object(runtime, "load_lock", return_value=old):  # 环境里没有 guji，不许改用 PATH 上的
            with self.assertRaisesRegex(runtime.RuntimeLockError, "没有 guji 命令"):
                runtime.guji_command()

    def test_tampered_env_is_refused_then_repaired(self):
        lock = self.lock("1.0.0")
        with self.serve():
            runtime.setup(lock)
            env_dir = runtime.runtime_dir(lock)
            meta = next(env_dir.rglob("guji_manager-1.0.0.dist-info")) / "METADATA"
            meta.write_text(meta.read_text().replace("Version: 1.0.0", "Version: 9.9.9"))
            with self.assertRaisesRegex(runtime.RuntimeLockError, "9.9.9"):
                runtime.ensure_ready(lock)
            runtime.setup(lock)
        self.assertEqual(runtime.ensure_ready(lock)[1]["manager"], "1.0.0")

    def test_hash_mismatch_installs_nothing(self):
        lock = {**self.lock("1.0.0"), "wheel_sha256": "0" * 64}
        with self.serve(), self.assertRaisesRegex(runtime.RuntimeLockError, "sha256 不符"):
            runtime.setup(lock)
        self.assertEqual(list(self.home.iterdir()), [])  # 没有环境，安装锁也放掉了

    def test_load_lock_resolves_latest(self):
        """不再锁版本：默认取最新正式版，缓存 1 小时；离线用缓存，缓存也没有就用本机已装最高版。"""
        v1, v2 = self.lock("1.0.0"), self.lock("1.1.0")
        with mock.patch.object(runtime, "latest_version", return_value="1.1.0") as lv, \
                mock.patch.object(runtime, "fetch_version", return_value=v2) as fv:
            self.assertEqual(runtime.load_lock()["version"], "1.1.0")
            self.assertEqual(runtime.load_lock()["version"], "1.1.0")  # 第二次走缓存
            self.assertEqual((lv.call_count, fv.call_count), (1, 1))
        cache = runtime.home() / "latest.json"
        data = json.loads(cache.read_text())
        data["at"] = 0  # 缓存过期，又联不上网：用旧缓存
        cache.write_text(json.dumps(data))
        with mock.patch.object(runtime, "latest_version", return_value=None):
            self.assertEqual(runtime.load_lock()["version"], "1.1.0")
        cache.unlink()  # 缓存也没有：用本机已装的最高版
        d = runtime.runtime_dir(v1)
        d.mkdir(parents=True)
        (d / runtime.MARKER).write_text(json.dumps(v1))
        with mock.patch.object(runtime, "latest_version", return_value=None):
            self.assertEqual(runtime.load_lock()["version"], "1.0.0")
        shutil.rmtree(d)
        with mock.patch.object(runtime, "latest_version", return_value=None), self.assertRaises(runtime.RuntimeLockError):
            runtime.load_lock()
        with mock.patch.dict(os.environ, {"GUJI_MANAGER_VERSION": "1.0.0"}), \
                mock.patch.object(runtime, "fetch_version", return_value=v1):
            self.assertEqual(runtime.load_lock()["version"], "1.0.0")  # 钉版本不看缓存

    def test_offline(self):
        lock = self.lock("1.0.0")
        self.assertFalse(runtime.status(lock)["ready"])
        with self.offline(), self.assertRaisesRegex(runtime.RuntimeLockError, "下载失败"):
            runtime.setup(lock)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_incomplete_env_is_not_ready(self):
        lock = self.lock("1.0.0")
        runtime.runtime_dir(lock).mkdir(parents=True)
        with self.assertRaisesRegex(runtime.RuntimeLockError, "还没装好"):
            runtime.ensure_ready(lock)

    def test_concurrent_install_is_refused(self):
        lock = self.lock("1.0.0")
        with runtime._install_lock(runtime.runtime_dir(lock)):
            with self.assertRaisesRegex(runtime.RuntimeLockError, "另一个安装"):
                runtime.setup(lock)

    def test_child_env(self):
        outside = {"GUJI_MANAGER_PY": "x", "GUJI_MANAGER_DIR": "x", "PYTHONPATH": "x", "GUJI_CV_BIN": ""}
        with mock.patch.dict(os.environ, outside):
            env = runtime.child_env(self.tmp)
        self.assertFalse(set(outside) & set(env))
        self.assertEqual(env["GUJI_NO_ENSURE_MANAGER"], "1")

    def test_cli_guji(self):
        with mock.patch.object(runtime, "guji_command", return_value=("G", {"A": "1"})), \
                mock.patch.object(runtime.subprocess, "run") as run:
            run.return_value.returncode = 3
            self.assertEqual(runtime.main(["guji", "--", "db", "status", "--", "x"]), 3)
        self.assertEqual(run.call_args.args[0], ["G", "db", "status", "--", "x"])  # 只去掉第一个 --
        self.assertEqual(run.call_args.kwargs["env"], {"A": "1"})

    def test_cli_guji_without_cv_is_refused(self):
        lock = self.lock("1.0.0")
        with self.serve():
            runtime.setup(lock)
        with mock.patch.object(runtime, "load_lock", return_value=lock), \
                mock.patch.object(runtime.sys, "stderr", new_callable=io.StringIO) as err, \
                mock.patch.object(runtime.subprocess, "run", wraps=runtime.subprocess.run) as run:
            self.assertEqual(runtime.main(["guji", "--", "version"]), 1)
        self.assertIn("没有 guji 命令", err.getvalue())
        self.assertFalse([c for c in run.call_args_list if "version" in c.args[0]])  # 没有去跑别处的 guji

    def test_cv_states(self):
        def check(info):
            done = mock.Mock(stdout=json.dumps(info), returncode=0)
            with mock.patch.object(runtime.shutil, "which", return_value="cv"),                     mock.patch.object(runtime, "_run", return_value=done):
                return runtime._cv_status(self.tmp, {"cv": "x"})["state"]

        self.assertEqual(check({"ok": True, "why": "", "pipeline": {"cv_version": "0.9.16"}}), "compatible")
        self.assertEqual(check({"ok": False, "why": "契约太新", "pipeline": {"cv_version": "2.0.0"}}), "incompatible")
        self.assertEqual(check({"ok": False, "why": "契约 v0", "pipeline": {"cv_version": None}}), "error")

    def test_bad_lock_files(self):
        good = {"lock_version": 1, "manager": self.lock("1.0.0")}
        f = self.tmp / "lock.json"
        f.write_text(json.dumps(good))
        self.assertEqual(runtime.load_lock(f)["version"], "1.0.0")
        bad = [[], {**good, "manager": None}]
        bad += [{**good, "manager": {**good["manager"], k: v}} for k, v in
                [("version", "1.0.0-rc.1"), ("version", "../x"), ("wheel_sha256", "abc")]]
        for data in bad:
            f.write_text(json.dumps(data))
            with self.subTest(data=data), self.assertRaises(runtime.RuntimeLockError):
                runtime.load_lock(f)


class DocsTest(Base):
    def setUp(self):
        super().setUp()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            body = "# 标题\n".encode()
            m = tarfile.TarInfo("guji-manager-x/doc/a.md")
            m.size = len(body)
            tar.addfile(m, io.BytesIO(body))
        p = mock.patch.object(docs.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(buf.getvalue()))
        self.urlopen = p.start()
        self.addCleanup(p.stop)

    def url(self) -> str:
        return self.urlopen.call_args.args[0].full_url

    def test_default_is_latest_tag_and_cached(self):
        lock = {"version": "9.9.9", "wheel_sha256": "0" * 64, "commit": "refs/tags/v9.9.9"}
        with mock.patch.object(runtime, "load_lock", return_value=lock), \
                mock.patch.dict(os.environ, {"GUJI_MANAGER_DIR": str(self.tmp)}):  # cv 的变量，不能影响文档来源
            text = docs.read("doc/a")
            self.assertTrue(self.url().endswith("/tar.gz/" + lock["commit"].replace("/", "%2F").replace("%2F", "/")))
            self.assertIn("@v9.9.9", text)
            with mock.patch.object(docs, "TTL", -1):  # tag 的内容不会变，过了 TTL 也不重新下载
                docs.read("doc/a")
        self.assertEqual(self.urlopen.call_count, 1)

    def test_branch_override(self):
        with mock.patch.dict(os.environ, {"GUJI_DOCS_REF": "dev"}):
            self.assertIn("没按最新正式版", docs.read("doc/a"))
        self.assertTrue(self.url().endswith("/tar.gz/refs/heads/dev"))


if __name__ == "__main__":
    unittest.main()
