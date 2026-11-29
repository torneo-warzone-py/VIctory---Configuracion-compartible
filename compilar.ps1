param(
    [Parameter(Mandatory=$true)][string]$SourceDir,
    [string]$Python = 'python', [string]$RustBinDir,
    [string]$TargetDir
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $SourceDir).Path
$pin = '829188e969ffd2907e5867c5d9aca29bd91cb1b6'
& git -C $source rev-parse HEAD | Out-String -OutVariable gitHead | Out-Null
if ($LASTEXITCODE -ne 0 -or $gitHead.Trim() -ne $pin) { throw 'Use el checkout fijado indicado en README.' }
& $Python -B (Join-Path $PSScriptRoot 'base10.py') --action verify-source --source $source
if ($LASTEXITCODE -ne 0) { throw 'Los 429 archivos no coinciden; no se compila.' }
$savedPath = $env:PATH
$savedVariables = @{}
$names = @('RUSTFLAGS','CARGO_TARGET_DIR','CARGO_BUILD_JOBS','VICTORY_BUILD_NAME','RUSTUP_TOOLCHAIN')
foreach ($item in Get-ChildItem Env:) { if ($item.Name.StartsWith('VICTORY_')) { $names += $item.Name } }
foreach ($name in ($names | Select-Object -Unique)) { $savedVariables[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    foreach ($item in Get-ChildItem Env:) { if ($item.Name.StartsWith('VICTORY_')) { Remove-Item -LiteralPath ('Env:'+$item.Name) } }
    if ($RustBinDir) {
        $rust = (Resolve-Path -LiteralPath $RustBinDir).Path
        if (-not (Test-Path -LiteralPath (Join-Path $rust 'rustc.exe'))) { throw 'RustBinDir no contiene rustc.exe.' }
        $env:PATH = $rust + ';' + $env:PATH
    } else {
        # Inspect installed toolchains before choosing one; never ask rustup to install it.
        $installed = & rustup toolchain list
        if ($LASTEXITCODE -ne 0 -or -not ($installed -match '^1\.98\.1-x86_64-pc-windows-msvc')) {
            throw 'Instale Rust 1.98.1 x64 MSVC manualmente, o indique RustBinDir. No se descarga aquí.'
        }
    }
    $env:RUSTUP_TOOLCHAIN = '1.98.1-x86_64-pc-windows-msvc'
    $version = & rustc --version
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^rustc 1\.98\.1 ') { throw 'Se requiere rustc 1.98.1.' }
    foreach ($tool in @('cl.exe','link.exe','dxc.exe','cargo.exe')) {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
            throw "Falta $tool. Abra una Developer PowerShell x64 con MSVC C++ y Windows SDK."
        }
    }
    $target = if ($TargetDir) { [IO.Path]::GetFullPath($TargetDir) } else { Join-Path $source 'target-base10' }
    $env:CARGO_TARGET_DIR = $target
    $env:CARGO_BUILD_JOBS = '2'
    $env:RUSTFLAGS = '-C target-feature=+crt-static'
    $env:VICTORY_BUILD_NAME = 'v2026.11.29.01 + BASE10-compartida'
    Push-Location -LiteralPath $source
    try {
        & cargo build --frozen --release -p victory --target x86_64-pc-windows-msvc --jobs 2
        if ($LASTEXITCODE -ne 0) { throw 'Build fallido. Si faltan crates, revise el paso manual cargo fetch del README.' }
    } finally { Pop-Location }
    $exe = Join-Path $target 'x86_64-pc-windows-msvc/release/victory.exe'
    & $Python -B (Join-Path $PSScriptRoot 'base10.py') --action receipt --source $source --victory-exe $exe
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo emitir el recibo BASE10.' }
    Write-Host "Compilado: $exe"
    Write-Host 'Conserve victory.exe.base10.json junto al EXE. No se ha iniciado ningún juego.'
} finally {
    $env:PATH = $savedPath
    foreach ($name in $savedVariables.Keys) { [Environment]::SetEnvironmentVariable($name, $savedVariables[$name], 'Process') }
}
