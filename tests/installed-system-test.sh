#!/bin/bash
# Runs INSIDE the installed Jorix OS virtual machine (injected by test-installed.yml).
# Boot 1: health, then update to the candidate image. Boot 2: health and first login on the
# candidate, then roll back. Boot 3: confirm the old version really came back.
# The serial port is reopened for every line: a login prompt started later on the same
# port hangs up anything that keeps it open, which silently swallowed the results before.
mkdir -p /var/lib/jorix-test
exec >>/var/lib/jorix-test/run.log 2>&1
set -u
p() { echo "JORIX-TEST: $*"; echo "JORIX-TEST: $*" >/dev/ttyS0 2>/dev/null || :; }
info() { while IFS= read -r line; do p "INFO $1 $line"; done; }
bad=FAIL
check() { local name=$1; shift; if "$@"; then p "PASS $name"; else p "$bad $name"; fi; }
digest() { bootc status --format json | jq -r ".status.$1.image.imageDigest // empty"; }
candidate=$(cat /run/credentials/@system/jorix.test-candidate 2>/dev/null || true)

n=$(( $(cat /var/lib/jorix-test/boot 2>/dev/null || echo 0) + 1 ))
echo "$n" > /var/lib/jorix-test/boot
p "BOOT $n"
# With a candidate, boot 1 is still the OLD version: it may lack features the new one adds,
# so its feature checks are only informational.
if [ "$n" = 1 ] && [ -n "$candidate" ]; then bad="INFO old-version-lacks"; fi

. /usr/lib/os-release
p "INFO os-release NAME=$NAME PRETTY_NAME=$PRETTY_NAME VERSION=$VERSION"
check os-name test "$NAME" = "Jorix OS"

sleep 30   # let the desktop and late services settle
p "INFO system-state $(systemctl is-system-running)"
systemctl --failed --no-legend --plain | info failed-unit
check graphical-target systemctl is-active --quiet graphical.target
check display-manager systemctl is-active --quiet display-manager.service

check welcome-installed test -x /usr/bin/jorix-welcome -a -s /usr/share/jorix/welcome.yml -a -x /usr/libexec/jorix-welcome.py
check welcome-autostart test -s /etc/skel/.config/autostart/jorix-welcome.desktop

ip -br addr | info net
code=$(curl -s -o /dev/null -m 30 -w '%{http_code}' https://ghcr.io/v2/ || true)
p "INFO registry http $code"
check network test "$code" = 401 -o "$code" = 200

for c in podman flatpak distrobox steam waydroid lutris; do
  check "has-$c" command -v "$c"
done

bootc status 2>&1 | info bootc

if [ "$n" = 3 ]; then
  check rolled-back test "$(digest booted)" = "$(cat /var/lib/jorix-test/before)"
  p "DONE"
  systemctl poweroff
  exit 0
fi

# First login: make a throwaway user, log in automatically, and ask the host for a screenshot.
# With a candidate image this waits for boot 2, so it is the candidate that gets checked.
if [ "$n" = 2 ] || [ -z "$candidate" ]; then
  p "INFO login-manager $(basename "$(readlink -f /etc/systemd/system/display-manager.service)")"
  useradd -m -G wheel jorixtest
  mkdir -p /etc/sddm.conf.d /etc/plasmalogin.conf.d
  printf '[Autologin]\nUser=jorixtest\nSession=plasma\n' | tee /etc/sddm.conf.d/zz-test.conf /etc/plasmalogin.conf.d/zz-test.conf >/dev/null
  systemctl restart display-manager.service
  sleep 100
  loginctl list-sessions --no-legend | info login-session
  check first-login pgrep -u jorixtest plasmashell
  check welcome-opened pgrep -u jorixtest -f jorix-welcome.py
  p "SCREENSHOT"
  sleep 25
  rm -f /etc/sddm.conf.d/zz-test.conf /etc/plasmalogin.conf.d/zz-test.conf
fi

# Optional Android (Waydroid) probe, switched on by the workflow's "android" input.
if [ -e /run/credentials/@system/jorix.test-android ]; then
  p "INFO android binder $(grep -c binder /proc/filesystems) filesystems, modules: $(lsmod | grep -c -i binder)"
  for u in https://ota.waydro.id/system/lineage/waydroid_x86_64/VANILLA.json https://sourceforge.net/projects/waydroid/; do
    p "INFO android-net $u http $(curl -s -o /dev/null -m 30 -w '%{http_code}' -L "$u" || true)"
  done
  # Same steps as Bazzite's own `ujust configure-waydroid init`: explicit image sources, then relabel.
  systemctl enable waydroid-container.service 2>&1 | info android-enable
  p "INFO android-env selinux=$(getenforce 2>&1) context=$(id -Z 2>&1) version=$(waydroid --version 2>&1 | tail -n 1)"
  PYTHONUNBUFFERED=1 timeout 1500 waydroid --details-to-stdout init -c 'https://ota.waydro.id/system' -v 'https://ota.waydro.id/vendor' > /var/lib/jorix-test/waydroid-init.log 2>&1
  rc=$?
  restorecon -R /var/lib/waydroid 2>&1 | tail -n 2 | info android-restorecon
  ausearch -m avc -ts recent 2>/dev/null | grep -a denied | tail -n 6 | cut -c1-260 | info android-selinux-denial
  ls -laZ /var/lib/waydroid 2>&1 | head -n 6 | info android-dir
  if [ "$rc" = 0 ]; then p "PASS android-init"; else p "FAIL android-init (exit $rc; 124 means it ran out of time)"; fi
  tail -n 15 /var/lib/jorix-test/waydroid-init.log | cut -c1-220 | info android-init
  tail -n 15 /var/lib/waydroid/waydroid.log 2>/dev/null | cut -c1-220 | info android-log
  du -sh /var/lib/waydroid 2>/dev/null | info android-size
  systemctl start waydroid-container.service 2>&1 | info android-start
  sleep 15
  check android-container-service systemctl is-active --quiet waydroid-container.service
  waydroid status 2>&1 | info android-status
  journalctl -u waydroid-container.service --no-pager -n 8 2>&1 | info android-journal
  p "DONE"
  systemctl poweroff
  exit 0
fi

if [ "$n" = 1 ]; then
  before=$(digest booted)
  echo "$before" > /var/lib/jorix-test/before
  p "INFO booted-digest $before"
  if [ -n "$candidate" ]; then update=(bootc switch "$candidate"); else update=(bootc upgrade); fi
  p "INFO update-command ${update[*]}"
  timeout 1700 "${update[@]}" > /var/lib/jorix-test/upgrade.log 2>&1
  rc=$?
  tail -n 12 /var/lib/jorix-test/upgrade.log | info upgrade
  staged=$(digest staged)
  if [ "$rc" != 0 ]; then
    p "FAIL update (exit $rc)"
  elif [ -n "$staged" ] && [ "$staged" != "$before" ]; then
    p "PASS update-downloaded-and-staged $staged"
    p "REBOOT"
    systemctl reboot
    exit 0
  else
    p "SKIP update: already on that image, so update and rollback were not exercised"
  fi
else
  before=$(cat /var/lib/jorix-test/before)
  check booted-into-update test "$(digest booted)" != "$before"
  check rollback-copy-kept test "$(digest rollback)" = "$before"
  if bootc rollback > /var/lib/jorix-test/rollback.log 2>&1; then
    p "PASS rollback-queued"
    p "REBOOT"
    systemctl reboot
    exit 0
  fi
  info rollback < /var/lib/jorix-test/rollback.log
  p "FAIL rollback-queued"
fi
p "DONE"
systemctl poweroff
