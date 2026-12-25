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
systemd-run --user -M liveuser@ --collect --quiet -p KillMode=process liveinst 2>&1 | info open-installer
sleep 90
shot gui-1-welcome;  next
shot gui-2-date;     next
shot gui-3-method;   next
shot gui-4-storage;  next
click 640 226; key o w n e r
click 640 288; key ctrl-a o w n e r
click 620 356; key j o r i x t e s t
click 620 462; key j o r i x t e s t
shot gui-5-account;  next
shot gui-6-review;   next
shot gui-7-confirm
p "DONE"
systemctl poweroff
