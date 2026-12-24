#!/bin/bash
# Runs INSIDE the installed Jorix OS virtual machine (injected by test-installed.yml).
# Boot 1: basic health, network, then a real update. Boot 2: confirm the update and test rollback.
# The serial port is reopened for every line: a login prompt started later on the same
# port hangs up anything that keeps it open, which silently swallowed the results before.
mkdir -p /var/lib/jorix-test
exec >>/var/lib/jorix-test/run.log 2>&1
set -u
p() { echo "JORIX-TEST: $*"; echo "JORIX-TEST: $*" >/dev/ttyS0 2>/dev/null || :; }
info() { while IFS= read -r line; do p "INFO $1 $line"; done; }
check() { local name=$1; shift; if "$@"; then p "PASS $name"; else p "FAIL $name"; fi; }

mkdir -p /var/lib/jorix-test
n=$(( $(cat /var/lib/jorix-test/boot 2>/dev/null || echo 0) + 1 ))
echo "$n" > /var/lib/jorix-test/boot
p "BOOT $n"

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
  if command -v "$c" >/dev/null; then p "PASS has-$c"; else p "FAIL has-$c"; fi
done

bootc status 2>&1 | info bootc

# First login: make a throwaway user, log in automatically, and ask the host for a screenshot.
if [ "$n" = 1 ]; then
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
  before=$(bootc status --format json | jq -r '.status.booted.image.imageDigest')
  p "INFO booted-digest $before"
  if timeout 1700 bootc upgrade > /var/lib/jorix-test/upgrade.log 2>&1; then
    tail -n 12 /var/lib/jorix-test/upgrade.log | info upgrade
    staged=$(bootc status --format json | jq -r '.status.staged.image.imageDigest // empty')
    if [ -n "$staged" ] && [ "$staged" != "$before" ]; then
      p "PASS update-downloaded-and-staged $staged"
      echo "$before" > /var/lib/jorix-test/before
      p "REBOOT"
      systemctl reboot
      exit 0
    fi
    p "SKIP update: already on the newest image, so update and rollback were not exercised"
  else
    tail -n 25 /var/lib/jorix-test/upgrade.log | info upgrade
    p "FAIL update"
  fi
else
  before=$(cat /var/lib/jorix-test/before)
  now=$(bootc status --format json | jq -r '.status.booted.image.imageDigest')
  check booted-into-update test "$now" != "$before"
  rb=$(bootc status --format json | jq -r '.status.rollback.image.imageDigest // empty')
  check rollback-copy-kept test "$rb" = "$before"
  if bootc rollback > /var/lib/jorix-test/rollback.log 2>&1; then p "PASS rollback-queued"; else p "FAIL rollback-queued"; fi
  info rollback < /var/lib/jorix-test/rollback.log
fi
p "DONE"
systemctl poweroff
