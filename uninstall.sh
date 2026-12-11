#!/system/bin/sh

MODDIR=${0%/*}
STATE="$MODDIR/.saved_state"

if [ -x /system/bin/settings ]; then
    SETTINGS=/system/bin/settings
elif command -v settings >/dev/null 2>&1; then
    SETTINGS=$(command -v settings)
else
    exit 0
fi
[ -f "$STATE" ] || exit 0

restore_value() {
    key="$1"
    value=$(grep "^${key}=" "$STATE" 2>/dev/null | cut -d= -f2-)

    case "$value" in
        ""|null)
            "$SETTINGS" delete global "$key" >/dev/null 2>&1 || true
            ;;
        *)
            "$SETTINGS" put global "$key" "$value" >/dev/null 2>&1 || true
            ;;
    esac
}

restore_value window_animation_scale
restore_value transition_animation_scale
restore_value animator_duration_scale
rm -f "$STATE"
