# Log Server Build Script
param([switch]$SkipUpload, [switch]$CleanOnly)
$ErrorActionPreference = "Stop"

function Get-Version {
    $v = & .\venv\Scripts\python.exe -c "from src import __version__; print(__version__)"
    return $v.Trim()
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  Log Server Build Tool" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Clean
Write-Host "[1/6] Cleaning..." -ForegroundColor Cyan
"build", "dist", "release" | ForEach-Object { if (Test-Path $_) { Remove-Item $_ -Recurse -Force } }
Get-ChildItem -Filter "*.spec" | Remove-Item -Force -ErrorAction SilentlyContinue
Write-Host "  OK`n" -ForegroundColor Green

if ($CleanOnly) { exit 0 }

# Install PyInstaller
Write-Host "[2/6] Checking PyInstaller..." -ForegroundColor Cyan
& .\venv\Scripts\pip.exe show pyinstaller > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    & .\venv\Scripts\pip.exe install pyinstaller | Out-Null
}
Write-Host "  OK`n" -ForegroundColor Green

# Build
Write-Host "[3/6] Building..." -ForegroundColor Cyan
$version = Get-Version
Write-Host "  Version: $version" -ForegroundColor Yellow
& .\venv\Scripts\pyinstaller.exe `
    --clean `
    --noconfirm `
    --name log_server `
    --add-data "config;config" `
    --add-data "src;src" `
    --hidden-import yaml `
    --hidden-import dotenv `
    --hidden-import schedule `
    --hidden-import smb `
    --hidden-import pysmb `
    --hidden-import encodings `
    --hidden-import encodings.utf_8 `
    --hidden-import encodings.cp1252 `
    --collect-all encodings `
    --noupx `
    main.py
Write-Host "  OK`n" -ForegroundColor Green

# Create Release
Write-Host "[4/6] Creating release..." -ForegroundColor Cyan
$releaseDir = "dist\log_server_release"
New-Item -ItemType Directory -Path $releaseDir -Force | Out-Null
Copy-Item -Path "dist\log_server\*" -Destination $releaseDir -Recurse -Force
Copy-Item -Path ".env" -Destination "$releaseDir\.env.example" -Force
Copy-Item -Path "README.md", "QUICKSTART.md", "CHANGELOG.md" -Destination $releaseDir -Force
New-Item -ItemType Directory -Path "$releaseDir\logs" -Force | Out-Null
"Log Server v$version - See README.md for details" | Out-File "$releaseDir\README.txt"
Write-Host "  OK`n" -ForegroundColor Green

# Compress
Write-Host "[5/6] Compressing..." -ForegroundColor Cyan
$date = Get-Date -Format "yyyyMMdd"
$zipName = "log_server_v${version}_${date}.zip"
if (Test-Path $zipName) { Remove-Item $zipName -Force }
Compress-Archive -Path "dist\log_server_release\*" -DestinationPath $zipName -Force
$zipSize = [math]::Round((Get-Item $zipName).Length / 1MB, 2)
Write-Host "  OK: $zipName ($zipSize MB)`n" -ForegroundColor Green

# Upload
if (-not $SkipUpload) {
    Write-Host "[6/6] Uploading to NAS..." -ForegroundColor Cyan
    $nasPath = "\\10.250.0.1\mdt\Script\chunwei_tset\tools\log_server"
    
    # Load NAS credentials from .env
    if (Test-Path ".env") {
        Get-Content ".env" | ForEach-Object {
            if ($_ -match "^NAS_USERNAME=(.+)$") { $nasUser = $matches[1] }
            if ($_ -match "^NAS_PASSWORD=(.+)$") { $nasPass = $matches[1] }
        }
    }
    
    # Connect to NAS if not already connected
    if (-not (Test-Path "\\10.250.0.1\mdt")) {
        Write-Host "  Connecting to NAS..." -ForegroundColor Yellow
        if ($nasUser -and $nasPass) {
            net use \\10.250.0.1\mdt /user:$nasUser $nasPass 2>&1 | Out-Null
        } else {
            Write-Host "  Warning: NAS credentials not found in .env" -ForegroundColor Yellow
        }
    }
    
    # Create directory and upload
    try {
        if (-not (Test-Path $nasPath)) { 
            New-Item -ItemType Directory -Path $nasPath -Force | Out-Null 
            Write-Host "  Created NAS directory" -ForegroundColor Yellow
        }
        Copy-Item -Path $zipName -Destination "$nasPath\" -Force
        Copy-Item -Path $zipName -Destination "$nasPath\log_server_latest.zip" -Force
        Write-Host "  OK`n" -ForegroundColor Green
        Write-Host "NAS: $nasPath\" -ForegroundColor Cyan
    }
    catch {
        Write-Host "  Failed to upload: $_" -ForegroundColor Red
        Write-Host "  Please upload manually to: $nasPath\" -ForegroundColor Yellow
    }
} else {
    Write-Host "[6/6] Skipped upload`n" -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  Build Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "`nLocal: $zipName`n" -ForegroundColor Cyan
