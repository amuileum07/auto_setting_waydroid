import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import waydroid_tools as tools


def process(stdout="", stderr="", code=0):
    return subprocess.CompletedProcess([], code, stdout, stderr)


class ReleaseTests(unittest.TestCase):
    def test_only_newer_stable_tags_link_to_the_release(self):
        release_pages = f"https://github.com/{tools.GITHUB_REPOSITORY}/releases/tag"
        for tag, newer in (
            ("v0.10.0", True), ("0.9.1", True), ("v0.9.0", False),
            ("v0.8.0", False), ("v0.10.0-rc.1", False), ("latest", False), (None, False),
        ):
            payload = json.dumps({"tag_name": tag}).encode()
            with self.subTest(tag=tag), patch.object(tools, "APP_VERSION", (0, 9, 0)), patch.object(
                tools, "urlopen", return_value=io.BytesIO(payload),
            ):
                expected = f"{release_pages}/{tag}" if newer else None
                self.assertEqual(tools.get_update_url(), expected)

    def test_unavailable_release_check_is_silent(self):
        with patch.object(tools, "urlopen", side_effect=TimeoutError):
            self.assertIsNone(tools.get_update_url())
        for payload in (b"invalid JSON", b"[]"):
            with self.subTest(payload=payload), patch.object(tools, "urlopen", return_value=io.BytesIO(payload)):
                self.assertIsNone(tools.get_update_url())


class PropertyTests(unittest.TestCase):
    def test_invalid_input_stops_batch_before_any_command(self):
        with patch.object(tools, "_run") as run:
            with self.assertRaisesRegex(tools.ToolError, "fake_wifi"):
                tools.apply_props({"multi_windows": "true", "fake_wifi": "com.example bad"})
            run.assert_not_called()

    def test_unset_property_and_verify_readback(self):
        with patch.object(tools, "_run", side_effect=[
            process("Session:\tRUNNING\n"),
            process("true\n"),
            process(),
            process(),
        ]) as run:
            tools.apply_props({"reverse_scrolling": ""})
        self.assertEqual(run.call_args_list[2].args, (
            "waydroid", "prop", "set", "persist.waydroid.reverse_scrolling", "",
        ))

    def test_waydroid_can_report_an_apply_failure_with_exit_status_zero(self):
        with patch.object(tools, "_run", side_effect=[
            process("Session:\tRUNNING\n"),
            process("true\n"),
            process("WayDroid session is stopped.\n"),
        ]):
            with self.assertRaisesRegex(tools.ToolError, "session is stopped"):
                tools.apply_props({"multi_windows": "true", "suspend": "false"})

    def test_read_props_requires_running_session(self):
        with patch.object(tools, "_run", return_value=process("Session: STOPPED")) as run:
            with self.assertRaisesRegex(tools.ToolError, "Launch Waydroid"):
                tools.read_props()
            run.assert_called_once_with("waydroid", "status")


class DeviceIdTests(unittest.TestCase):
    def test_extracts_only_decimal_gsf_value_after_desktop_authorization(self):
        with patch.object(tools, "_run", side_effect=[
            process("Session: RUNNING"),
            process("12345\nGSF_ID:12345678901234567890\n"),
        ]) as run:
            self.assertEqual(tools.get_device_id(graphical=True), "12345678901234567890")
        command = run.call_args.args
        self.assertEqual(command[:7], (
            "pkexec", "--disable-internal-agent", "waydroid", "shell", "--", "sh", "-c",
        ))
        self.assertIn("sqlite3 -readonly", command[7])

    def test_missing_gapps_pending_id_and_denied_authorization_have_distinct_errors(self):
        for result, error_key in [
            (process("GSF_MISSING\n"), "gsf_missing"),
            (process("GSF_ID:\n"), "gsf_pending"),
            (process(code=126), "gsf_auth_canceled"),
            (process("12345\n"), "gsf_read_error"),
        ]:
            with self.subTest(error_key=error_key), patch.object(
                tools, "_run", side_effect=[process("Session: RUNNING"), result],
            ):
                with self.assertRaises(tools.ToolError) as exc:
                    tools.get_device_id(graphical=True)
                self.assertEqual(exc.exception.translation_key, error_key)


class ReportTests(unittest.TestCase):
    def test_default_report_retains_only_selected_status_fields(self):
        with patch.object(tools, "_report_command", side_effect=[
            "89efd90", "1.6.3",
            "Session: RUNNING\nContainer: FROZEN\nVendor type: MAINLINE\n"
            "Session user: example\nIP address: 192.168.1.9\n",
            "LoadState=loaded\nActiveState=active\nSubState=running\nResult=success\n",
        ]), patch.object(tools, "_log_excerpt") as excerpt:
            report = tools.build_report()
        self.assertIn("Waydroid session: RUNNING", report)
        self.assertIn("Container service ActiveState: active", report)
        self.assertNotIn("example", report)
        self.assertNotIn("192.168.1.9", report)
        excerpt.assert_not_called()

    def test_opt_in_log_tail_masks_common_identifiers(self):
        with tempfile.TemporaryDirectory() as temp:
            data_dir = Path(temp)
            (data_dir / "waydroid.log").write_text(
                "Old event\n" + "loading\n" * 100
                + "Wayland error at /home/alex/.config; peer 192.168.1.9\n"
                + "android_id: 1234567890000000\n", encoding="utf-8",
            )
            with patch.object(tools, "WAYDROID_DIR", data_dir), patch.object(
                tools, "_report_command", return_value="",
            ):
                report = tools.build_report(include_logs=True)
        self.assertIn("Wayland error at /home/[user]/.config; peer [IP]", report)
        for omitted in ("Old event", "192.168.1.9", "1234567890000000", "/home/alex"):
            self.assertNotIn(omitted, report)
