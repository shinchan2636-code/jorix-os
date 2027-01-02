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
# With a candidate, boot 1 and boot 3 (after the rollback) run the OLD version. It may lack
# features the new one adds, so its feature checks are only informational.
if [ "$n" != 2 ] && [ -n "$candidate" ]; then bad="INFO old-version-lacks"; fi

. /usr/lib/os-release
p "INFO os-release NAME=$NAME PRETTY_NAME=$PRETTY_NAME VERSION=$VERSION"
check os-name test "$NAME" = "Jorix OS"

# The disk image ships with a small root partition; use the whole test disk.
if [ "$n" = 1 ]; then
  part=$(findmnt -no SOURCE /sysroot | sed 's/\[.*//')
  [[ $part == /dev/vda* ]] && echo ', +' | sfdisk --force --no-reread -N "$(grep -o '[0-9]*$' <<<"$part")" /dev/vda; partx -u /dev/vda
  mount -o remount,rw /sysroot
  case $(findmnt -no FSTYPE /sysroot) in btrfs) btrfs filesystem resize max /sysroot;; xfs) xfs_growfs /sysroot;; ext4) resize2fs "$part";; esac
fi
p "INFO disk-free $(df -h --output=avail /var | tail -1)"

sleep 30   # let the desktop and late services settle
p "INFO system-state $(systemctl is-system-running)"
systemctl --failed --no-legend --plain | info failed-unit
check graphical-target systemctl is-active --quiet graphical.target
check display-manager systemctl is-active --quiet display-manager.service

check welcome-installed test -x /usr/bin/jorix-welcome -a -s /usr/share/jorix/welcome.yml -a -x /usr/libexec/jorix-welcome.py
check windows-helper test -x /usr/bin/jorix-open-windows -a -x /usr/lib/winboat/winboat
check windows-helper-default grep -q "x-msi=au.com.jrcomtech.JorixWindows" /etc/xdg/mimeapps.list
check welcome-autostart test -s /etc/skel/.config/autostart/jorix-welcome.desktop

ip -br addr | info net
code=$(curl -s -o /dev/null -m 30 -w '%{http_code}' https://ghcr.io/v2/ || true)
p "INFO registry http $code"
check network test "$code" = 401 -o "$code" = 200

for c in podman flatpak distrobox steam waydroid lutris; do
  check "has-$c" command -v "$c"
done

modinfo -n ntfs3 exfat 2>&1 | info windows-drives
if bootc status --booted --format json | grep -q 'jorix-os-nvidia'; then
  # No Nvidia card in the test machine: check the driver is there for this kernel, not that it draws.
  check nvidia-driver modinfo nvidia nvidia-drm
  check nvidia-tools command -v nvidia-smi
  p "INFO nvidia-version $(modinfo -F version nvidia) signer=$(modinfo -F signer nvidia)"
fi

bootc status 2>&1 | info bootc

if [ "$n" = 3 ]; then
  bad=FAIL
  check rolled-back test "$(digest booted)" = "$(cat /var/lib/jorix-test/before)"
  p "DONE"
  systemctl poweroff
  exit 0
fi

# First login: make a throwaway user, log in automatically, and ask the host for a screenshot.
# With a candidate image this waits for boot 2, so it is the candidate that gets checked.
if [ "$n" = 2 ] || [ -z "$candidate" ]; then
  p "INFO login-manager $(basename "$(readlink -f /etc/systemd/system/display-manager.service)")"
  p "SCREENSHOT login-screen"
  sleep 8
  useradd -m -G wheel jorixtest
  # keep the screen on and unlocked, so screenshots show the apps
  systemctl --global mask plasma-powerdevil.service
  runuser -u jorixtest -- bash -c 'mkdir -p ~/.config; printf "[Daemon]\nAutolock=false\nLockOnResume=false\n" > ~/.config/kscreenlockerrc'
  mkdir -p /etc/sddm.conf.d /etc/plasmalogin.conf.d
  printf '[Autologin]\nUser=jorixtest\nSession=plasma\n' | tee /etc/sddm.conf.d/zz-test.conf /etc/plasmalogin.conf.d/zz-test.conf >/dev/null
  systemctl restart display-manager.service
  sleep 100
  loginctl list-sessions --no-legend | info login-session
  check first-login pgrep -u jorixtest plasmashell
  check steam-waits bash -c '! pgrep -u jorixtest -x steam'
  check welcome-opened pgrep -u jorixtest -f jorix-welcome.py
  p "SCREENSHOT first-login"
  sleep 12
  # Jorix Home: the check-up on this machine, a search, and staying quiet at the next login
  home() { timeout 60 runuser -u jorixtest -- env XDG_RUNTIME_DIR="/run/user/$(id -u jorixtest)" "$@"; }
  home jorix-welcome --check >/tmp/home.txt 2>&1; info home </tmp/home.txt
  check home-check-up bash -c '[ "$(grep -cE "^(urgent|do|note|ok) " /tmp/home.txt)" -ge 7 ]'
  check home-sees-no-backup grep -q '^do *backup' /tmp/home.txt
  home locale 2>&1 | grep -E '^(LANG|LC_TIME|LC_PAPER)=' | tr '\n' ' ' | info language
  cat /etc/locale.conf | info locale-conf
  check australian-english-available bash -c 'grep -qx LANG=en_AU.UTF-8 /usr/etc/locale.conf && locale -a | grep -qi "^en_AU\.utf-\?8$"'
  check home-remembers-opened grep -q opened /home/jorixtest/.local/state/jorix-home.json
  i=0; for k in v l c; do i=$((i + 1)); p "KEY 9$i $k"; sleep 2; done; sleep 25
  p "SCREENSHOT home-search"; sleep 10
  check home-store-search bash -c 'runuser -u jorixtest -- flatpak search --columns=application vlc | grep -q org.videolan.VLC'
  rm -f /etc/sddm.conf.d/zz-test.conf /etc/plasmalogin.conf.d/zz-test.conf
fi

# Buttons, Android and Windows programs, switched on by the workflow's "apps" input.
if [ -e /run/credentials/@system/jorix.test-apps ] && { [ "$n" = 2 ] || [ -z "$candidate" ]; }; then
  . /run/credentials/@system/jorix.test-apps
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
