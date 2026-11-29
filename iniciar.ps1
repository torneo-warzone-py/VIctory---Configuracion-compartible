param(
    [ValidateSet('plan','prepare','play')][string]$Accion = 'plan',
    [ValidateSet('nativo','dlss-quality','dlss-quality-fg2','todo-experimental')][string]$Perfil,
    [string]$VictoryExe, [string]$GameExe, [string]$GameDir,
    [string]$StreamlineDir, [string]$StateRoot,
    [string]$Config, [string]$Python = 'python', [switch]$RTExperimental
)
$ErrorActionPreference = 'Stop'
$arguments = @('-B', (Join-Path $PSScriptRoot 'base10.py'), '--action', $Accion)
$pairs = @{
    '--preset'=$Perfil; '--victory-exe'=$VictoryExe; '--game-exe'=$GameExe;
    '--game-dir'=$GameDir; '--streamline-dir'=$StreamlineDir;
    '--state-root'=$StateRoot; '--config'=$Config
}
foreach ($key in $pairs.Keys) { if ($pairs[$key]) { $arguments += @($key, $pairs[$key]) } }
if ($RTExperimental) { $arguments += '--rt-experimental' }
# Argument array; no Invoke-Expression, shell string, download or execution-policy change.
& $Python @arguments
exit $LASTEXITCODE
