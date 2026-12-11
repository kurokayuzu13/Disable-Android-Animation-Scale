"""Host-side shell integration tests; fake Android commands, not device validation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
KEYS = ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale')
ORIGINAL = dict(zip(KEYS, ('1.0', '0.5', 'null')))

FAKE = '''#!/usr/bin/python3
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
base = pathlib.Path(os.environ['FAKE_ANDROID'])
if name == 'getprop':
    print(os.environ.get('FAKE_BOOT', '1')); sys.exit(0)
if name == 'sleep':
    sys.exit(0)
args = sys.argv[1:]
with (base / 'calls').open('a') as f: f.write(' '.join(args) + '\\n')
if os.environ.get('FAKE_READ_FAIL') in ('1', args[2]) and args[0] == 'get': sys.exit(1)
if os.environ.get('FAKE_WRITE_FAIL') == args[2] and args[0] == 'put': sys.exit(1)
state = json.loads((base / 'settings.json').read_text())
if args[0] == 'get': print(state.get(args[2], 'null'))
elif args[0] == 'put':
    state[args[2]] = args[3]
    (base / 'settings.json').write_text(json.dumps(state))
elif args[0] == 'delete':
    state.pop(args[2], None)
    (base / 'settings.json').write_text(json.dumps(state))
else: sys.exit(2)
'''


class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.module = self.root / 'module'
        self.module.mkdir()
        for name in ('service.sh', 'action.sh', 'uninstall.sh', 'lib.sh'):
            shutil.copy2(SOURCE / name, self.module / name)
        shutil.copy2(SOURCE / 'module.prop', self.module / 'module.prop')
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ('settings', 'getprop', 'sleep'):
            path = self.bin / name
            path.write_text(FAKE)
            path.chmod(0o755)
        self.db = self.root / 'settings.json'
        self.db.write_text(json.dumps(ORIGINAL))
        self.env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'], FAKE_ANDROID=str(self.root))

    def run_script(self, name, **env):
        return subprocess.run(['/bin/sh', str(self.module / name)], env=dict(self.env, **env),
                              capture_output=True, text=True, timeout=10)

    def values(self):
        return json.loads(self.db.read_text())

    def state_files(self):
        return sorted(p.name for p in self.module.iterdir()
                      if p.name not in ('service.sh', 'action.sh', 'uninstall.sh', 'lib.sh', 'module.prop'))

    def description(self):
        text = (self.module / 'module.prop').read_text()
        return [line for line in text.splitlines() if line.startswith('description=')][0]

    # --- Indicator -----------------------------------------------------

    def test_indicator_green_when_active_and_red_after_turning_off(self):
        self.assertIn('🟢', self.description())
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertIn('🔴', self.description())
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertIn('🟢', self.description())

    def test_indicator_refreshed_at_boot_when_enabled(self):
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        (self.module / 'module.prop').write_text(
            (self.module / 'module.prop').read_text().replace('🔴', '🟢'))
        self.assertEqual(self.run_script('service.sh', ANIMATION_SCALE_BOOT_ATTEMPTS='2').returncode, 0)
        self.assertIn('🔴', self.description())

    # --- Action toggle -------------------------------------------------

    def test_action_off_sets_zero_and_remembers_previous_values(self):
        result = self.run_script('action.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '0.0'))
        self.assertEqual(self.state_files(), ['.baseline', '.enabled', '.toggle_state'])

    def test_action_on_restores_previous_values(self):
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertEqual(self.values(), {KEYS[0]: '1.0', KEYS[1]: '0.5'})
        self.assertEqual(self.state_files(), ['.baseline'])

    def test_action_on_without_saved_values_defaults_to_one(self):
        self.db.write_text(json.dumps(dict.fromkeys(KEYS, '0.0')))
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '1.0'))

    def test_action_off_twice_keeps_first_baseline(self):
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.db.write_text(json.dumps(dict.fromkeys(KEYS, '0.25')))
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertIn('window_animation_scale=1.0', (self.module / '.baseline').read_text())
        self.assertIn('window_animation_scale=0.25', (self.module / '.toggle_state').read_text())

    def test_action_failed_read_changes_nothing(self):
        result = self.run_script('action.sh', FAKE_READ_FAIL=KEYS[0])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.values(), ORIGINAL)
        self.assertFalse((self.module / '.enabled').exists())

    # --- Boot service --------------------------------------------------

    def test_service_does_nothing_when_not_enabled(self):
        result = self.run_script('service.sh', ANIMATION_SCALE_BOOT_ATTEMPTS='2')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.values(), ORIGINAL)
        self.assertFalse((self.root / 'calls').exists())

    def test_service_reapplies_after_reboot_when_enabled(self):
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.db.write_text(json.dumps(dict.fromkeys(KEYS, '1.0')))
        result = self.run_script('service.sh', ANIMATION_SCALE_BOOT_ATTEMPTS='2')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '0.0'))

    def test_service_boot_timeout_touches_nothing(self):
        (self.module / '.enabled').write_text('')
        result = self.run_script('service.sh', FAKE_BOOT='0', ANIMATION_SCALE_BOOT_ATTEMPTS='2')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.values(), ORIGINAL)

    # --- Uninstall -----------------------------------------------------

    def test_uninstall_restores_baseline_and_cleans_state(self):
        self.assertEqual(self.run_script('action.sh').returncode, 0)
        self.assertEqual(self.run_script('uninstall.sh').returncode, 0)
        self.assertEqual(self.values(), {KEYS[0]: '1.0', KEYS[1]: '0.5'})
        self.assertEqual(self.state_files(), [])

    def test_uninstall_without_state_changes_nothing(self):
        self.assertEqual(self.run_script('uninstall.sh').returncode, 0)
        self.assertEqual(self.values(), ORIGINAL)


if __name__ == '__main__':
    unittest.main(verbosity=2)
