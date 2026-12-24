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

## Order of work (approved by the owner, 24 December 2026)

1. **Core OS stability.** Verify booting, drivers, networking, updates and recovery.
2. **Branding.** Jorix OS logo, colours, boot splash, login screen, desktop theme.
3. **Android first-boot setup.** Waydroid, Android initialisation, app installation.
4. **Windows compatibility.** Integrate WinBoat; evaluate alongside Wine and virtual machines. Not every Windows app will work.
5. **Signature policy.** Application signing, package verification, trusted software policy. Basic verification is not left to the end.
6. **Universal installer.** "Jorix Connect" to manage supported Linux, Windows and Android installers.
7. **Testing and optimisation.** Performance, security, compatibility, recovery.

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
