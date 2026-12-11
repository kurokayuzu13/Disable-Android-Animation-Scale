#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/lib.sh"

if find_settings && [ -f "$MODDIR/.baseline" ]; then
    restore "$MODDIR/.baseline" || exit 1
fi
rm -f "$MODDIR/.baseline" "$MODDIR/.toggle_state" "$MODDIR/.enabled"
update_description

