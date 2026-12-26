# Sourced by installed-system-test.sh after the test user has logged in.
# Helpers for home-test.sh and apps-test.sh, which run in that user's desktop session.
# KillMode=process: launchers such as gtk-launch exit at once, and the app must outlive them.
u() { systemd-run --user -M jorixtest@ --collect --quiet -p KillMode=process bash -c "$1" 2>&1 | info run; }
# Is a program matching $1 running? Shells are ignored: their command line contains the pattern too.
app() { local pid; for pid in $(pgrep -u jorixtest -f "$1"); do
  case "$(cat /proc/$pid/comm 2>/dev/null)" in ""|bash|sh|nohup|setsid|timeout) ;; *) return 0;; esac; done; return 1; }
shot() { sleep "${2:-1}"; p "SCREENSHOT $1"; sleep 8; }
button() { python3 - "$1" "${2:-}" <<'PY'
import sys, yaml
for s in yaml.safe_load(open('/usr/share/jorix/welcome.yml'))['screens']:
    for a in s['actions']:
        if a['id'] == sys.argv[1]:
            print(next((o['script'] for o in a.get('options', []) if o['id'] == sys.argv[2]), a.get('script')))
PY
}
wait_for() { local t=$1; shift; for _ in $(seq 1 $((t / 5))); do "$@" >/dev/null 2>&1 && return 0; sleep 5; done; return 1; }
opens() { # name, button id, process pattern, seconds
  u "$(button "$2")"
  check "button-$1" wait_for "$4" app "$3"
  shot "$1" "${5:-15}"
  pkill -u jorixtest -f "$3"; sleep 3
}
echo 'jorixtest ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/zz-test
pkill -u jorixtest -f jorix-welcome.py

