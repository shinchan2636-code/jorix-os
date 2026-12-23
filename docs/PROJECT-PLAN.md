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

## Phases

1. Repository, name, first image build
2. Installer ISO, boot test in a virtual machine
3. Windows and Android layers, welcome screen, full branding
4. Security review, documents, public release page
