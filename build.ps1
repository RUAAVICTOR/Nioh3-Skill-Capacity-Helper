$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$app = Join-Path $PSScriptRoot 'apps/capacity-demo'
$rustc = if (Get-Command rustc -ErrorAction SilentlyContinue) { 'rustc' } else { "$HOME/.cargo/bin/rustc.exe" }
& $rustc -O "$app/bin/save_decrypt.rs" -o "$app/bin/save_decrypt.exe"
if ($LASTEXITCODE) { throw 'Rust build failed' }
py -3.13 -m PyInstaller --onefile --noconsole --name Nioh3-Skill-Capacity-Helper --exclude-module PyQt5 --paths "$app" --add-data "$app/index.html;." --add-data "$app/data/catalog_v302.json;data" --add-data "$app/data/map_calibration.json;data" --add-data "$app/maps;maps" --add-data "$app/bin/save_decrypt.exe;bin" --add-data "$PSScriptRoot/assets/nioh3-scroll-generator-icon.png;assets" "$app/server.py"
if ($LASTEXITCODE) { throw 'Packaging failed' }
Get-FileHash -Algorithm SHA256 dist/Nioh3-Skill-Capacity-Helper.exe
