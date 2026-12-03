import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get("WAYDROID_TEST_BASH") or (shutil.which("bash") if sys.platform != "win32" else None)
MOCKED_COMMANDS = """
sudo() {
    printf 'sudo %s\\n' "$*"
    case "$*" in
        '-n -v') [[ "$WAYDROID_TEST_SUDO" == available ]] ;;
        '-n systemctl '*) true ;;
        '-n umount '*) [[ "$WAYDROID_TEST_UNMOUNT" == success ]] || return 1
            mounted=false ;;
        '-n rm '*|'-n env '*) true ;;
        *) exit 90 ;;
    esac
}
mounted=true
mountpoint() { "$mounted"; }
rm() { printf 'rm %s\\n' "$*"; }
waydroid() { true; }
xdg-user-dir() { echo /fake-desktop; }
source "$0" "$@"
"""


@unittest.skipUnless(BASH, "Requires Bash. Set WAYDROID_TEST_BASH to use Git Bash on Windows.")
class SetupScriptTests(unittest.TestCase):
    def run_script(self, script, *args, answer="", sudo="available", unmount="success"):
        return subprocess.run(
            [BASH, "--noprofile", "--norc", "-c", MOCKED_COMMANDS, (ROOT / script).as_posix(), *args],
            env={**os.environ, "WAYDROID_TEST_SUDO": sudo, "WAYDROID_TEST_UNMOUNT": unmount},
            input=answer, encoding="utf-8", capture_output=True, timeout=5,
        )

    def test_help_and_invalid_options_do_not_request_sudo(self):
        for script in ("install.sh", "uninstall.sh"):
            with self.subTest(script=script):
                help_result = self.run_script(script, "--help")
                bad_option = self.run_script(script, "--unexpected")
                self.assertEqual(help_result.returncode, 0)
                self.assertEqual(bad_option.returncode, 2)
                self.assertNotRegex(help_result.stdout, r"(?m)^sudo ")
                self.assertNotRegex(bad_option.stdout, r"(?m)^sudo ")
        self.assertEqual(self.run_script("install.sh", "--image").returncode, 2)

    def test_declining_aborts_both_scripts_before_any_sudo_command(self):
        for script in ("install.sh", "uninstall.sh"):
            with self.subTest(script=script):
                result = self.run_script(script, answer="n\n")
                self.assertEqual(result.returncode, 0)
                self.assertNotIn("sudo ", result.stdout)

    def test_yes_requires_noninteractive_sudo_before_mutation(self):
        for script, flag in (("install.sh", "-y"), ("uninstall.sh", "--yes")):
            with self.subTest(script=script):
                result = self.run_script(script, flag, sudo="denied")
                self.assertEqual(result.returncode, 1)
                self.assertIn("sudo -v", result.stderr)
                self.assertEqual(result.stdout.count("sudo "), 1)
                self.assertIn("sudo -n -v", result.stdout)

    def test_uninstall_checks_shared_mount_before_any_delete(self):
        blocked = self.run_script("uninstall.sh", "--yes", unmount="failure")
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("Could not unmount", blocked.stderr)
        self.assertNotIn("rm -", blocked.stdout)
        allowed = self.run_script("uninstall.sh", "--yes")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertLess(allowed.stdout.index("sudo -n umount"), allowed.stdout.index("sudo -n rm"))
