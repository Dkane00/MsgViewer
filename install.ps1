# MsgViewer installer and updater for Windows.
#
# Install or update with one command (in PowerShell):
#   irm https://raw.githubusercontent.com/Dkane00/MsgViewer/main/install.ps1 | iex
# or, from an unpacked MsgViewer download, double-click install-windows.bat.
#
# Running it again updates MsgViewer. Your settings, notes and tags are kept: they live in
# %APPDATA%\MsgViewer, not in the program folder.
#
# Copyright (c) 2026 David Kane W6MZT
# Co-authored by Claude Opus 5.5 (Anthropic)
#
# Licensed under the GNU General Public License v3.0.

param(
    [string]$Version = "",
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # makes downloads much faster in Windows PowerShell 5
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Repo    = "Dkane00/MsgViewer"
$Root    = Join-Path $env:LOCALAPPDATA "MsgViewer"   # app\ = the program, venv\ = its Python
$App     = Join-Path $Root "app"
$Venv    = Join-Path $Root "venv"
$Marker  = ".installed-by-installer"                 # tells MsgViewer it may update itself
$StartMenuLink = Join-Path ([Environment]::GetFolderPath("Programs")) "MsgViewer.lnk"
$DesktopLink   = Join-Path ([Environment]::GetFolderPath("Desktop")) "MsgViewer.lnk"

function Say($text)  { Write-Host $text -ForegroundColor Cyan }
function Warn($text) { Write-Host $text -ForegroundColor Yellow }
function Fail($text) {
    # throw, not exit: with "irm ... | iex", exit would close the user's PowerShell window
    Write-Host "Error: $text" -ForegroundColor Red
    throw "MsgViewer was not installed."
}

if ($Uninstall) {
    Say "Removing MsgViewer..."
    Remove-Item -Recurse -Force $Root -ErrorAction SilentlyContinue
    Remove-Item -Force $StartMenuLink, $DesktopLink -ErrorAction SilentlyContinue
    Say "MsgViewer removed. Your settings, notes and tags are still in $env:APPDATA\MsgViewer."
    return
}

# ---------------------------------------------------------------- 1. Python
Say "[1/5] Looking for Python 3.8 or newer..."
function Find-Python {
    # The "python.exe" in WindowsApps only opens the Microsoft Store, so test that it really runs
    $tries = @(@("py", "-3"), @("python"), @("python3"))
    foreach ($t in $tries) {
        $exe = $t[0]
        $rest = @($t | Select-Object -Skip 1)
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        try {
            $path = & $exe @rest -c "import sys; print(sys.executable if sys.version_info >= (3, 8) else '')" 2>$null
            if ($LASTEXITCODE -eq 0 -and $path -and (Test-Path $path.Trim())) { return $path.Trim() }
        } catch { }
    }
    # Installed for this user by winget/python.org but not on PATH yet
    $found = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue |
             Sort-Object FullName -Descending | Select-Object -First 1
    if ($found) { return $found.FullName }
    return $null
}

$Python = Find-Python
if (-not $Python) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Say "Python isn't installed. Installing Python 3.12 for your user account with winget..."
        winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
        $Python = Find-Python
    }
    if (-not $Python) {
        Start-Process "https://www.python.org/downloads/windows/"
        Fail "Please install Python from python.org (tick 'Add python.exe to PATH'), then run this again."
    }
}
Write-Host "Using $Python"

