#!/bin/bash
# Boots disk.qcow2 (and $ISO, if set) in QEMU/KVM with UEFI, runs $GUEST_SCRIPT inside it, and
# waits until the VM powers itself off. The guest prints "JORIX-TEST: SCREENSHOT <name>" to ask
# for a screenshot. Scripts go in through systemd credentials, so the image is not modified.
# SECUREBOOT=1 turns Secure Boot on with Microsoft's keys, like a normal PC.
# DISK_PASSPHRASE=... types it at the unlock screen of an encrypted disk, at every start.
# Usage: ISO=... GUEST_SCRIPT=... SERIAL=... MINUTES=... tests/run-vm.sh [extra qemu args]
set -euo pipefail
: "${GUEST_SCRIPT:?}" "${SERIAL:=serial.log}" "${MINUTES:=75}"
mkdir -p shots
CODE=/usr/share/OVMF/OVMF_CODE_4M.fd VARS=/usr/share/OVMF/OVMF_VARS_4M.fd
if [ "${SECUREBOOT:-}" = 1 ]; then CODE=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd VARS=/usr/share/OVMF/OVMF_VARS_4M.ms.fd; fi
[ -f vars.fd ] || cp "$VARS" vars.fd
rm -f mon.sock qmp.sock qemu.pid
# The test runs in the same SELinux context as an administrator's shell. As a plain
# service (initrc_t), confined tools such as Waydroid were blocked in ways a user never sees.
UNIT=$(printf '%s\n' '[Unit]' 'Description=Jorix OS test' \
  'After=network-online.target graphical.target' 'Wants=network-online.target' \
  '[Service]' 'Type=oneshot' 'TimeoutStartSec=infinity' \
  'SELinuxContext=unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023' \
  'ExecStart=/bin/bash /run/credentials/@system/jorix.test-script' | base64 -w0)
DROPIN=$(printf '%s\n' '[Unit]' 'Wants=jorix-test.service' | base64 -w0)
MEDIA=()
if [ -n "${ISO:-}" ]; then MEDIA=(-cdrom "$ISO" -boot d); fi
qemu-system-x86_64 \
  -machine q35,accel=kvm,smm=on -global driver=cfi.pflash01,property=secure,value=on -cpu host -smp 4 -m "${MEM:-8G}" \
  -drive if=pflash,format=raw,readonly=on,file=$CODE \
  -drive if=pflash,format=raw,file=vars.fd \
  -drive file=disk.qcow2,if=virtio "${MEDIA[@]}" \
  -audiodev none,id=snd -device intel-hda -device hda-duplex,audiodev=snd \
  -vga virtio -display none -device qemu-xhci -device usb-tablet \
  -qmp "unix:$PWD/qmp.sock,server,nowait" \
  -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
  -serial "file:$PWD/$SERIAL" \
  -monitor "unix:$PWD/mon.sock,server,nowait" \
  -smbios "type=11,value=io.systemd.credential.binary:systemd.extra-unit.jorix-test.service=$UNIT" \
  -smbios "type=11,value=io.systemd.credential.binary:systemd.unit-dropin.graphical.target=$DROPIN" \
  -smbios "type=11,value=io.systemd.credential.binary:jorix.test-script=$(base64 -w0 "$GUEST_SCRIPT")" \
  "$@" -daemonize -pidfile "$PWD/qemu.pid"
hmp() { (echo "$1"; sleep 2) | socat - "unix-connect:$PWD/mon.sock" >/dev/null || true; }
# click X Y: left click at that point of a 1280x800 screen
click() {
  python3 - "$1" "$2" <<'PY'
import json, socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect("qmp.sock"); f = s.makefile("rw")
def cmd(name, **a):
    f.write(json.dumps({"execute": name, "arguments": a}) + "\n"); f.flush()
    while True:
        r = json.loads(f.readline())
        if "return" in r: return
        if "error" in r: sys.exit(str(r))
f.readline(); cmd("qmp_capabilities")
x, y = int(sys.argv[1]) * 32767 // 1280, int(sys.argv[2]) * 32767 // 800
cmd("input-send-event", events=[{"type": "abs", "data": {"axis": a, "value": v}} for a, v in (("x", x), ("y", y))])
for down in (True, False):
    time.sleep(0.2); cmd("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": down}}])
