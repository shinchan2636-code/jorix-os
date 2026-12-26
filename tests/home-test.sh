# Jorix Home and what its buttons do on this PC. Runs in the release gate, so a fault here never reaches people.
# Needs apps-lib.sh in front.
# Jorix Home: at later logins it stays closed, and what its fix buttons rely on is really there.
u 'jorix-welcome --login'; sleep 130
check home-quiet-second-login bash -c '! pgrep -u jorixtest -f jorix-welcome.py'
u 'busctl --user introspect org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt > ~/logout.txt'; sleep 5
check home-restart-button grep -q promptReboot /home/jorixtest/logout.txt
u 'systemsettings --list > ~/settings.txt'; sleep 8
check home-network-button grep -q kcm_networkmanagement /home/jorixtest/settings.txt
check home-switch-button skopeo inspect --no-tags "docker://$(python3 -B -c 'import sys; sys.path.insert(0, "/usr/libexec"); import jorix_checks; print(jorix_checks.NVIDIA_IMAGE)')"
for t in pkexec fwupdmgr notify-send xdg-terminal-exec; do check "home-tool-$t" command -v $t; done
u 'jorix-open-windows --install org.videolan.VLC'
check home-install-button wait_for 600 app 'vlc'
shot home-installed 10
check one-app-source test "$(runuser -u jorixtest -- flatpak remotes --columns=name | grep -c '^flathub$')" = 1
pkill -u jorixtest vlc; sleep 3
# a failing drive must warn even when the window stays closed
cat > /tmp/warn.py <<'PY'
import runpy, sys
sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_checks as c, time
real = c.gather; c.gather = lambda: real() | {"failing": ["Test drive"]}; time.sleep = lambda s: None
sys.argv = ["jorix-welcome.py", "--login"]; runpy.run_path("/usr/libexec/jorix-welcome.py", run_name="__main__")
PY
u 'python3 /tmp/warn.py'
shot home-drive-warning 8

# Files from Windows: a real NTFS drive with one person on it. The check-up must notice it by itself.
truncate -s 300M /var/tmp/win.img; loop=$(losetup -f --show /var/tmp/win.img); mkfs.ntfs -Q -L WINDRIVE "$loop" >/dev/null 2>&1
mkdir -p /var/tmp/win; mount -t ntfs3 "$loop" /var/tmp/win 2>&1 | info win-mount
w=/var/tmp/win/Users/Raul; mkdir -p $w/Documents/Work $w/Pictures "$w/AppData/Local/Google/Chrome/User Data/Default" /var/tmp/win/Users/Public/Documents
echo "from windows" > $w/Documents/letter.txt; echo plan > "$w/Documents/Work/plan ü.txt"; head -c 5M /dev/urandom > $w/Pictures/photo.jpg
echo '{"roots":{"bookmark_bar":{"name":"Bar","children":[{"type":"url","name":"JrComTech","url":"https://jrcomtech.com.au"}]}}}' > "$w/AppData/Local/Google/Chrome/User Data/Default/Bookmarks"
umount /var/tmp/win; udevadm settle; before=$(sha256sum < /var/tmp/win.img)
cat > /tmp/open.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_files as f
print(f.open_drive(sys.argv[1], None))
PY
where=$(python3 /tmp/open.py "$loop"); p "INFO win-opened $where"
check win-opened-read-only bash -c 'findmnt -no OPTIONS "$0" | grep -qE "^ro|,ro"' "$where"
# root opened it for this test, so let the test user in; on a real PC the person opens it
umount "$where"
u 'systemctl --user is-active ntfs-nag.service > ~/watch.txt'; sleep 3
check drive-watch-runs grep -qx active /home/jorixtest/watch.txt
mkdir -p /run/media/jorixtest/WINDRIVE; mount -t ntfs3 -o ro,uid=$(id -u jorixtest) "$loop" /run/media/jorixtest/WINDRIVE; chmod 755 /run/media/jorixtest
runuser -u jorixtest -- bash -c 'mkdir -p ~/Documents; echo mine > ~/Documents/letter.txt'
check drive-offer wait_for 20 app 'This drive has files from Windows'
shot drive-offer 3
u 'jorix-welcome --check > ~/check.txt'; sleep 25
check home-notices-windows-drive grep -q '^note *windows-drive' /home/jorixtest/check.txt
u 'jorix-welcome --page files'; shot home-files 20
cat > /tmp/bring.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_files as f
person = [x for d, w in f.windows_drives()[0] for x in f.people_on(f.open_drive(d, w))][0]
print(person.name, f.bring(person, ["Documents", "Pictures"]), f.bring(person, ["Documents", "Pictures"]))
PY
u 'python3 /tmp/bring.py > ~/bring.txt 2>&1'; sleep 15; info bring < /home/jorixtest/bring.txt
check files-brought grep -q '^Raul (3, 0, \[\]) (0, 3, \[\])$' /home/jorixtest/bring.txt
check files-same cmp /run/media/jorixtest/WINDRIVE/Users/Raul/Pictures/photo.jpg /home/jorixtest/Pictures/photo.jpg
check files-not-overwritten bash -c 'cd /home/jorixtest/Documents; grep -qx mine letter.txt && grep -q windows "letter (from Windows).txt" && test -f "Work/plan ü.txt"'
check files-not-runnable test -z "$(find /home/jorixtest/Documents /home/jorixtest/Pictures -type f -perm /111)"
check bookmarks-brought grep -q jrcomtech.com.au "/home/jorixtest/Documents/Bookmarks from Chrome.html"
pkill -u jorixtest -f jorix-welcome.py; sleep 2; umount /run/media/jorixtest/WINDRIVE
check windows-drive-unchanged test "$before" = "$(sha256sum < /var/tmp/win.img)"
losetup -d "$loop"; rm -f /var/tmp/win.img

