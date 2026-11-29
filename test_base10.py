"""Pure local fixtures; never starts VIctory, cargo, SDK or the title."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import base10


class PortablePlanTests(unittest.TestCase):
    def setUp(self):
        parent = Path(os.environ.get("BASE10_TEST_ROOT", tempfile.gettempdir())).resolve()
        parent.mkdir(parents=True, exist_ok=True)
        self.parent = parent
        self.temp = tempfile.TemporaryDirectory(prefix="base10-test-", dir=parent)
        self.root = Path(self.temp.name).resolve()
        self.assertEqual(self.root.parent, parent)
        self.bin = self.root / "runtime & espacio"
        self.game = self.root / "juego propio"
        self.bin.mkdir()
        self.game.mkdir()
        self.exe = self.bin / "victory.exe"
        self.title = self.game / "game.exe"
        self.exe.write_bytes(b"fixture; never execute")
        self.title.write_bytes(b"fixture; never execute")
        self.config = {"victory_exe": str(self.exe), "game_exe": str(self.title),
                       "state_root": str(self.root / "estado privado")}

    def tearDown(self):
        # Restrict the recursive fixture cleanup to the exact directory we created.
        assert self.root.parent == self.parent and self.root.name.startswith("base10-test-")
        self.temp.cleanup()

    def get(self, **changes):
        return base10.plan({**self.config, **changes}, {"PATH": "fixture", "VICTORY_PRELOAD": "1", "VICTORY_WAVE_FOLDED": "1"}, check_binary=False)

    def sdk(self):
        sdk = self.root / "sdk"
        sdk.mkdir()
        for name in base10.SDK_FILES:
            (sdk / name).write_bytes(b"fixture; never load")
        return str(sdk)

    def test_raw_core_and_base(self):
        p = self.get()
        self.assertEqual(p["settings"]["VICTORY_MENU_DLSS"], "off")
        self.assertEqual(p["settings"]["VICTORY_MENU_FRAMEGEN"], "0")
        self.assertEqual(p["switches"]["VICTORY_BVH_BUILDER"], "0")
        self.assertNotIn("--framegen", p["argv"])
        self.assertEqual(p["switches"]["VICTORY_ALIAS_TARGETS"], "0")
        self.assertEqual(p["switches"]["VICTORY_DYNAMIC_SLOTS"], "393216")
        self.assertEqual(p["switches"]["VICTORY_PROCESS_MEMORY"], "0")

    def test_quality_without_fg(self):
        p = self.get(preset="dlss-quality", streamline_dir=self.sdk())
        self.assertEqual(p["settings"]["VICTORY_MENU_DLSS"], "quality")
        self.assertEqual(p["settings"]["VICTORY_MENU_FRAMEGEN"], "0")
        self.assertIn("--no-framegen-ready", p["argv"])

    def test_fg2_is_two_not_legacy_one(self):
        p = self.get(preset="dlss-quality-fg2", streamline_dir=self.sdk())
        self.assertEqual(p["argv"][p["argv"].index("--framegen") + 1], "2")
        self.assertEqual(p["settings"]["VICTORY_MENU_FRAMEGEN"], "2")
        self.assertNotIn("--no-framegen-ready", p["argv"])

    def test_all_on_requires_own_builder(self):
        sdk = self.sdk()
        with self.assertRaisesRegex(ValueError, "XboxBvhBuilder"):
            self.get(preset="todo-experimental", streamline_dir=sdk)
        (self.game / "XboxBvhBuilder.dll").write_bytes(b"fixture")
        p = self.get(preset="todo-experimental", streamline_dir=sdk)
        self.assertEqual(p["switches"]["VICTORY_BVH_BUILDER"], "1")
        self.assertEqual(p["switches"]["VICTORY_RAYMISS_KEEP"], "1")

    def test_inherited_variables_are_removed_sdk_is_early(self):
        p = self.get(preset="dlss-quality", streamline_dir=self.sdk())
        self.assertNotIn("VICTORY_PRELOAD", p["env"])
        self.assertNotIn("VICTORY_WAVE_FOLDED", p["env"])
        self.assertEqual(p["env"]["VICTORY_STREAMLINE_DIR"], str(self.root / "sdk"))
        self.assertNotIn("VICTORY_DLSS", p["env"])
        self.assertTrue(any(s.startswith("VICTORY_STREAMLINE_DIR=") for s in p["argv"]))

    def test_arguments_are_tokens_metacharacters_not_evaluated(self):
        p = self.get()
        self.assertEqual(p["argv"][0], str(self.exe))
        self.assertEqual(p["argv"][2], str(self.title))
        self.assertIsInstance(p["argv"], list)

    def test_no_write_or_process_on_plan(self):
        with patch.object(base10.subprocess, "Popen", side_effect=AssertionError("launch")), patch.object(base10.subprocess, "run", side_effect=AssertionError("query")):
            self.get()
        self.assertFalse(Path(self.config["state_root"]).exists())

    def test_missing_sdk_rejected_before_launch(self):
        with self.assertRaisesRegex(ValueError, "Falta SDK"):
            self.get(preset="dlss-quality")

    def test_unknown_official_binary_rejected(self):
        with self.assertRaisesRegex(ValueError, "sin identidad"):
            base10.verify_binary(self.exe)

    def test_receipt_hash_not_just_filename(self):
        receipt = {"schema_version": 1, "upstream_commit": base10.PIN,
                   "executable_sha256": base10.digest(self.exe),
                   "source_manifest_sha256": base10.digest(base10.HERE / "fuente-base10.json"),
                   "patch_sha256": base10.digest(base10.HERE / "patches/0001-base10.patch")}
        self.exe.with_name(self.exe.name + ".base10.json").write_text(json.dumps(receipt), encoding="utf-8")
        self.assertIn("Reconstrucción", base10.verify_binary(self.exe))
        self.exe.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "sin identidad"):
            base10.verify_binary(self.exe)

    def test_private_profile_caches_shared_local_progress(self):
        a = self.get()
        b = self.get(preset="dlss-quality", streamline_dir=self.sdk())
        self.assertNotEqual(a["home"], b["home"])
        self.assertNotEqual(a["cache"], b["cache"])
        self.assertEqual(a["data"], b["data"])
        self.assertEqual(a["env"]["VICTORY_CONFIG"], str(Path(a["home"]) / "victory.toml"))

    def test_prepare_never_overwrites_progress(self):
        p = self.get()
        base10.prepare(p)
        save = Path(p["data"]) / "own-save.dat"
        save.write_bytes(b"own data")
        base10.prepare(p)
        self.assertEqual(save.read_bytes(), b"own data")
        self.assertTrue((Path(p["home"]) / "victory-settings.anterior.txt").is_file())

    def test_foreign_state_and_nested_runtime_rejected(self):
        state = Path(self.config["state_root"])
        state.mkdir()
        (state / "foreign.txt").write_text("preserve")
        with self.assertRaisesRegex(ValueError, "ajenos"):
            base10.prepare(self.get())
        with self.assertRaisesRegex(ValueError, "independiente"):
            self.get(state_root=str(self.bin / "state"))

    def test_unknown_config_or_invalid_bool_rejected(self):
        with self.assertRaisesRegex(ValueError, "desconocidas"):
            self.get(extra_args="--set VICTORY_PRELOAD=1")
        with self.assertRaisesRegex(ValueError, "true o false"):
            self.get(rt_experimental="false")

    def test_python311_reparse_attributes_rejected_before_resolve(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        with patch.object(Path, "lstat", return_value=info), patch.object(Path, "resolve", side_effect=AssertionError("must reject before resolve")):
            with self.assertRaisesRegex(ValueError, "junctions"):
                base10.absolute(self.config["state_root"], "state_root", no_reparse=True)


if __name__ == "__main__":
    unittest.main()
