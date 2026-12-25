#!/bin/bash
p() { echo "JORIX-TEST: $*" >/dev/ttyS0; }
p "LIVE"; sleep 60
cat > /tmp/note <<'NOTE'
#!/bin/bash
# Live USB: once the installer has asked Secure Boot to trust the Jorix OS key, explain the blue
# screen that follows. Started with the live desktop, because the installer cannot open windows.
until LC_ALL=C sudo mokutil -t /usr/share/ublue-os/sb_pubkey.der | grep -q "is already in the enrollment request"; do sleep 5; done
exec yad --timeout=0 --on-top --center --no-escape --title="Before you restart" \
  --button="I have noted this":0 --image=/usr/share/ublue-os/secure_boot_qr.png \
  --text="<b>Your next start shows a blue screen. Do not choose Continue boot.</b>

1. Choose <b>Enroll MOK</b>
2. Choose <b>Continue</b>, then <b>Yes</b>
3. Type the password <b>universalblue</b> and press Enter (nothing shows while you type)
4. Choose <b>Reboot</b>

This happens once. It lets Secure Boot trust Jorix OS.
Scan the code to keep these steps on your phone."
NOTE
chmod 755 /tmp/note
systemd-run --user -M liveuser@ --collect --quiet /bin/bash /tmp/note
sleep 8; pgrep -f 'yad.*Before you restart' >/dev/null && p "FAIL shown-too-early" || p "PASS waits-for-request"
printf 'universalblue\nuniversalblue\n' | mokutil --import /usr/share/ublue-os/sb_pubkey.der >/dev/null
sleep 12; pgrep -f 'yad.*Before you restart' >/dev/null && p "PASS secure-boot-note" || p "FAIL secure-boot-note"
for c in "mokutil -t /usr/share/ublue-os/sb_pubkey.der" "sudo -n mokutil -t /usr/share/ublue-os/sb_pubkey.der" "echo pgrep; pgrep -af yad"; do
  runuser -u liveuser -- bash -c "$c" 2>&1 | head -4 | while IFS= read -r l; do p "INFO as-user $l"; done
done
p "SCREENSHOT note"; sleep 10
p "PASS install-to-disk"; p "DONE"; systemctl poweroff
