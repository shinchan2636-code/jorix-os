# Creates the Jorix OS signing key on this PC. Run once.
# The private key never leaves this PC except when you paste it into GitHub's secret page.
$ErrorActionPreference = 'Stop'
$dir = 'B:\JorixOS\signing'
New-Item -ItemType Directory -Force $dir | Out-Null
Set-Location $dir
if (Test-Path "$dir\cosign.key") { Write-Host 'A key already exists in B:\JorixOS\signing. Nothing was changed.'; return }

$base = 'https://github.com/sigstore/cosign/releases/download/v3.1.5'
Write-Host 'Downloading the signing tool (cosign)...'
curl.exe -fsSL -o cosign.exe "$base/cosign-windows-amd64.exe"
curl.exe -fsSL -o checksums.txt "$base/cosign_checksums.txt"
$want = ((Select-String -Path checksums.txt -Pattern 'cosign-windows-amd64\.exe$').Line -split '\s+')[0]
$have = (Get-FileHash cosign.exe -Algorithm SHA256).Hash.ToLower()
if (-not $want -or $want -ne $have) { Remove-Item cosign.exe; throw 'The download does not match its checksum. Stopped.' }

# No password, because GitHub has nobody to type one. PowerShell cannot pass an empty setting to a
# program, so the empty password comes from an empty file.
Remove-Item Env:COSIGN_PASSWORD -ErrorAction SilentlyContinue
New-Item -ItemType File -Force empty.txt | Out-Null
cmd /c "cosign.exe generate-key-pair < empty.txt 2>&1"
if (-not (Test-Path cosign.key)) { throw 'The key was not created.' }
# Check it opens without a password and matches the public key.
$pub = (cmd /c "cosign.exe public-key --key cosign.key < empty.txt 2>nul") -join "`n"
if ($pub.Trim() -ne ((Get-Content cosign.pub) -join "`n").Trim()) {
    Remove-Item cosign.key, cosign.pub
    throw 'The key did not pass its check, so it was removed. Run this again.'
}
Remove-Item empty.txt
Write-Host 'The key was created and checked.'

Get-Content cosign.key -Raw | Set-Clipboard
Start-Process 'https://github.com/shinchan2636-code/jorix-os/settings/secrets/actions/new'
Write-Host ''
Write-Host 'The private key is now on your clipboard and GitHub is opening in your browser.'
Write-Host '  1. Name:   SIGNING_SECRET'
Write-Host '  2. Secret: press Ctrl+V'
Write-Host '  3. Click "Add secret"'
Read-Host 'Press Enter here afterwards to clear the clipboard'
Set-Clipboard -Value ' '
Write-Host 'Done. Back up B:\JorixOS\signing\cosign.key somewhere safe and never share it.'
