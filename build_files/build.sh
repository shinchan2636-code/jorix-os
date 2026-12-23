#!/bin/bash

set -ouex pipefail

# Copy the contents of system_files/ of the git repo to /
cp -avf "/ctx/system_files"/. /

### Jorix OS branding
# Only the display name changes. ID/VARIANT_ID stay as Bazzite's because
# Bazzite's own tools (ujust, updater) read them.
OS_RELEASE=/usr/lib/os-release
grep -q '^PRETTY_NAME=' "$OS_RELEASE"   # fail the build if the file layout changes
sed -i 's|^PRETTY_NAME=.*|PRETTY_NAME="Jorix OS (based on Bazzite)"|' "$OS_RELEASE"
sed -i 's|^NAME=.*|NAME="Jorix OS"|' "$OS_RELEASE"
grep -q '^NAME="Jorix OS"$' "$OS_RELEASE"   # self-check: branding applied
