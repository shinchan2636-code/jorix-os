# Jorix OS: project plan

Owner: JRCOMTECH. Started 24 December 2026.

## Goal

A free public operating system, under the Jorix OS name, that runs as many kinds of apps as realistically possible in one place.

## Decisions made

| Decision | Choice | Why |
|---|---|---|
| Build route | Custom Linux OS, not a new kernel | A new kernel would run no existing apps |
| Base | Bazzite (`ghcr.io/ublue-os/bazzite:stable`) | Steam, Proton and Waydroid already included |
| Build system | Universal Blue image template on GitHub Actions | Free, no build machine needed |
| Repository | `shinchan2636-code/jorix-os` (public) | Owner's GitHub account |
| Local project folder | `B:\JorixOS` | Owner's choice; no drive is formatted |
| First test target | Virtual machine | Nothing on the PC is at risk |

## Honest limits

- No OS runs every Linux, Windows, Mac and mobile app without issue.
- iPhone apps cannot run.
- Mac apps: only through Darling, which is experimental for apps with windows.
- Windows and macOS cannot be shipped inside Jorix OS. Users bring their own Windows licence.

## MoSCoW

### Must
- Own name, logo, wallpaper and boot screen
- GitHub repository that builds the OS image and installer ISO automatically
- Linux apps, Windows games (Steam/Proton), one app store (Flatpak)
- Automatic updates with rollback
- Image signing
- Tested in a virtual machine before public release

### Should
- Android apps set up on first boot (Waydroid)
- WinBoat preinstalled for Windows business apps
- Welcome screen: install a Windows app / Android app / game
- Download page and install guide

### Could
- Darling for Mac apps, labelled experimental
- JRCOMTECH tools and remote support agent
- Built-in AI assistant

### Won't (this version)
- Own kernel
- iPhone apps
- Shipping Windows or macOS inside the ISO
- Any promise that every app works

## Order of work (approved by the owner, 24 December 2026; reordered the same day)

1. **Core OS stability.** Done in a virtual machine; real hardware still to test.
2. **Branding.** Logo, wallpaper, colours done; installer, portal and login screen still to do.
3. **Android first-boot setup.** Waydroid, Android initialisation, app installation.
4. **Jorix Welcome and Windows-installer helper.** Moved up after a competitor review: a first-run tour, and a helper that catches a double-clicked `.exe` and offers the native app, the web app, Wine or WinBoat, in that order. This is the first part of Jorix Connect.
5. **Windows compatibility.** Integrate WinBoat; evaluate alongside Wine and virtual machines. Not every Windows app will work.
6. **Signature policy.** Application signing, package verification, trusted software policy.
7. **Jorix Connect (full).** One place to manage Linux, Windows and Android installers.
8. **Testing and optimisation.** Performance, security, compatibility, recovery.

### Working rules (from the owner)

- Do not rebuild or replace working components unnecessarily.
- Preserve existing functionality and configuration.
- Back up before significant changes (a `backup/...` branch on GitHub before each stage).
- Implement and test in stages.
- Keep clear documentation.
- Report compatibility limits honestly.
- Prioritise security, stability and long-term maintainability.

### Brand

Logo and palette supplied by the owner (`branding/source/jorix-os-brand-board.png`): Navy `#0B1F4D`, Blue `#0077FF`, Cyan `#00D4FF`, Red `#E53935`, Gold `#FFC107`, Light `#F3F6FB`. Tagline: "An Operating System by JrComTech".

## Competitor review (24 December 2026)

Main competitor for people leaving Windows: Zorin OS 18.2. Also Linux Mint; for gaming, Bazzite, SteamOS and Nobara.

### Must
- Windows-installer helper (Zorin recognises 430+ Windows installers and suggests alternatives)
- First-run welcome tour (Jorix currently shows nothing on first login)
- Jorix name in the installer, portal and help texts

### Should
- Web apps as desktop apps (for Microsoft 365, Teams and similar)
- OneDrive in the file manager
- Windows-style window snapping turned on and shown in the tour
- Open-source substitutes for Windows fonts
- A published support period
- Download page and website

### Could
- Remote desktop (RDP) login
- A lighter edition for old PCs
- Dual-boot guidance in the installer

### Won't (for now)
- A paid Pro edition

### Already ahead
- Read-only system image with tested update and rollback
- Gaming ready out of the box
- Android app support built in
- Signed images
