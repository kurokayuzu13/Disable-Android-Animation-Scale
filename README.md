# Animation Scale Off

KernelSU/Magisk module for Android 12+ that turns the three standard system animation scales off and on from the module manager's Action button, exactly like the Developer Options toggles, without enabling Developer Options cuz some app still detect developer option even though it is hidden.

## What it changes

The module writes these global SettingsProvider values, the same keys Developer Options uses:

- `window_animation_scale`
- `transition_animation_scale`
- `animator_duration_scale`

It does not enable Developer Options, disable hardware overlays, change SurfaceFlinger, or modify the kernel.

## Use

1. Install the ZIP from the KernelSU or Magisk app's Modules screen.
2. Press **Action** once to turn animations off (`0.0`).
3. Press **Action** again to turn them back on, restoring the values that were active before.

The choice is remembered: after a reboot, `service.sh` reapplies `0.0` while the module is enabled. The action output reports the new state.

## Uninstall and saved values

The first time animations are turned off, the module stores the then-current values as a baseline. Uninstalling restores that baseline; a key whose original value was unset (`null`) is deleted again.

## Build the install ZIP

From this directory, run:

```sh
python3 tools/build.py
```

The archive is written to `dist/Animation-Scale-Off-v1.0.3.zip` and contains the module files at ZIP root for KernelSU/Magisk installation.

## Tests

Run the host-side shell integration tests with WSL Ubuntu or another POSIX environment:

```sh
python3 -m unittest discover -s tests -v
```

Tests use fake Android `settings`, `getprop`, and `sleep` commands. They verify module logic, not operation on a physical phone.

## Updates

`module.prop` points `updateJson` at `update.json` on the `main` branch, so the KernelSU/Magisk manager can offer new releases directly from GitHub. While the module is in testing, releases are marked as prerelease; the manager only offers a release once `update.json` points at it.

## Compatibility

Designed for KernelSU and Magisk module managers on Android 12+. The boot service waits up to 60 seconds for Android's boot-completed property. The module must be installed as a root-manager module ZIP, not flashed from custom recovery.

Fixed-duration animations such as the Android 12 splash screen and launcher transitions are not controlled by these scales and can still be visible at `0.0`.

## License

MIT. See [LICENSE](LICENSE).