# Something not working: break it, press the button's code, look at the result.
cat > /tmp/fix.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_fix as f
for name in sys.argv[1:]:
    print(name, *f.FIXES[name](), sep=" | ", flush=True)
PY
u 'wpctl set-mute @DEFAULT_AUDIO_SINK@ 1; python3 /tmp/fix.py sound internet bluetooth printing report desktop > ~/fix.txt 2>&1; wpctl get-volume @DEFAULT_AUDIO_SINK@ > ~/volume.txt'
wait_for 180 grep -q '^desktop' /home/jorixtest/fix.txt; sleep 8; info fix < /home/jorixtest/fix.txt; info volume < /home/jorixtest/volume.txt
check fix-sound bash -c 'grep -q "^sound | True | The sound was off" /home/jorixtest/fix.txt && ! grep -q MUTED /home/jorixtest/volume.txt'
check fix-internet grep -q '^internet | True' /home/jorixtest/fix.txt
check fix-bluetooth-says-none grep -q '^bluetooth | False | No Bluetooth' /home/jorixtest/fix.txt
check fix-printing-says-none grep -q '^printing | False | No printer' /home/jorixtest/fix.txt
check fix-desktop bash -c 'grep -q "^desktop | True" /home/jorixtest/fix.txt && pgrep -u jorixtest plasmashell'
check fix-report bash -c 'f=$(ls /home/jorixtest/Documents/Jorix\ OS\ report*.txt) && grep -q "== Processor ==" "$f" && ! grep -qw jorixtest "$f"'
u 'busctl --user introspect org.kde.KWin /KWin org.kde.KWin > ~/kwin.txt'; sleep 4
check fix-frozen-program grep -q killWindow /home/jorixtest/kwin.txt
for k in kcm_pulseaudio kcm_bluetooth kcm_printer_manager; do check "settings-$k" grep -q $k /home/jorixtest/settings.txt; done
u 'jorix-welcome --page fix'; shot home-fix 12; pkill -u jorixtest -f jorix-welcome.py; sleep 2
opens phone jorix-phone 'kdeconnect-app' 40

opens backup jorix-backup 'pika-backup' 600
