#!/system/bin/sh
# Shared helpers for Animation Scale Off. Sourced by the module scripts.

MODDIR=${MODDIR:-${0%/*}}
TAG=animation-scale-off
KEYS="window_animation_scale transition_animation_scale animator_duration_scale"

log_msg() {
    if [ -x /system/bin/log ]; then
        /system/bin/log -t "$TAG" "$*" 2>/dev/null || true
    fi
}

# The manager shows the module description, so a colored dot there is the
# on/off indicator: green while scales are active, red once disabled.
DESCRIPTION_BASE="Disables window, transition, and animator animations at boot without Developer Options."
update_description() {
    prop="$MODDIR/module.prop"
    [ -f "$prop" ] || return 0
    if [ -f "$MODDIR/.enabled" ]; then
        line="description=🔴 Animasi NONAKTIF (skala 0.0) - tekan Action untuk menyalakan. $DESCRIPTION_BASE"
    else
        line="description=🟢 Animasi AKTIF (menyala) - tekan Action untuk mematikan. $DESCRIPTION_BASE"
    fi
    tmp="$prop.tmp"
    if awk -v line="$line" '
        BEGIN { done = 0 }
        /^description=/ { if (!done) { print line; done = 1 }; next }
        { print }
        END { if (!done) print line }
    ' "$prop" > "$tmp"; then
        mv "$tmp" "$prop"
    else
        rm -f "$tmp"
        return 1
    fi
}

find_settings() {
    if [ -x /system/bin/settings ]; then
        SETTINGS=/system/bin/settings
    elif command -v settings >/dev/null 2>&1; then
        SETTINGS=$(command -v settings)
    else
        return 1
    fi
}

# SettingsProvider returns values as text; 0 and 0.0 mean the same thing.
normalize() {
    case "$1" in
        0|0.0|false) echo 0 ;;
        1|1.0|true) echo 1 ;;
        *) echo "$1" ;;
    esac
}

# Write one scale and verify the provider kept it.
put_scale() {
    key="$1"
    want="$2"
    "$SETTINGS" put global "$key" "$want" >/dev/null 2>&1 || return 1
    got=$("$SETTINGS" get global "$key" 2>/dev/null) || return 1
    if [ "$(normalize "$got")" = "$(normalize "$want")" ]; then
        return 0
    fi
    log_msg "verification failed for $key: wanted $want, got $got"
    return 1
}

# 0 when every scale is zero, 1 when any is not, 2 when a read failed.
all_zero() {
    for key in $KEYS; do
        value=$("$SETTINGS" get global "$key" 2>/dev/null) || return 2
        case "$(normalize "$value")" in
            0) ;;
            *) return 1 ;;
        esac
    done
    return 0
}

# Save the current values atomically; never store a partial snapshot.
capture() {
    target="$1"
    tmp="$target.tmp"
    : > "$tmp"
    for key in $KEYS; do
        value=$("$SETTINGS" get global "$key" 2>/dev/null) || {
            rm -f "$tmp"
            return 1
        }
        if [ -z "$value" ]; then
            rm -f "$tmp"
            return 1
        fi
        printf '%s=%s\n' "$key" "$value" >> "$tmp"
    done
    mv "$tmp" "$target"
}

# Apply a snapshot; a saved "null" means the key was unset and is deleted again.
restore() {
    snapshot="$1"
    status=0
    for key in $KEYS; do
        value=$(grep "^${key}=" "$snapshot" 2>/dev/null | head -n 1 | cut -d= -f2-)
        if [ -z "$value" ]; then
            continue
        fi
        case "$value" in
            null)
                "$SETTINGS" delete global "$key" >/dev/null 2>&1 || status=1
                ;;
            *)
                "$SETTINGS" put global "$key" "$value" >/dev/null 2>&1 || status=1
                ;;
        esac
    done
    return "$status"
}
