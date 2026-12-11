#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/lib.sh"

if ! find_settings; then
    echo "settings command not found"
    exit 1
fi

all_zero
zero_status=$?

if [ "$zero_status" -eq 2 ]; then
    echo "failed to read animation scales"
    exit 1
fi

if [ "$zero_status" -eq 0 ]; then
    # Scales are off: switch them back on.
    if [ -f "$MODDIR/.toggle_state" ]; then
        if ! restore "$MODDIR/.toggle_state"; then
            echo "failed to restore saved animation scales"
            exit 1
        fi
        echo "Animation scales ON (restored saved values)"
    else
        for key in $KEYS; do
            if ! put_scale "$key" 1.0; then
                echo "failed to set $key"
                exit 1
            fi
        done
        echo "Animation scales ON (1.0)"
    fi
    rm -f "$MODDIR/.enabled" "$MODDIR/.toggle_state"
else
    # Scales are on: remember them, then switch them off.
    if ! capture "$MODDIR/.toggle_state"; then
        echo "failed to read current animation scales"
        exit 1
    fi
    [ -f "$MODDIR/.baseline" ] || cp "$MODDIR/.toggle_state" "$MODDIR/.baseline"
    for key in $KEYS; do
        if ! put_scale "$key" 0.0; then
            echo "failed to set $key"
            exit 1
        fi
    done
    : > "$MODDIR/.enabled"
    echo "Animation scales OFF"
fi

# Refresh the 🟢/🔴 indicator shown in the manager.
update_description

