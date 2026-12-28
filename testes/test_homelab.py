import http.client
import os
import pathlib
import subprocess
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "homelab.sh"
TABLET = ROOT / "scripts" / "tablet.sh"


class HomelabTests(unittest.TestCase):
    def run_script(self, command, home, extra_env=None, source=SCRIPT, cwd=None):
        env = os.environ.copy()
        env.update({"HOME": str(home), "PATH": "/usr/bin:/bin", "PREFIX": "/data/data/com.termux/files/usr", "TERMUX_VERSION": "0.118.3"})
        if extra_env:
            env.update(extra_env)
        return subprocess.run(["bash", str(source), command], env=env, cwd=cwd, text=True, capture_output=True, timeout=10)

    def test_tablet_boot_preserves_foreign_content_and_reversible_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / "data/data/com.termux/files"
            home = base / "home"
            private = home / "sagi"
            private.mkdir(parents=True)
            (private / "index.html").write_text("page")
            (private / "sagi.py").write_text("# local")
            (private / "memory.py").write_text("# local memory")
            script = private / "tablet.sh"
            script.write_bytes(TABLET.read_bytes())
            env = {"HOME": str(home), "PREFIX": str(base / "usr"), "PATH": "/usr/bin:/bin"}
            boot = home / ".termux/boot"
            boot.mkdir(parents=True)
            foreign = boot / "10-other"
            foreign.write_text("keep me\n")
            result = subprocess.run(["bash", str(script), "ativar"], env={**os.environ, **env}, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            installed = boot / "90-sagi"
            self.assertIn("#!/data/data/com.termux/files/usr/bin/sh\nexec python -I -B '" + str(private) + "/sagi.py' offline --estado-local\n", installed.read_text())
            duplicate = subprocess.run(["bash", str(script), "ativar"], env={**os.environ, **env}, text=True, capture_output=True)
            self.assertEqual(duplicate.returncode, 0, duplicate.stderr)
            self.assertEqual(foreign.read_text(), "keep me\n")
            (private / "memory.py").unlink()
            disabled = subprocess.run(["bash", str(script), "desativar"], env={**os.environ, **env}, text=True, capture_output=True)
            self.assertEqual(disabled.returncode, 0, disabled.stderr)
            self.assertFalse(installed.exists())
            saved = pathlib.Path(disabled.stdout.split("guardado em ", 1)[1].split(";", 1)[0])
            self.assertTrue(saved.is_file())
            saved_content = saved.read_text()
            repeated = subprocess.run(["bash", str(script), "desativar"], env={**os.environ, **env}, text=True, capture_output=True)
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("já desativado", repeated.stdout)
            self.assertEqual(saved.read_text(), saved_content)
            self.assertEqual(foreign.read_text(), "keep me\n")
            (private / "memory.py").write_text("# local memory")
            installed.write_text("foreign boot data\n")
            import shlex
            restore = shlex.split(disabled.stdout.split('restaure com ', 1)[1])
            result = subprocess.run(restore, env={**os.environ, **env}, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(installed.read_text(), "foreign boot data\n")
            self.assertEqual(saved.read_text(), saved_content)
            refused = subprocess.run(["bash", str(script), "desativar"], env={**os.environ, **env}, text=True, capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(installed.read_text(), "foreign boot data\n")

    def test_tablet_activation_refuses_missing_symlinked_or_irregular_sources(self):
        for name in ("index.html", "sagi.py", "memory.py"):
            for kind in ("missing", "symlink", "directory"):
                with self.subTest(name=name, kind=kind), tempfile.TemporaryDirectory() as tmp:
                    base = pathlib.Path(tmp) / "data/data/com.termux/files"
                    home = base / "home"
                    private = home / "sagi"
                    private.mkdir(parents=True)
                    for filename in ("index.html", "sagi.py", "memory.py"):
                        (private / filename).write_text("local")
                    script = private / "tablet.sh"
                    script.write_bytes(TABLET.read_bytes())
                    source = private / name
                    source.unlink()
                    if kind == "symlink":
                        target = private / "source"
                        target.write_text("preserve\n")
                        source.symlink_to(target)
                    elif kind == "directory":
                        source.mkdir()
                    result = self.run_script("ativar", home, {"PREFIX": str(base / "usr")}, source=script)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"{name} deve ser arquivo regular, sem link.", result.stderr)
                    self.assertFalse((home / ".termux").exists())
                    if kind == "symlink":
                        self.assertTrue(source.is_symlink())
                        self.assertEqual(target.read_text(), "preserve\n")

    def test_verify_ignores_malicious_sqlite_module_in_working_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp) / "home"
            home.mkdir()
            marker = pathlib.Path(tmp) / "sqlite-imported"
            (pathlib.Path(tmp) / "sqlite3.py").write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\nraise RuntimeError('malicious sqlite3')\n")
            result = self.run_script("verificar", home, cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(marker.exists())

    def test_verify_checks_python_sqlite_and_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_script("verificar", pathlib.Path(tmp))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python", result.stdout)
        self.assertIn("SQLite", result.stdout)
        self.assertIn("espaço", result.stdout.lower())

    def test_server_health_and_rejects_bad_route_and_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.Popen(["bash", str(SCRIPT), "iniciar"], cwd=tmp, env={**os.environ, "HOME": tmp}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                ready = proc.stdout.readline().strip()
                self.assertEqual(ready, "homelab listening on 127.0.0.1:8766", proc.stderr.read() if proc.poll() is not None else "server did not signal readiness")
                conn = http.client.HTTPConnection("127.0.0.1", 8766, timeout=1)
                conn.request("GET", "/health", headers={"Host": "127.0.0.1:8766"})
                response = conn.getresponse()
                body = response.read().decode()
                conn.close()
                self.assertEqual(response.status, 200)
                for field in ("uptime_seconds", "free_bytes", "cpu_seconds", "peak_rss_bytes"):
                    self.assertIn(field, body)
                conn = http.client.HTTPConnection("127.0.0.1", 8766, timeout=1)
                conn.request("GET", "/private", headers={"Host": "127.0.0.1:8766"})
                self.assertEqual(conn.getresponse().status, 404)
                conn.close()
                conn = http.client.HTTPConnection("127.0.0.1", 8766, timeout=1)
                conn.request("GET", "/health", headers={"Host": "example.com"})
                self.assertEqual(conn.getresponse().status, 400)
                conn.close()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=3)
                proc.stdout.close()
                proc.stderr.close()

    def test_install_refuses_symlink_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp) / "home"
            home.mkdir()
            fakebin = pathlib.Path(tmp) / "bin"
            fakebin.mkdir()
            pkg = fakebin / "pkg"
            pkg.write_text("#!/bin/sh\nexit 0\n")
            pkg.chmod(0o755)
            bin_dir = home / ".local/bin"
            bin_dir.mkdir(parents=True)
            sentinel = pathlib.Path(tmp) / "sentinel"
            sentinel.write_text("preserve\n")
            (bin_dir / "sagi-homelab").symlink_to(sentinel)
            result = self.run_script("instalar", home, {"PATH": f"{fakebin}:/usr/bin:/bin"})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("link simbólico", result.stderr)
            self.assertEqual(sentinel.read_text(), "preserve\n")

    def test_install_update_and_recovery_use_distinct_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp) / "home"
            home.mkdir()
            fakebin = pathlib.Path(tmp) / "bin"
            fakebin.mkdir()
            pkg = fakebin / "pkg"
            pkg.write_text("#!/bin/sh\nexit 0\n")
            pkg.chmod(0o755)
            env = {"PATH": f"{fakebin}:/usr/bin:/bin"}
            source2 = pathlib.Path(tmp) / "homelab-v2.sh"
            source2.write_bytes(SCRIPT.read_bytes() + b"\n# reviewed second version\n")
            installed = self.run_script("instalar", home, env)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            target = home / ".local/bin/sagi-homelab"
            original = target.read_bytes()
            refused = self.run_script("instalar", home, env)
            self.assertNotEqual(refused.returncode, 0)
            unchanged = self.run_script("atualizar", home, env)
            self.assertNotEqual(unchanged.returncode, 0)
            self.assertIn("idêntico", unchanged.stderr)
            updated = self.run_script("atualizar", home, env, source=source2)
            self.assertEqual(updated.returncode, 0, updated.stderr)
            backup = home / ".local/share/sagi-homelab/backups/sagi-homelab.sh"
            self.assertEqual(backup.read_bytes(), original)
            self.assertEqual(target.read_bytes(), source2.read_bytes())
            source3 = pathlib.Path(tmp) / "homelab-v3.sh"
            source3.write_bytes(SCRIPT.read_bytes() + b"\n# third version\n")
            blocked = self.run_script("atualizar", home, env, source=source3)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("backup já existe", blocked.stderr)
            target.write_text("corrompido\n")
            recovered = self.run_script("recuperar", home, env)
            self.assertEqual(recovered.returncode, 0, recovered.stderr)
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(backup.read_bytes(), original)

    def test_recovery_refuses_symlinked_directory_and_irregular_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp) / "home"
            home.mkdir()
            fakebin = pathlib.Path(tmp) / "bin"
            fakebin.mkdir()
            pkg = fakebin / "pkg"
            pkg.write_text("#!/bin/sh\nexit 0\n")
            pkg.chmod(0o755)
            env = {"PATH": f"{fakebin}:/usr/bin:/bin"}
            backup = home / ".local/share/sagi-homelab/backups/sagi-homelab.sh"
            backup.parent.mkdir(parents=True)
            backup.write_bytes(SCRIPT.read_bytes())
            local = home / ".local"
            local.rename(home / "local-real")
            local.symlink_to(home / "local-real", target_is_directory=True)
            result = self.run_script("recuperar", home, env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("link simbólico", result.stderr)
            local.unlink()
            (home / "local-real").rename(home / ".local")
            target = home / ".local/bin/sagi-homelab"
            target.parent.mkdir()
            target.mkdir()
            irregular = self.run_script("recuperar", home, env)
            self.assertNotEqual(irregular.returncode, 0)
            self.assertIn("não é arquivo regular", irregular.stderr)


if __name__ == "__main__":
    unittest.main()
