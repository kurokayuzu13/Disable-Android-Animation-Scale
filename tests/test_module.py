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
with (base / 'calls').open('a') as f: f.write(' '.join(args) + '\\\\n')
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
        for name in ('service.sh', 'action.sh', 'uninstall.sh'):
            shutil.copy2(SOURCE / name, self.module / name)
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

    def test_sets_only_three_scales_and_keeps_original_backup(self):
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '0.0'))
        saved = (self.module / '.saved_state').read_text()
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        self.assertEqual((self.module / '.saved_state').read_text(), saved)
        self.assertNotIn('development_settings_enabled', (self.root / 'calls').read_text())

    def test_provider_failure_does_not_save_empty_backup_or_write(self):
        result = self.run_script('service.sh', FAKE_READ_FAIL='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.module / '.saved_state').exists())
        self.assertEqual(self.values(), ORIGINAL)

    def test_failure_reading_first_key_aborts_backup(self):
        result = self.run_script('service.sh', FAKE_READ_FAIL=KEYS[0])
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.module / '.saved_state').exists())
        self.assertEqual(self.values(), ORIGINAL)

    def test_failed_write_is_reported(self):
        result = self.run_script('service.sh', FAKE_WRITE_FAIL=KEYS[0])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.values()[KEYS[0]], ORIGINAL[KEYS[0]])

    def test_writes_float_zero_like_developer_options(self):
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '0.0'))

    def test_boot_timeout_does_not_touch_settings(self):
        result = self.run_script('service.sh', FAKE_BOOT='0', ANIMATION_SCALE_BOOT_ATTEMPTS='2')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.module / '.saved_state').exists())
        self.assertFalse((self.root / 'calls').exists())

    def test_uninstall_restores_original_including_absent_setting(self):
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        self.assertEqual(self.run_script('uninstall.sh').returncode, 0)
        self.assertEqual(self.values(), {KEYS[0]: '1.0', KEYS[1]: '0.5'})

    def test_action_reapplies_without_overwriting_backup(self):
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        saved = (self.module / '.saved_state').read_text()
        self.db.write_text(json.dumps(dict.fromkeys(KEYS, '0.5')))
        result = subprocess.run(['/bin/sh', str(self.module / 'action.sh')],
                               env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.values(), dict.fromkeys(KEYS, '0.0'))
        self.assertEqual((self.module / '.saved_state').read_text(), saved)

    def test_uninstall_restores_original_after_runtime_change(self):
        self.assertEqual(self.run_script('service.sh').returncode, 0)
        values = self.values()
        values[KEYS[0]] = '0.5'
        self.db.write_text(json.dumps(values))
        self.assertEqual(self.run_script('uninstall.sh').returncode, 0)
        self.assertEqual(self.values()[KEYS[0]], ORIGINAL[KEYS[0]])


if __name__ == '__main__':
    unittest.main(verbosity=2)
