param([switch]$Installer, [string]$InnoCompiler)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Create .venv and install requirements-build.txt first." }
& $python -m unittest -v
if ($LASTEXITCODE -ne 0) { throw "Tests failed." }
& $python -m PyInstaller --noconfirm --clean --onefile --windowed --name SuperCC --add-data "DOCS.md;." launch.pyw
if ($LASTEXITCODE -ne 0) { throw "Portable build failed." }
if ($Installer) {
    $compiler = @(
        $InnoCompiler,
        (Join-Path $HOME "AppData\Local\Programs\Inno Setup 6\ISCC.exe"),
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (!$compiler) { throw "Inno Setup 6 compiler was not found." }
    & $compiler "installer\SuperCC.iss"
    if ($LASTEXITCODE -ne 0) { throw "Installer build failed." }
}
