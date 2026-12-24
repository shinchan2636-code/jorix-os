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
  # A text-mode install turns the desktop off unless told otherwise (xconfig, below).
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
xconfig --startxonboot
user --name=owner --groups=wheel --password=test --plaintext
KS
} > /tmp/test.ks
# In live mode the installer reads only its own settings file, so the answers go there.
cp /tmp/test.ks /usr/share/anaconda/interactive-defaults.ks
# Go through the installer's own launcher, which joins the live user's session. LIVECMD is its
# setting for which command to start; PKEXEC_UID is what the desktop icon passes it.
# In live mode it always waits at its summary for a person to confirm with "b" (begin).
export PKEXEC_UID=$(id -u liveuser) LIVECMD="anaconda --liveinst --text"
# Every 2 minutes report where it is, so a hang can be understood from the log.
( while sleep 120; do
    tail -n 6 /tmp/anaconda-out.log | tr -d '\r' | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' | grep -v '^ *$' | info progress
    tail -n 2 /tmp/anaconda.log | info anaconda-log
    p "INFO disk-used $(lsblk -rno NAME,FSTYPE /dev/vda | tr '\n' ';') $(df -h --output=used /mnt/sysimage 2>/dev/null | tail -1)"
    ps -eo etimes,args --sort=-etimes | grep -E 'yad|bootc|rsync|skopeo|mokutil|grub|efibootmgr' | grep -v grep | tail -n 3 | info running
    if [ "$(grep -c 'complete all spokes' /tmp/anaconda-out.log)" -ge 3 ]; then
      # A section of the summary is unfinished, so it will never begin. Say which, and stop.
      tr -d '\r' < /tmp/anaconda-out.log | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' | grep -v '^ *$' | grep -v glean | sed -n '18,110p' | info summary
      grep -hiE 'error|warn|not enough|fail|invalid' /tmp/anaconda.log /tmp/storage.log | grep -v glean | tail -n 25 | info why
      lsblk -o NAME,SIZE,TYPE,FSTYPE | info disks
      pkill -x timeout; break
    fi
    if pgrep -x yad >/dev/null; then   # information window: a person would click OK
      p "INFO window $(pgrep -ax yad | tail -n 1)"; pkill -x yad
    fi
  done ) & reporter=$!
# The disk is only accepted once a person opens section 3 and continues through its questions
# (which disk, how to use it, which layout). Then "b" begins. Later lines are ignored.
{ sleep 75; for a in 3 c c c; do echo $a; sleep 15; done; while sleep 60; do echo b; done; } |
  timeout -k 20 1800 liveinst > /tmp/anaconda-out.log 2>&1 &
# The launcher does not exit by itself in text mode, so go by what the installer says.
for i in $(seq 1 180); do
  grep -q 'Installation complete' /tmp/anaconda-out.log && break
  pgrep -x timeout >/dev/null || [ "$i" -lt 6 ] || break
  sleep 10
done
sleep 75   # the next "b" closes the installer, which releases the disk
grep -q 'Installation complete' /tmp/anaconda-out.log; rc=$?
umount -R /mnt/sysimage 2>/dev/null; umount -R /mnt/sysroot 2>/dev/null; sync
pkill -x timeout
kill $reporter
tail -n 25 /tmp/anaconda-out.log | tr -d '\r' | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' | info installer
udevadm settle; partprobe /dev/vda 2>/dev/null; sleep 3
# Its word is not enough: the disk must really hold a system.
if [ "$rc" = 0 ] && [ "$(lsblk -rno FSTYPE /dev/vda | grep -c -E 'vfat|ext4|btrfs')" -ge 3 ]; then p "PASS install-to-disk"; else p "FAIL install-to-disk (installer did not report success, or the disk is empty)"; grep -a -i "error\|traceback" /tmp/anaconda.log | tail -n 12 | info anaconda; fi
lsblk -o NAME,SIZE,FSTYPE,LABEL /dev/vda | info disk
efibootmgr 2>/dev/null | info boot-entry
p "DONE"
systemctl poweroff
