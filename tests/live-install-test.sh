#!/bin/bash
# Runs INSIDE the live ISO: installs Jorix OS to the blank test disk without anyone clicking,
# using the installer's own settings file plus answers for the questions a person would get.
p() { echo "JORIX-TEST: $*" >/dev/ttyS0; }
info() { while IFS= read -r line; do p "INFO $1 $(cut -c1-220 <<<"$line")"; done; }
exec >/tmp/jorix-live.log 2>&1
p "LIVE $(. /usr/lib/os-release; echo "$PRETTY_NAME")"
sleep 60
p "SCREENSHOT live-desktop"
sleep 8
systemd-run --user -M liveuser@ --collect --quiet -p KillMode=process liveinst 2>&1 | info open-installer
sleep 90
p "SCREENSHOT installer"
sleep 8
pkill -f liveinst; pkill -f anaconda; pkill -f firefox; sleep 15
rm -f /run/anaconda.pid /var/run/anaconda.pid
{
  # without the error pop-up, which would wait for a click for ever
  sed '/^%onerror/,/^%end/d' /usr/share/anaconda/interactive-defaults.ks
  cat <<'KS'
lang en_AU.UTF-8
keyboard us
timezone Australia/Melbourne --utc
zerombr
clearpart --all --initlabel --drives=vda
autopart --type=btrfs
rootpw --lock
user --name=owner --groups=wheel --password=test --plaintext
KS
} > /tmp/test.ks
# In live mode the installer reads only its own settings file, so the answers go there.
cp /tmp/test.ks /usr/share/anaconda/interactive-defaults.ks
# Go through the installer's own launcher, which joins the live user's session. LIVECMD is its
# setting for which command to start; PKEXEC_UID is what the desktop icon passes it.
# In live mode it always waits at its summary for a person to confirm with "b" (begin).
export PKEXEC_UID=$(id -u liveuser) LIVECMD="anaconda --liveinst --text"
while sleep 60; do echo b; done | timeout 2700 liveinst > /tmp/anaconda-out.log 2>&1
rc=${PIPESTATUS[1]}
tail -n 25 /tmp/anaconda-out.log | tr -d '\r' | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' | info installer
udevadm settle; partprobe /dev/vda 2>/dev/null; sleep 3
# The exit code is not enough: it is also 0 when the installer quits without installing.
if [ "$rc" = 0 ] && [ "$(lsblk -rno FSTYPE /dev/vda | grep -c -E 'vfat|ext4|btrfs')" -ge 3 ]; then p "PASS install-to-disk"; else p "FAIL install-to-disk (exit $rc)"; grep -a -i "error\|traceback" /tmp/anaconda.log | tail -n 12 | info anaconda; fi
lsblk -o NAME,SIZE,FSTYPE,LABEL /dev/vda | info disk
efibootmgr 2>/dev/null | info boot-entry
p "DONE"
systemctl poweroff
