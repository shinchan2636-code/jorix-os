# Jorix OS: checklist

Sorted by MoSCoW. Tick only when there is evidence.

## Phase 1: repository and first build

### Must
- [x] Name chosen: Jorix OS
- [x] Base chosen: Bazzite stable
- [x] Image settings changed to `jorix-os` / `shinchan2636-code`
- [x] Installer config points at `ghcr.io/shinchan2636-code/jorix-os`
- [x] OS display name set to "Jorix OS" in the build script, with a self-check
- [x] Project documents written (plan, checklist, change log)
- [x] Public repository `shinchan2636-code/jorix-os` created
- [x] Image signed (keyless, with the build workflow's GitHub identity; no private key to store). Evidence: `Sign container image` passed in run 51459513951
- [x] Pull request build green on GitHub Actions (builds the image, does not publish). Evidence: run 51455004020, pull request #2
- [x] Merged to `main`; published build green. Evidence: run 51459513951
- [x] Image pushed to `ghcr.io/shinchan2636-code/jorix-os` (`Push To GHCR` passed)
- [x] Package visibility confirmed as public (checked on the GHCR package page)

## Phase 2: installer and VM test

### Must
- [x] Live ISO built by the "Build live ISO" workflow (Titanoboa). Evidence: run 51466533604, artifact `jorix-os-live-iso`, 8.07 GB
- [x] qcow2 VM disk image built. Evidence: run 51461972236
- [x] ISO downloaded to `B:\JorixOS\iso\2026-12-26`; SHA-256 matches the builds (standard `28d90a66...0a926308`, Nvidia `1068fe7a...43784b24`), and these same files passed the install test (runs 51888213465 and 51892211907)
- [x] Virtual machine boots the ISO to the desktop (UEFI, QEMU/KVM on GitHub). Evidence: run 51527399120, screenshot at minute 4 shows the KDE desktop with "Install to Hard Drive"
- [x] Install to a virtual disk completes and the installed system boots, logs in, updates and rolls back. Evidence: runs 51694825063 and 51703289001 (installer in text mode)
- [x] Graphical installer clicked through to "Successfully installed", then boots, updates and rolls back. Evidence: run 51728112242
- [x] Secure Boot on: starts from USB, installs, explains the blue screen, key enrolled, boots. Evidence: run 51761349905. Update and rollback with Secure Boot on: run 51744258580
- [x] Disk encryption chosen in the installer: installs, unlocks with the passphrase at each start, updates and rolls back. Evidence: run 51816586078 (the unlock screen itself was not photographed)
- [x] The installer is tested automatically every week, with Secure Boot on (`build-iso.yml`). Evidence: run 51862034803, started by hand to prove the chain
- [x] Jorix Welcome: "Back up your files" (Pika Backup) and "Coming from Windows?" guide (`docs/FROM-WINDOWS.md`). Evidence: run 51874999823
- [x] Windows programs still install when GitHub's API refuses the connection (second Proton download route). Evidence: run 51874999823, with the API blocked
- [x] `main` branch protected on GitHub: changes only through a pull request, no forced changes or deletion, owner included
- [x] Automatic updates run by themselves and download the new version. Evidence: run 51922945060
- [x] Security settings of a new PC: SELinux on, firewall on, remote login off, root locked, no empty passwords. Evidence: run 51922945060
- [x] Windows-formatted drives (NTFS and exFAT) open and can be written to; printing without extra drivers is set up. Evidence: run 51922945060 (no real printer tried)
- [ ] Decide on a stricter firewall: like Fedora, it lets local network devices reach apps on ports above 1024, which phone linking and LAN games use
- [x] "About" screen shows Jorix OS. Evidence: run 51553642710 screenshot
- [x] Update with rollback tested. Evidence: run 51694825063
- [ ] A Steam game played (needs a real PC with a graphics card)

### Should
- [ ] Waydroid tested (also check Nvidia graphics)

## Stage 1: core OS stability (owner's order of work)

### Must
- [x] Installed system boots to the graphical login in a UEFI virtual machine. Evidence: run 51544357474
- [x] Networking works (address assigned, registry reachable)
- [x] No failed services after boot
- [x] Update downloads, stages and boots. Evidence: same run, booted digest changed
- [x] Recovery: previous version kept and rollback can be queued
- [ ] Tested on real hardware (drivers, Wi-Fi, graphics, sound, suspend). A virtual machine cannot prove this. Use `docs/PC-TEST.md`
- [x] Rollback actually booted back into. Evidence: run 51600768372

## Stage 3: Android first-boot setup

### Must
- [x] Android images download and initialise on an installed Jorix OS. Evidence: run 51576214290 (LineageOS 20, 2.3 GB)
- [x] Android container service starts
- [x] "Set up Android apps" button for the user (opt-in, because it downloads about 1 GB). Evidence: run 51622866581
- [x] Android session starts on the desktop. Evidence: run 51622866581 screenshot (software drawing, because the test VM has no graphics card)
- [x] An Android app (F-Droid) installs and opens. Evidence: same run

### Should
- [ ] Android windows integrated with the desktop (multi-window)
- [ ] Tested on real hardware, including Nvidia graphics

## Stage 4: Jorix Home (was Jorix Welcome) and Windows-installer helper

### Must
- [x] Jorix Welcome opens with Jorix screens. Evidence: run 51587256263 screenshot (live session)
- [x] Jorix Welcome opens on an installed system's first login. Evidence: run 51594104965 screenshot
- [x] The command behind the main Jorix Welcome buttons works (store, web apps, Lutris, Steam, WinBoat, open Windows program, Android set-up and open, advanced tools, links). Evidence: run 51622866581. Not run: Android extras, graphics card choice and reset
- [x] Jorix Home, our own app, replaces Jorix Welcome: PC check-up, program search, fix buttons. Evidence: run 51951641127, screenshots `first-login` and `home-search`
- [x] Jorix Home: advice tested for a failing drive, wrong graphics version, full drive, old laptop battery and more (`tests/test_checks.py`), and the failing-drive warning shown on a real desktop. Evidence: run 51944756040 screenshot
- [x] New installers show Jorix Home at first login, both versions. Evidence: runs 51968323858 and 51968347756 screenshots
- [x] Files and bookmarks copied from a Windows drive, nothing overwritten, the drive unchanged. Evidence: run 52008366061
- [x] Connecting a Windows drive offers to copy the files, instead of Bazzite's warning. Evidence: run 52008366061, screenshot `drive-offer`
- [x] Fix tab: a muted PC repaired; internet, Bluetooth, printer, taskbar and report give the right answer. Evidence: run 52008366061
- [x] Release gate also tests Jorix Home, copying files and the fixes
- [x] Security review of Jorix Home, four fixes. Evidence: run 52024937161 (`files-not-runnable`) and `tests/test_files_and_fix.py`
- [x] Installers with all of this, both versions. Evidence: runs 52029938827 and 52029966553
- [x] All buttons still work after an app is installed from Jorix Home. Evidence: run 51951641127
- [x] Windows-installer helper: opening a `.exe` offers the Linux app, web app, Proton or WinBoat. Evidence: run 51622866581 screenshot
- [x] A real Windows program installs, appears in the menu and opens (7-Zip through Proton). Evidence: same run
- [ ] WinBoat: full Windows install and one business app (needs a real PC and a Windows licence)

## Update safety

### Must
- [x] Updates reach users only after an automated update, first-login and rollback test. Evidence: release gate runs 51600768372 and 51613370356
- [x] A failed check stops the release. Evidence: run 51603138706 did not move `latest`
- [x] The signing rule works on an installed system: refuses unsigned updates and updates signed with another key, accepts the right key. Evidence: run 51916666314, with throwaway keys
- [ ] Signing rule switched on for everyone (needs the owner to create the key)

## Phase 3: app layers and branding

### Must
- [x] Logo in the start menu and About page. Evidence: run 51553642710 screenshot
- [x] Default wallpaper on the desktop and lock screen. Evidence: same run
- [x] Accent colour, hostname `jorix`, support links, bootloader entry name
- [x] Bazzite Portal and announcement pop-ups no longer auto-start
- [x] Live welcome dialog says Jorix OS. Evidence: run 51595707174 screenshot
- [x] Boot splash shows the Jorix logo after updates too. Evidence: run 51717246603 screenshots (Bazzite logo before the update, Jorix after).
- [x] Login screen shows the Jorix OS wallpaper. Evidence: run 51611470655 screenshot
- [x] Installer screens show the Jorix logo and name. Evidence: run 51703289001 screenshot
- [x] Bazzite Portal renamed Jorix OS Tools; its buttons that would replace Jorix OS with Bazzite are removed, with a build check
- [x] Terminal greeting, `ujust` messages and software store notes say Jorix OS, and help links go to our support page. Command names such as `bazzite-rollback-helper` stay, because Bazzite's tools rely on them
- [x] Nvidia version (GTX 16 series and RTX) published after its own release gate: driver 620.85.02 present for the kernel, first login, rollback. Evidence: run 51882809018
- [x] Nvidia installer: goes through the graphical installer with Secure Boot on, then boots. Evidence: run 51892211907
- [ ] Nvidia version tried on a PC with an Nvidia card
- [ ] Vector or high-resolution logo originals (current files are cropped from a 1536x1024 image)

### Should
- [x] Waydroid first-boot setup (opt-in button)
- [ ] WinBoat preinstalled and tested with one business app
- [x] Welcome screen

### Could
- [ ] Darling, labelled experimental

## Phase 4: release

### Must
- [x] Security review by hand, 25 December 2026: no keys in the history, outside actions pinned, least permissions, Secure Boot certificate now checked against a fixed checksum. Not an independent audit
- [ ] Signature policy shipped so installed systems verify updates (currently unverified)
- [x] Credits and licences for Bazzite, Universal Blue, Fedora, WinBoat and Waydroid in the README
- [ ] Trademark check of the name by a professional
- [x] Install guide: `docs/INSTALL.md`
- [x] Steps to turn Secure Boot on afterwards, in the install guide (written 2 January 2027, not yet tried on a real PC)
- [x] Real-PC test list: `docs/PC-TEST.md`, and a public report form on GitHub
- [x] From the USB stick, Jorix Home says whether the PC is ready before installing. Evidence: run 53288369358, screenshot `live-home`, then the install passed
- [x] Release step waits for the registry, after a release stopped on 30 December. Evidence: run 53210074561

### Should
- [ ] Download page
