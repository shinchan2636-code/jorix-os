#!/bin/bash
# Boots disk.qcow2 (and $ISO, if set) in QEMU/KVM with UEFI, runs $GUEST_SCRIPT inside it, and
# waits until the VM powers itself off. The guest prints "JORIX-TEST: SCREENSHOT <name>" to ask
# for a screenshot. Scripts go in through systemd credentials, so the image is not modified.
# Usage: ISO=... GUEST_SCRIPT=... SERIAL=... MINUTES=... tests/run-vm.sh [extra qemu args]
set -euo pipefail
: "${GUEST_SCRIPT:?}" "${SERIAL:=serial.log}" "${MINUTES:=75}"
mkdir -p shots
[ -f vars.fd ] || cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
rm -f mon.sock qemu.pid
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
  -machine q35,accel=kvm -cpu host -smp 4 -m "${MEM:-8G}" \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file=vars.fd \
  -drive file=disk.qcow2,if=virtio "${MEDIA[@]}" \
  -vga virtio -display none \
  -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
  -serial "file:$PWD/$SERIAL" \
  -monitor "unix:$PWD/mon.sock,server,nowait" \
  -smbios "type=11,value=io.systemd.credential.binary:systemd.extra-unit.jorix-test.service=$UNIT" \
  -smbios "type=11,value=io.systemd.credential.binary:systemd.unit-dropin.graphical.target=$DROPIN" \
  -smbios "type=11,value=io.systemd.credential.binary:jorix.test-script=$(base64 -w0 "$GUEST_SCRIPT")" \
  "$@" -daemonize -pidfile "$PWD/qemu.pid"
hmp() { (echo "$1"; sleep 2) | socat - "unix-connect:$PWD/mon.sock" >/dev/null || true; }
running() { kill -0 "$(cat qemu.pid 2>/dev/null)" 2>/dev/null; }
start=$SECONDS; end=$((SECONDS + MINUTES * 60)); next=$((SECONDS + 300))
while running && [ $SECONDS -lt $end ]; do
  # "JORIX-TEST: KEY <n> <key>" presses a key on the VM's keyboard, once per number
  while read -r num key; do
    [ -f "shots/.key$num" ] || { touch "shots/.key$num"; hmp "sendkey $key"; }
  done < <(grep -ao 'JORIX-TEST: KEY [0-9]* [a-z0-9-]*' "$SERIAL" | awk '{print $3, $4}')
  for s in $(grep -ao 'JORIX-TEST: SCREENSHOT [a-z0-9-]*' "$SERIAL" | awk '{print $3}' | sort -u); do
    [ -f "shots/$s.ppm" ] || hmp "screendump $PWD/shots/$s.ppm"
  done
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
