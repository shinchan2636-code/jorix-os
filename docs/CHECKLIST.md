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
- [ ] Signing key made; private key stored as the `SIGNING_SECRET` repository secret; `cosign.pub` committed
- [x] Pull request build green on GitHub Actions (builds the image, does not publish). Evidence: run 51455004020, pull request #2
- [ ] Merged to `main`; published build green
- [ ] Image visible at `ghcr.io/shinchan2636-code/jorix-os`

## Phase 2: installer and VM test

### Must
- [ ] ISO built by the "Build disk images" workflow
- [ ] ISO downloaded to `B:\JorixOS\iso`
- [ ] Virtual machine boots and installs from the ISO
- [ ] "About" screen shows Jorix OS
- [ ] A Linux app, a Steam/Proton game and an update with rollback tested

### Should
- [ ] Waydroid tested (also check Nvidia graphics)

## Phase 3: app layers and branding

### Must
- [ ] Logo, wallpaper, boot screen, installer branding (no Bazzite or Fedora marks)

### Should
- [ ] Waydroid first-boot setup
- [ ] WinBoat preinstalled and tested with one business app
- [ ] Welcome screen

### Could
- [ ] Darling, labelled experimental

## Phase 4: release

### Must
- [ ] Security review (no keys in the repository, signing verified)
- [ ] Licence and trademark check (attribution to Bazzite / Universal Blue / Fedora)
- [ ] Install guide

### Should
- [ ] Download page
