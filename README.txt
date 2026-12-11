Animation Scale Off

KernelSU/Magisk module for Android 12+.

At late boot it writes these global settings:
- window_animation_scale=0
- transition_animation_scale=0
- animator_duration_scale=0

The module does not modify system files, SurfaceFlinger, HW overlays, or the kernel.
It saves the original values on first boot and attempts to restore them when uninstalled.
