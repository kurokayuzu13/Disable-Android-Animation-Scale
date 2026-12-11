# Animation Scale Off

Small KernelSU/Magisk module for Android 12+ that disables the three standard system animation scales after boot, without enabling Developer Options.

## What it changes

At each boot, after `sys.boot_completed=1`, `service.sh` sets these global SettingsProvider values to `0`:

- `window_animation_scale`
- `transition_animation_scale`
- `animator_duration_scale`

It does not enable Developer Options, disable hardware overlays, change SurfaceFlinger, or modify the kernel.

## Install

1. Download `Animation-Scale-Off-v1.0.1.zip` from the GitHub Releases page.
2. Install it from the KernelSU or Magisk app's Modules screen.
3. Reboot.

The Action button reapplies the three values immediately after boot has completed.

## Uninstall and saved values

On the first successful service run, the module records the original values in its module directory. On uninstall, it restores them; a setting whose original value was unset (`null`) is deleted again. The backup is retained between boots, so an update does not replace the original values with zeroes.

## Build the install ZIP

From this directory, run:

```sh
python3 tools/build.py
```

The archive is written to `dist/Animation-Scale-Off-v1.0.1.zip` and contains the module files at ZIP root for KernelSU/Magisk installation.

## Tests

Run the host-side shell integration tests with WSL Ubuntu or another POSIX environment:

```sh
python3 -m unittest discover -s tests -v
```

Tests use fake Android `settings`, `getprop`, and `sleep` commands. They verify module logic, not operation on a physical phone.

## Compatibility

Designed for KernelSU and Magisk module managers on Android 12+. The scripts wait up to 60 seconds for Android's boot-completed property. The module must be installed as a root-manager module ZIP, not flashed from custom recovery.

## License

MIT. See [LICENSE](LICENSE).