PY
}
running() { kill -0 "$(cat qemu.pid 2>/dev/null)" 2>/dev/null; }
start=$SECONDS; end=$((SECONDS + MINUTES * 60)); next=$((SECONDS + 300))
while running && [ $SECONDS -lt $end ]; do
  # "JORIX-TEST: KEY <n> <key>" presses a key on the VM's keyboard, once per number
  while read -r num key; do
    [ -f "shots/.key$num" ] || { touch "shots/.key$num"; hmp "sendkey $key"; }
  done < <(grep -ao 'JORIX-TEST: KEY [0-9]* [a-z0-9-]*' "$SERIAL" | awk '{print $3, $4}')
  # "JORIX-TEST: CLICK <n> <x> <y>" clicks the mouse, once per number
  while read -r num x y; do
    [ -f "shots/.click$num" ] || { touch "shots/.click$num"; click "$x" "$y"; }
  done < <(grep -ao 'JORIX-TEST: CLICK [0-9]* [0-9]* [0-9]*' "$SERIAL" | awk '{print $3, $4, $5}')
  for s in $(grep -ao 'JORIX-TEST: SCREENSHOT [a-z0-9-]*' "$SERIAL" | awk '{print $3}' | sort -u); do
    [ -f "shots/$s.ppm" ] || hmp "screendump $PWD/shots/$s.ppm"
  done
  # Encrypted disk: a start is waiting to be unlocked while the guest has announced fewer boots
  # than there were starts. Type the passphrase 35 seconds into a start, then every 90 seconds.
  if [ -n "${DISK_PASSPHRASE:-}" ] && [ -z "${ISO:-}" ]; then
    starts=$((1 + $(grep -ac 'JORIX-TEST: REBOOT' "$SERIAL" 2>/dev/null || true)))
    if [ "$starts" != "${seen_starts:-0}" ]; then seen_starts=$starts; try_at=$((SECONDS + 35)); fi
    if [ "$(grep -ac 'JORIX-TEST: BOOT [0-9]' "$SERIAL" 2>/dev/null || true)" -lt "$starts" ] && [ $SECONDS -ge "$try_at" ]; then
      try_at=$((SECONDS + 90)); hmp "screendump $PWD/shots/unlock-$starts.ppm"
      for k in $(grep -o . <<<"$DISK_PASSPHRASE") ret; do hmp "sendkey $k"; done
    fi
  fi
  # After the first restart, catch the boot splash.
  if grep -aq 'JORIX-TEST: REBOOT' "$SERIAL" 2>/dev/null; then
    : "${restarted:=$SECONDS}"
    for t in 15 25 35; do
      [ $((SECONDS - restarted)) -lt $t ] || [ -f "shots/restart-$t.ppm" ] || hmp "screendump $PWD/shots/restart-$t.ppm"
    done
  fi
  # Nothing heard yet: show what is on the screen, and give up after 15 minutes.
  if ! grep -aq 'JORIX-TEST' "$SERIAL" 2>/dev/null; then
    for t in 20 60 120 300; do
      [ $((SECONDS - start)) -lt $t ] || [ -f "shots/silent-$t.ppm" ] || hmp "screendump $PWD/shots/silent-$t.ppm"
    done
    # Secure Boot, first start from the disk: enrol the key on the blue screen, as docs/INSTALL.md says.
    if [ "${SECUREBOOT:-}" = 1 ] && [ -z "${ISO:-}" ] && [ $((SECONDS - start)) -ge 25 ] && [ ! -f shots/.mok ]; then
      touch shots/.mok; i=0
      for k in down ret  down ret  down ret  u n i v e r s a l b l u e ret  ret; do
        case $k in ret) i=$((i + 1)); hmp "screendump $PWD/shots/mok-$i.ppm";; esac
        hmp "sendkey $k"
      done
    fi
    [ $((SECONDS - start)) -lt 900 ] || { echo "The VM said nothing for 15 minutes"; break; }
  fi
  if [ $SECONDS -ge $next ]; then
    next=$((SECONDS + 300)); grep -a 'JORIX-TEST' "$SERIAL" | tail -2 || true
  fi
  sleep 3
done
if running; then
  echo "VM still running after the time limit"; hmp "screendump $PWD/shots/zz-timeout.ppm"; hmp quit
fi
