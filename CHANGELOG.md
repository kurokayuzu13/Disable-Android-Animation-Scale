# Changelog

## v1.0.3 (versionCode 4)

- The manager description now shows the state: 🟢 while animation scales are active, 🔴 once they are disabled.
- The indicator is refreshed by the Action button, at boot while enabled, and on uninstall.

## v1.0.2 (versionCode 3)

- Action is a real toggle: first press turns the scales off (`0.0`, same as Developer Options), second press restores the previous values.
- The boot service only reapplies while the toggle is enabled.
- Uninstall restores the baseline captured the first time the toggle ran.
- `updateJson` added so the KernelSU/Magisk manager can check for updates from GitHub.

## v1.0.1 (versionCode 2)

- Write `0.0` instead of `0`, matching Developer Options.

## v1.0.0 (versionCode 1)

- Initial release.
