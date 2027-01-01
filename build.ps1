$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Write-Host '== QuickPhrase build ==' -ForegroundColor Cyan

if (-not (Test-Path '.venv')) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3 was not found or the virtual environment could not be created.' }
}

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip.' }
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Could not install Python requirements.' }

if (Test-Path 'build') { Remove-Item 'build' -Recurse -Force }
if (Test-Path 'dist\QuickPhrase') { Remove-Item 'dist\QuickPhrase' -Recurse -Force }

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onedir `
    --name QuickPhrase `
    --icon 'assets\quickphrase.ico' `
    --add-data 'assets\quickphrase.ico;assets' `
    --exclude-module PySide6.QtWebEngine `
    --exclude-module PySide6.QtWebEngineCore `
    --exclude-module PySide6.QtWebEngineWidgets `
    --exclude-module PySide6.QtWebEngineQuick `
    --exclude-module PySide6.QtQuick `
    --exclude-module PySide6.QtQml `
    --exclude-module PySide6.Qt3DCore `
    --exclude-module PySide6.Qt3DRender `
    --exclude-module PySide6.Qt3DAnimation `
    --exclude-module PySide6.Qt3DExtras `
    --exclude-module PySide6.Qt3DInput `
    --exclude-module PySide6.Qt3DLogic `
    --exclude-module PySide6.QtCharts `
    --exclude-module PySide6.QtPdf `
    --exclude-module PySide6.QtPdfWidgets `
    --exclude-module PySide6.QtMultimedia `
    --exclude-module PySide6.QtMultimediaWidgets `
    --exclude-module PySide6.QtSql `
    --exclude-module PySide6.QtDesigner `
    --exclude-module PySide6.QtTest `
    --exclude-module PySide6.QtBluetooth `
    --exclude-module PySide6.QtPositioning `
    --exclude-module PySide6.QtSensors `
    --exclude-module PySide6.QtSerialPort `
    --exclude-module PySide6.QtWebSockets `
    --exclude-module PySide6.QtNfc `
    --exclude-module PySide6.QtPrintSupport `
    --exclude-module PySide6.QtOpenGL `
    --exclude-module PySide6.QtOpenGLWidgets `
    --exclude-module PySide6.QtXml `
    --exclude-module PySide6.QtSvg `
    --exclude-module PySide6.QtSvgWidgets `
    --exclude-module PySide6.QtDataVisualization `
    --exclude-module PySide6.QtGraphs `
    --exclude-module PySide6.QtRemoteObjects `
    --exclude-module PySide6.QtScxml `
    --exclude-module PySide6.QtStateMachine `
    --exclude-module PySide6.QtTextToSpeech `
    --exclude-module PySide6.QtVirtualKeyboard `
    --exclude-module PySide6.QtHttpServer `
    'app.py'
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed to build QuickPhrase.' }

# Find Inno Setup even when it is installed outside the default folder or
# its directory has not been added to PATH.
function Add-CompilerCandidate {
    param([string]$Path)
    if (-not [string]::IsNullOrWhiteSpace($Path)) {
        $expanded = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
        if ([System.IO.Path]::GetFileName($expanded) -ine 'ISCC.exe') {
            $expanded = Join-Path $expanded 'ISCC.exe'
        }
        if (Test-Path -LiteralPath $expanded -PathType Leaf) {
            $script:compilerCandidates.Add((Resolve-Path -LiteralPath $expanded).Path)
        }
    }
}

$compilerCandidates = [System.Collections.Generic.List[string]]::new()

# 1) Explicit override, useful for portable/custom installations.
if ($env:INNO_SETUP_COMPILER) {
    Add-CompilerCandidate $env:INNO_SETUP_COMPILER
}

# 2) PATH lookup.
$pathCommand = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
if ($pathCommand) {
    Add-CompilerCandidate $pathCommand.Source
    if (-not $pathCommand.Source) { Add-CompilerCandidate $pathCommand.Definition }
}

# 3) Common installation folders (including per-user installations).
$baseFolders = @(
    $env:ProgramFiles,
    ${env:ProgramFiles(x86)},
    $env:LOCALAPPDATA,
    $env:SystemDrive
) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Unique

foreach ($base in $baseFolders) {
    foreach ($folderName in @('Inno Setup 6', 'Inno Setup 7', 'Programs\Inno Setup 6', 'Programs\Inno Setup 7')) {
        Add-CompilerCandidate (Join-Path $base $folderName)
    }
}

# 4) Registry uninstall entries. This also discovers custom drive locations.
$uninstallRoots = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'
)
foreach ($root in $uninstallRoots) {
    if (Test-Path $root) {
        foreach ($entry in Get-ChildItem $root -ErrorAction SilentlyContinue) {
            $entryName = [string]$entry.PSChildName
            if ($entryName -like 'Inno Setup*' -or $entryName -match 'Inno.*_is1$') {
                $entryInfo = Get-ItemProperty $entry.PSPath -ErrorAction SilentlyContinue
                if ($entryInfo.InstallLocation) { Add-CompilerCandidate $entryInfo.InstallLocation }
                if ($entryInfo.DisplayIcon) { Add-CompilerCandidate ([string]$entryInfo.DisplayIcon -replace ',\s*\d+\s*$', '') }
            }
        }
    }
}

# 5) App Paths registration, if present.
$appPathKeys = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\ISCC.exe',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\ISCC.exe'
)
foreach ($key in $appPathKeys) {
    if (Test-Path $key) {
        $registeredPath = (Get-Item $key).GetValue('')
        Add-CompilerCandidate ([string]$registeredPath)
    }
}

$iscc = $compilerCandidates | Select-Object -Unique | Select-Object -First 1
if (-not $iscc) {
    Write-Host ''
    Write-Host 'PyInstaller build completed, but ISCC.exe (Inno Setup Compiler) was not found.' -ForegroundColor Yellow
    Write-Host 'The QuickPhrase application is already available in: dist\QuickPhrase\QuickPhrase.exe'
    Write-Host ''
    Write-Host 'If Inno Setup is installed in a custom folder, run this in CMD:'
    Write-Host 'set INNO_SETUP_COMPILER=C:\full\path\to\ISCC.exe'
    Write-Host 'build_quickphrase.bat'
    Write-Host ''
    Write-Host 'You can usually find ISCC.exe inside the Inno Setup installation folder.'
    exit 2
}

Write-Host "Found Inno Setup compiler: $iscc" -ForegroundColor DarkGray
New-Item -ItemType Directory -Force -Path 'dist\installer' | Out-Null
$issFile = Join-Path $PSScriptRoot 'installer\QuickPhrase.iss'
& $iscc $issFile
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed to create the installer.' }
Write-Host ''
Write-Host 'Build complete. Installer: dist\installer\QuickPhrase-Setup.exe' -ForegroundColor Green
