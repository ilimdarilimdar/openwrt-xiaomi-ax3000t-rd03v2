#!/usr/bin/env python3
"""Regression tests for the PREPARE_ONLY tree fingerprint."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE_PATH = Path(__file__).with_name("prepared-tree-v2.py")
SPEC = importlib.util.spec_from_file_location("prepared_tree_v2", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


class PreparedTreeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="rd03v2-prepared-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / "project"
        self.project.mkdir()
        git(self.project, "init", "-q")
        git(self.project, "config", "user.name", "RD03v2 project test")
        git(self.project, "config", "user.email", "rd03v2-project-test@example.invalid")
        (self.project / "project-input.txt").write_text("project baseline\n", encoding="utf-8")
        git(self.project, "add", "project-input.txt")
        git(self.project, "commit", "-m", "project baseline")
        self.tree = self.root / "openwrt"
        self.tree.mkdir()
        git(self.tree, "init", "-q")
        git(self.tree, "config", "user.name", "RD03v2 test")
        git(self.tree, "config", "user.email", "rd03v2-test@example.invalid")
        (self.tree / "tracked.txt").write_text("baseline\n", encoding="utf-8")
        git(self.tree, "add", "tracked.txt")
        git(self.tree, "commit", "-m", "baseline")
        for name in (".config", ".config.v2-wanted", "diffconfig.txt", "feeds.conf.default",
                     "files/etc/rd03v2-release", "files/etc/apk/repositories.d/distfeeds.list"):
            path = self.tree / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name + "\n", encoding="utf-8")
        feed = self.tree / "feeds/nss"
        feed.mkdir(parents=True)
        git(feed, "init", "-q")
        git(feed, "config", "user.name", "RD03v2 test")
        git(feed, "config", "user.email", "rd03v2-test@example.invalid")
        (feed / "base.txt").write_text("feed baseline\n", encoding="utf-8")
        git(feed, "add", "base.txt")
        git(feed, "commit", "-m", "feed baseline")
        self.manifest = self.root / "v2-validation/prepared.json"

    def test_unchanged_tree_passes(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        self.assertTrue(MODULE.verify_manifest(self.tree, self.manifest, self.project))

    def test_config_change_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        (self.tree / ".config").write_text("changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "control_files"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_tracked_source_change_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        (self.tree / "tracked.txt").write_text("modified\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "root_repository"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_feed_untracked_change_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        (self.tree / "feeds/nss/overlay.patch").write_text("new patch\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "feeds"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_feed_package_symlink_change_is_detected(self):
        link = self.tree / "package/feeds/nss/test-package"
        link.parent.mkdir(parents=True)
        (self.tree / "feeds/nss/other.txt").write_text("other\\n", encoding="utf-8")
        link.symlink_to("../../../feeds/nss/base.txt")
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        link.unlink()
        link.symlink_to("../../../feeds/nss/other.txt")
        with self.assertRaisesRegex(ValueError, "feed_links"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_project_source_change_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        (self.project / "project-input.txt").write_text("changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "project_repository"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_generated_kconfig_metadata_change_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        generated = self.tree / "tmp/.config-package.in"
        generated.parent.mkdir(parents=True, exist_ok=True)
        generated.write_text("changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "generated_dirs"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_generated_tmp_root_replacement_is_detected(self):
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        generated = self.tree / "tmp"
        generated.write_text("not a directory\\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "generated_dirs"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_old_manifest_format_is_rejected(self):
        import json
        MODULE.write_manifest(self.tree, self.manifest, self.project)
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["format"] = 1
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsupported or malformed"):
            MODULE.verify_manifest(self.tree, self.manifest, self.project)

    def test_manifest_must_be_outside_both_worktrees(self):
        with self.assertRaisesRegex(ValueError, "outside both"):
            MODULE.write_manifest(self.tree, self.tree / ".prepared.json", self.project)
        with self.assertRaisesRegex(ValueError, "outside both"):
            MODULE.write_manifest(self.tree, self.project / ".prepared.json", self.project)


if __name__ == "__main__":
    unittest.main(verbosity=2)
