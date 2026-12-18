import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from server.configure import configure


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "数据"
        self.state = self.root / "state"
        self.client = self.root / "client.json"
        self.settings = self.state / "settings.json"
        self.assets = Path(temp.name) / "client files"
        self.assets.mkdir()
        (self.assets / "DATA.GRF").write_bytes(b"fixture")
        self.log = io.StringIO()
        capture = contextlib.redirect_stdout(self.log)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def test_preview_and_first_run(self):
        (self.assets / "BGM").mkdir()
        configure(self.root, self.assets)
        self.assertFalse(self.root.exists())
        configure(self.root, self.assets, True)
        client = json.loads(self.client.read_bytes())
        self.assertEqual(client["vm_ram_mib"], 4096)
        self.assertEqual(client["mode"], "host")
        self.assertIs(client["lan"], False)
        self.assertEqual(client["data_grf"], str(self.assets / "DATA.GRF"))
        self.assertEqual(client["bgm_dir"], str(self.assets / "BGM"))
        self.assertEqual(client["rdata_grf"], "")
        settings = json.loads(self.settings.read_bytes())
        self.assertEqual(settings["hosting_scope"], "local")
        for key in ("prerenewal", "open_registration", "auto_update", "install_update_on_quit"):
            self.assertIs(settings[key], False)
        self.assertIs(settings["population_enable"], True)
        self.assertEqual((settings["population_max"], settings["population_density"]), (100, 25))
        for file in (self.client, self.settings):
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)

    def test_merge_backup_and_idempotence(self):
        self.state.mkdir(parents=True)
        old = b'{"open_registration":true,"custom":"private-value"}'
        self.settings.write_bytes(old)
        self.client.write_text('{"lan":true,"mode":"join","other":42}')
        configure(self.root, self.assets, True)
        self.assertEqual(json.loads(self.client.read_bytes())["other"], 42)
        self.assertEqual(json.loads(self.settings.read_bytes())["custom"], "private-value")
        self.assertNotIn("private-value", self.log.getvalue())
        before = self.client.stat().st_ino
        configure(self.root, self.assets, True)
        self.assertEqual(before, self.client.stat().st_ino)
        backup, = self.state.glob("ro-backup-*")
        self.assertEqual((backup / "settings.json").read_bytes(), old)

    def test_bad_inputs_leave_both_files_alone(self):
        self.state.mkdir(parents=True)
        self.settings.write_bytes(b"{}")
        for raw in (b"{", b"[]", b'{"a":1,"a":2}', b"x" * 1048577):
            self.client.write_bytes(raw)
            with self.assertRaises(ValueError):
                configure(self.root, self.assets, True)
            self.assertEqual(self.settings.read_bytes(), b"{}")
            self.assertEqual(self.client.read_bytes(), raw)
        self.assertFalse(list(self.state.glob("ro-backup-*")))

    def test_conflicts(self):
        self.state.mkdir(parents=True)
        marker = self.state / "prerenewal"
        marker.touch()
        with self.assertRaises(ValueError):
            configure(self.root, self.assets, True)
        marker.unlink()
        self.settings.write_text('{"custom_battle_conf":"population_engine_max_count: 800"}')
        with self.assertRaises(ValueError):
            configure(self.root, self.assets, True)
        self.settings.unlink()
        self.client.symlink_to(self.assets / "DATA.GRF")
        with self.assertRaises(ValueError):
            configure(self.root, self.assets, True)
        self.assertFalse(self.settings.exists())

    def test_missing_or_empty_assets(self):
        grf = self.assets / "DATA.GRF"
        grf.unlink()
        for _ in range(2):
            with self.assertRaises(ValueError):
                configure(self.root, self.assets, True)
            grf.touch()
        self.assertFalse(self.root.exists())
