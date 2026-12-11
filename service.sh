#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/lib.sh"

# Do nothing unless the Action button left the module enabled.
[ -f "$MODDIR/.enabled" ] || exit 0

if ! find_settings; then
    log_msg "settings command not found"
    exit 1
fi

# Keep the manager's indicator in sync even if a boot script never ran.
update_description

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

status=0
for key in $KEYS; do
    put_scale "$key" 0.0 || status=1
done
exit "$status"