# ---------------------------------------------------------------- 2. Get MsgViewer
Say "[2/5] Getting MsgViewer..."
$Tmp = Join-Path ([IO.Path]::GetTempPath()) ("msgviewer-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory $Tmp | Out-Null
try {
    $Src = $null
    $Here = $null
    $Local = $false   # true = installing the files next to this script (e.g. put over an old version)
    if ($PSScriptRoot) { $Here = $PSScriptRoot }
    if (-not $Version -and $Here -and (Test-Path (Join-Path $Here "msgviewer\msgviewer.py")) -and ($Here -ne $App)) {
        $Src = $Here
        $Local = $true
        Write-Host "Using the MsgViewer files next to this script ($Src)."
    } else {
        if (-not $Version) {
            try {
                $Version = (Invoke-RestMethod "https://api.github.com/repos/$Repo/releases/latest").tag_name
            } catch { Fail "couldn't reach GitHub to find the latest version. Check your internet connection." }
        }
        Write-Host "Downloading MsgViewer $Version..."
        $zip = Join-Path $Tmp "msgviewer.zip"
        try {
            Invoke-WebRequest "https://github.com/$Repo/archive/refs/tags/$Version.zip" -OutFile $zip -UseBasicParsing
        } catch { Fail "couldn't download MsgViewer $Version." }
        Expand-Archive $zip -DestinationPath (Join-Path $Tmp "src")
        $Src = (Get-ChildItem (Join-Path $Tmp "src") -Directory | Select-Object -First 1).FullName
    }
    if (-not (Test-Path (Join-Path $Src "msgviewer\msgviewer.py"))) { Fail "the download doesn't look like MsgViewer." }
    $NewVersion = (Select-String -Path (Join-Path $Src "msgviewer\msgviewer.py") -Pattern '^APP_VERSION = "(.*)"' |
                   Select-Object -First 1).Matches[0].Groups[1].Value

    # ------------------------------------------------------------ 3. Its own Python with PyQt5
    Say "[3/5] Setting up MsgViewer's Python (PyQt5)..."
    New-Item -ItemType Directory -Force $Root | Out-Null
    $VenvPy = Join-Path $Venv "Scripts\python.exe"
    if (-not (Test-Path $VenvPy)) {
        & $Python -m venv $Venv
        if ($LASTEXITCODE -ne 0) { Fail "couldn't make a Python environment in $Venv." }
    }
    & $VenvPy -m pip install --disable-pip-version-check -q --upgrade pip | Out-Null
    $req = Join-Path $Src "requirements.txt"
    if (Test-Path $req) { & $VenvPy -m pip install --disable-pip-version-check -q -r $req }
    else { & $VenvPy -m pip install --disable-pip-version-check -q PyQt5 }
    if ($LASTEXITCODE -ne 0) { Fail "couldn't install PyQt5." }

    # ------------------------------------------------------------ 4. Install it
    $OldVersion = ""
    $oldMain = Join-Path $App "msgviewer\msgviewer.py"
    if (Test-Path $oldMain) {
        $m = Select-String -Path $oldMain -Pattern '^APP_VERSION = "(.*)"' | Select-Object -First 1
        if ($m) { $OldVersion = $m.Matches[0].Groups[1].Value }
    }
    Say "[4/5] Installing MsgViewer $NewVersion into $App..."
    $New = Join-Path $Root "app.new"
    $Old = Join-Path $Root "app.old"
    Remove-Item -Recurse -Force $New, $Old -ErrorAction SilentlyContinue
    New-Item -ItemType Directory $New | Out-Null
    # Only the program (not git folders, local helpers or the user's own files)
    robocopy $Src $New /E /NFL /NDL /NJH /NJS /NP `
        /XD .git __pycache__ venv MyNotesAnnotations Saved_HTML manual-source `
        /XF temp_form.html install-mint22 run_msgviewer.sh | Out-Null
    if ($LASTEXITCODE -ge 8) { Fail "couldn't copy MsgViewer into $New." }
    Set-Content -Path (Join-Path $New $Marker) -Value $NewVersion

    if (Test-Path $App) {
        # 4.0.x kept notes in the program folder: keep them until the new version moves them
        foreach ($d in "MyNotesAnnotations", "Saved_HTML") {
            $p = Join-Path $App "msgviewer\$d"
            if (Test-Path $p) { Copy-Item $p (Join-Path $New "msgviewer") -Recurse -Force }
        }
        try { Rename-Item $App $Old }
        catch { Fail "MsgViewer is still running. Close it and run this again." }
    }
    Rename-Item $New $App
    Remove-Item -Recurse -Force $Old -ErrorAction SilentlyContinue

    # Put over an old version's folder? Bring its notes, tags and saved HTML pages across
    # to the settings folder (%APPDATA%\MsgViewer), where updates can't touch them.
    if ($Local) {
        Write-Host "Looking for notes, tags and saved HTML pages in $Src..."
        & $VenvPy (Join-Path $App "msgviewer\msgviewer.py") --move-data-from (Join-Path $Src "msgviewer") $Src
        if ($LASTEXITCODE -ne 0) {
            Warn "Couldn't check $Src for notes. They are still there; MsgViewer looks again when it starts."
        }
    }

    # ------------------------------------------------------------ 5. Shortcuts
    Say "[5/5] Adding Start menu and desktop shortcuts..."
    $shell = New-Object -ComObject WScript.Shell
    function Make-Link($path) {
        $lnk = $shell.CreateShortcut($path)
        $lnk.TargetPath = Join-Path $Venv "Scripts\pythonw.exe"
        $lnk.Arguments = '"' + (Join-Path $App "msgviewer\msgviewer.py") + '"'
        $lnk.WorkingDirectory = $Root
        $lnk.IconLocation = (Join-Path $App "msgviewer\app_icon.ico") + ",0"
        $lnk.Description = "MsgViewer - radio message viewer"
        $lnk.Save()
    }
    Make-Link $StartMenuLink
    # The desktop shortcut is made on the first install only, so deleting it sticks
    if (-not $OldVersion -or (Test-Path $DesktopLink)) { Make-Link $DesktopLink }

    # ------------------------------------------------------------ GnuPG (optional)
    $gpg = Get-Command gpg -ErrorAction SilentlyContinue
    if (-not $gpg) { $gpg = Test-Path "${env:ProgramFiles(x86)}\GnuPG\bin\gpg.exe" }
    if (-not $gpg -and (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host ""
        Warn "GnuPG (Gpg4win) isn't installed. MsgViewer needs it only to check and make PGP signatures."
        $answer = Read-Host "Install Gpg4win now? [y/N]"
        if ($answer -match '^[Yy]') {
            winget install -e --id GnuPG.Gpg4win --accept-package-agreements --accept-source-agreements
        }
    }

    Write-Host ""
    if ($OldVersion -and $OldVersion -ne $NewVersion) { Say "MsgViewer updated from $OldVersion to $NewVersion." }
    elseif ($OldVersion) { Say "MsgViewer $NewVersion reinstalled." }
    else { Say "MsgViewer $NewVersion installed." }
    Write-Host "Start it from the Start menu or the desktop shortcut."
    Write-Host "Later updates: Settings > Update in the sidebar in MsgViewer, or run this installer again."
    if ($Local) {
        Write-Host ""
        Write-Host "The folder you ran this from ($Src) is no longer used:"
        Write-Host "start MsgViewer from the Start menu or desktop shortcut. Once you're happy, you can"
        Write-Host "delete that folder (your notes and tags are now in $env:APPDATA\MsgViewer)."
    }
} finally {
    Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
}
