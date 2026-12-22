#!/usr/bin/env python3
"""Regression tests for the JSON release stamp and URL validation."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).with_name("release-stamp-v2.py")
SPEC = importlib.util.spec_from_file_location("release_stamp_v2", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

VERIFY_SPEC = importlib.util.spec_from_file_location(
    "verify_artifacts", Path(__file__).with_name("verify-artifacts.py"))
VERIFY = importlib.util.module_from_spec(VERIFY_SPEC)
VERIFY_SPEC.loader.exec_module(VERIFY)


class ReleaseStampTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="rd03v2-stamp-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "etc/rd03v2-release"

    def test_round_trip_production_and_ci_urls(self):
        for url in (
            "https://adcds.github.io/openwrt-xiaomi-ax3000t-rd03v2/v2/v2.2.0/packages.adb",
            "https://example.invalid/rd03v2-ci/packages.adb",
        ):
            stamp = MODULE.write_stamp(self.path, "v2.2.0", "kuncy7/openwrt-nss-edma release " + "a" * 40,
                                       "0123456789abcdef", url)
            self.assertEqual(MODULE.read_stamp(self.path), stamp)
            self.assertEqual(MODULE.read_stamp(self.path)["repository_url"], url)

    def test_rejects_shell_injection_and_noncanonical_urls(self):
        invalid = (
            "https://host.example/path/packages.adb'; touch /tmp/pwned; #",
            "https://host.example/path/packages.adb%27",
            "http://host.example/path/packages.adb",
            "https://user@host.example/path/packages.adb",
            "https://host.example:443/path/packages.adb",
            "https://host.example/path/packages.adb?next=x",
            "https://host.example/path/packages.adb#fragment",
            "https://host.example/a/../packages.adb",
            "https://host.example/a//packages.adb",
            "https://host.example/path with space/packages.adb",
            # urlsplit() strips leading ASCII spaces before parsing; reject the original value.
            " https://host.example/path/packages.adb",
            "https://host.example/path/packages.adb ",
            # urlsplit() strips these controls, so the pre-parse guard must reject them.
            "https://host.example/a\nb/packages.adb",
            "https://host.example/a\rb/packages.adb",
            "https://host.example/a\tb/packages.adb",
            "https://-bad.example/path/packages.adb",
        )
        for url in invalid:
            with self.subTest(url=url), self.assertRaises(ValueError):
                MODULE.validate_repository_url(url)

    def test_rejects_invalid_tags_and_feed_hashes(self):
        for tag in ("", "../release", "release';id", "tag with spaces", "-leading"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                MODULE.validate_tag(tag)
        with self.assertRaises(ValueError):
            MODULE.write_stamp(self.path, "v2.2", "base", "not-a-hash",
                               "https://host.example/path/packages.adb")

    def test_reads_legacy_stamp_as_data_without_shell_evaluation(self):
        legacy = (
            "RD03V2_TAG='v2.1.0'\n"
            "RD03V2_BASE='kuncy7/openwrt-nss-edma release " + "a" * 40 + "'\n"
            "RD03V2_FEEDS_LOCK='0123456789abcdef'\n"
            "RD03V2_REPO='https://example.invalid/rd03v2-ci/packages.adb'\n"
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(legacy, encoding="utf-8")
        self.assertEqual(MODULE.read_stamp(self.path)["tag"], "v2.1.0")

        legacy_http = legacy.replace("https://example.invalid", "http://example.invalid")
        self.path.write_text(legacy_http, encoding="utf-8")
        self.assertEqual(
            MODULE.read_stamp(self.path)["repository_url"],
            "http://example.invalid/rd03v2-ci/packages.adb",
        )

        malicious = legacy.replace("v2.1.0", "v2.1.0';touch /tmp/rd03v2-pwned;#")
        self.path.write_text(malicious, encoding="utf-8")
        with self.assertRaises(ValueError):
            MODULE.read_stamp(self.path)

    def test_artifact_verifier_reads_current_json_stamp(self):
        stamp = MODULE.write_stamp(
            self.path, "v2.2.0", "base " + "a" * 40, "0123456789abcdef",
            "https://example.invalid/rd03v2-ci/packages.adb")
        parsed = VERIFY.stamp(json.dumps(stamp))
        self.assertEqual(parsed, {
            "RD03V2_TAG": stamp["tag"],
            "RD03V2_BASE": stamp["base"],
            "RD03V2_FEEDS_LOCK": stamp["feeds_lock_sha256"],
            "RD03V2_REPO": stamp["repository_url"],
        })

    def test_artifact_verifier_keeps_legacy_stamp_compatibility(self):
        legacy = (
            "RD03V2_TAG='v2.1.0'\\n"
            "RD03V2_BASE='base " + "a" * 40 + "'\\n"
            "RD03V2_FEEDS_LOCK='0123456789abcdef'\\n"
            "RD03V2_REPO='http://example.invalid/rd03v2-ci/packages.adb'\\n"
        )
        self.assertEqual(VERIFY.stamp(legacy)["RD03V2_TAG"], "v2.1.0")
        self.assertEqual(
            VERIFY.stamp(legacy)["RD03V2_REPO"],
            "http://example.invalid/rd03v2-ci/packages.adb")

    def test_artifact_verifier_rejects_duplicate_json_stamp_fields(self):
        duplicate = (
            '{"format":1,"tag":"x","tag":"y","base":"b",'
            '"feeds_lock_sha256":"0123456789abcdef",'
            '"repository_url":"https://host.example/packages.adb"}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            VERIFY.stamp(duplicate)

    def test_rejects_duplicate_and_unknown_json_fields(self):
        duplicate = '{"format":1,"tag":"x","tag":"y","base":"b","feeds_lock_sha256":"0123456789abcdef","repository_url":"https://host.example/packages.adb"}'
        self.path.parent.mkdir(parents=True)
        self.path.write_text(duplicate, encoding="utf-8")
        with self.assertRaises(ValueError):
            MODULE.read_stamp(self.path)
        extra = {
            "format": 1, "tag": "v2", "base": "b", "feeds_lock_sha256": "0123456789abcdef",
            "repository_url": "https://host.example/packages.adb", "shell": "must-not-be-evaluated",
        }
        self.path.write_text(json.dumps(extra), encoding="utf-8")
        with self.assertRaises(ValueError):
            MODULE.read_stamp(self.path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
