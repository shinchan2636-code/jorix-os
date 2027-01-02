#!/bin/bash
# Runs INSIDE the live ISO: goes through the graphical installer with the mouse and keyboard,
# as a person would, and installs to the blank test disk. The host does the clicking.
p() { echo "JORIX-TEST: $*" >/dev/ttyS0; }
info() { while IFS= read -r line; do p "INFO $1 $(cut -c1-220 <<<"$line")"; done; }
exec >/tmp/jorix-live.log 2>&1
n=0; c=0
shot() { sleep 6; p "SCREENSHOT $1"; sleep 6; }
click() { c=$((c + 1)); p "CLICK $c $1 $2"; sleep 5; }
key() { for k in "$@"; do n=$((n + 1)); p "KEY $n $k"; done; sleep $((${#} * 3 + 4)); }
next() { click 406 711; sleep 8; }
p "LIVE $(. /usr/lib/os-release; echo "$PRETTY_NAME")"
p "INFO secure-boot $(mokutil --sb-state 2>&1 | head -1)"
sleep 60
# Jorix Home on the USB stick: is this PC ready? It must open by itself and name the parts of this PC.
if pgrep -u liveuser -f jorix-welcome.py >/dev/null; then p "PASS live-home-opened"; else p "FAIL live-home-opened"; fi
shot live-home
timeout 90 runuser -u liveuser -- env XDG_RUNTIME_DIR="/run/user/$(id -u liveuser)" jorix-welcome --check >/tmp/ready.txt 2>&1
info ready </tmp/ready.txt
for part in disk network-port memory secure-boot; do
  if grep -qE "^ok +$part " /tmp/ready.txt; then p "PASS live-ready-$part"; else p "FAIL live-ready-$part"; fi
done
if grep -qE " (backup|update|firewall) " /tmp/ready.txt; then p "FAIL live-ready-only-hardware"; else p "PASS live-ready-only-hardware"; fi
if command -v liveinst >/dev/null; then p "PASS live-install-button"; else p "FAIL live-install-button"; fi
pkill -u liveuser -f jorix-welcome.py; sleep 3   # a person would press Install in it
systemd-run --user -M liveuser@ --collect --quiet -p KillMode=process liveinst 2>&1 | info open-installer
sleep 90
shot gui-1-welcome;  next
shot gui-2-date;     next
shot gui-3-method;   next
shot gui-4-storage
if [ -n "${ENCRYPT:-}" ]; then   # tick "Encrypt my data" and give the passphrase twice
  click 280 232; sleep 4
  click 548 417; key j o r i x t e s t
  click 548 529; key j o r i x t e s t
  shot gui-4a-encrypt
fi
next
click 640 226; key o w n e r
click 640 288; key ctrl-a o w n e r
click 620 356; key j o r i x t e s t
click 620 462; key j o r i x t e s t
shot gui-5-account;  next
shot gui-6-review;   next
shot gui-7-installing
# Installing. It is over when the disk is prepared and nothing has worked on it for 3 minutes.
quiet=0
for i in $(seq 1 210); do
  sleep 20
  if pgrep -f 'yad.*Before you restart' >/dev/null; then   # a person clicks OK here
    p "SCREENSHOT gui-7b-secure-boot-note"; sleep 8; note=1; pkill -f 'yad.*Before you restart'
  fi
  if [ "$(lsblk -rno FSTYPE /dev/vda | grep -cE 'vfat|ext4|btrfs')" -lt 3 ] ||
     pgrep -x 'bootc|rsync|dracut|skopeo|bootupctl|mokutil|yad' -a | grep -v 'Live ISO' >/dev/null; then quiet=0; else quiet=$((quiet + 1)); fi
  [ $((i % 9)) != 0 ] || p "INFO minute $((i / 3)) quiet=$quiet $(df -h --output=used /mnt/sysimage 2>/dev/null | tail -1)"
  [ $quiet -lt 9 ] || break
done
shot gui-8-done
for f in /tmp/anacoda_custom_logs/secureboot*; do info "$(basename "$f" .log)" < "$f"; done
ls /tmp/anacoda_custom_logs | tr '\n' ' ' | info custom-logs
grep -ahiE 'mokutil|secureboot|kickstart script|scriptlet' /tmp/program.log /tmp/anaconda.log | tail -n 20 | info scripts
mokutil --list-new --short 2>&1 | head -3 | info key-request
tail -n 8 /tmp/anaconda.log | info anaconda-log
if mokutil --sb-state | grep -q enabled; then   # without the note people pick the wrong option
  if [ -n "${note:-}" ]; then p "PASS secure-boot-note"; else p "FAIL secure-boot-note"; fi
fi
if [ $quiet -ge 9 ]; then p "PASS install-to-disk"; else p "FAIL install-to-disk (still busy after 70 minutes)"; fi
lsblk -o NAME,SIZE,FSTYPE,LABEL /dev/vda | info disk
efibootmgr 2>/dev/null | grep -i jorix | info boot-entry
p "DONE"
systemctl poweroff
