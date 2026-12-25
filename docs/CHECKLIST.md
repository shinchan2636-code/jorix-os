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
- [x] ISO downloaded to `B:\JorixOS\iso\2026-12-25`; SHA-256 matches the build (`326e519d...a2ff7b0`), and this same file passed the install test (run 51703289001)
- [x] Virtual machine boots the ISO to the desktop (UEFI, QEMU/KVM on GitHub). Evidence: run 51527399120, screenshot at minute 4 shows the KDE desktop with "Install to Hard Drive"
- [x] Install to a virtual disk completes and the installed system boots, logs in, updates and rolls back. Evidence: runs 51694825063 and 51703289001 (installer in text mode; the graphical installer opens but was not clicked through)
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
- [ ] Tested on real hardware (drivers, Wi-Fi, graphics, sound, suspend). A virtual machine cannot prove this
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

## Stage 4: Jorix Welcome and Windows-installer helper

### Must
- [x] Jorix Welcome opens with Jorix screens. Evidence: run 51587256263 screenshot (live session)
- [x] Jorix Welcome opens on an installed system's first login. Evidence: run 51594104965 screenshot
- [x] The command behind the main Jorix Welcome buttons works (store, web apps, Lutris, Steam, WinBoat, open Windows program, Android set-up and open, advanced tools, links). Evidence: run 51622866581. Not run: Android extras, graphics card choice and reset
- [x] Windows-installer helper: opening a `.exe` offers the Linux app, web app, Proton or WinBoat. Evidence: run 51622866581 screenshot
- [x] A real Windows program installs, appears in the menu and opens (7-Zip through Proton). Evidence: same run
- [ ] WinBoat: full Windows install and one business app (needs a real PC and a Windows licence)

## Update safety

### Must
- [x] Updates reach users only after an automated update, first-login and rollback test. Evidence: release gate runs 51600768372 and 51613370356
- [x] A failed check stops the release. Evidence: run 51603138706 did not move `latest`
- [ ] Installed PCs reject updates not signed with the Jorix OS key (built; needs the owner to create the key)

## Phase 3: app layers and branding

### Must
- [x] Logo in the start menu and About page. Evidence: run 51553642710 screenshot
- [x] Default wallpaper on the desktop and lock screen. Evidence: same run
- [x] Accent colour, hostname `jorix`, support links, bootloader entry name
- [x] Bazzite Portal and announcement pop-ups no longer auto-start
- [x] Live welcome dialog says Jorix OS. Evidence: run 51595707174 screenshot
- [x] Boot splash shows the Jorix logo after updates too. Evidence: run 51717246603 screenshots (Bazzite logo before the update, Jorix after). The 25 December ISO still shows Bazzite's logo until its first update
- [x] Login screen shows the Jorix OS wallpaper. Evidence: run 51611470655 screenshot
- [x] Installer screens show the Jorix logo and name. Evidence: run 51703289001 screenshot
- [ ] Bazzite Portal app and `ujust` texts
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
- [ ] Licence and trademark check (attribution to Bazzite / Universal Blue / Fedora)
- [x] Install guide: `docs/INSTALL.md`

### Should
- [ ] Download page
