#!/system/bin/sh

MODDIR=${0%/*}
STATE="$MODDIR/.saved_state"
TAG="animation-scale-off"
SETTINGS=

log_msg() {
    if [ -x /system/bin/log ]; then
        /system/bin/log -t "$TAG" "$*" 2>/dev/null || true
    fi
}

if [ -x /system/bin/settings ]; then
    SETTINGS=/system/bin/settings
elif command -v settings >/dev/null 2>&1; then
    SETTINGS=$(command -v settings)
else
    log_msg "settings command not found"
    exit 1
fi

# Wait for Android to finish booting so SettingsProvider is available.
attempt=0
max_attempts=${ANIMATION_SCALE_BOOT_ATTEMPTS:-60}
while [ "$(getprop sys.boot_completed 2>/dev/null)" != "1" ] && [ "$attempt" -lt "$max_attempts" ]; do
    sleep 1
    attempt=$((attempt + 1))
done
if [ "$(getprop sys.boot_completed 2>/dev/null)" != "1" ]; then
    log_msg "boot did not complete before timeout"
    exit 1
fi

# Preserve the user's values once, so uninstall.sh can restore them.
if [ ! -f "$STATE" ]; then
    state_tmp="$STATE.tmp"
    : > "$state_tmp"
    for key in window_animation_scale transition_animation_scale animator_duration_scale; do
        value=$("$SETTINGS" get global "$key" 2>/dev/null) || {
            rm -f "$state_tmp"
            log_msg "could not read original $key"
            exit 1
        }
        case "$value" in
            "")
                rm -f "$state_tmp"
                log_msg "empty original $key"
                exit 1
                ;;
        esac
        if [ "$value" = "null" ]; then
            printf '%s=null\n' "$key" >> "$state_tmp"
        else
            printf '%s=%s\n' "$key" "$value" >> "$state_tmp"
        fi
    done
    mv "$state_tmp" "$STATE"
    chmod 600 "$STATE" 2>/dev/null || true
fi

set_zero() {
    key="$1"
    if ! "$SETTINGS" put global "$key" 0.0 >/dev/null 2>&1; then
        log_msg "failed to set $key"
        return 1
    fi
    value=$("$SETTINGS" get global "$key" 2>/dev/null) || {
        log_msg "could not verify $key"
        return 1
    }
    if [ "$value" != "0" ] && [ "$value" != "0.0" ]; then
        log_msg "verification failed for $key: $value"
        return 1
    fi
    log_msg "$key=$value"
    return 0
}

status=0
set_zero window_animation_scale || status=1
set_zero transition_animation_scale || status=1
set_zero animator_duration_scale || status=1
exit "$status"
