<#
  LEGATIX // Lanzador del Conector de Renderizado Local Aislado (DEP-MKT)
  Usa el entorno Python 3.12 aislado (~/.venvs/legatix-video) y guarda todos los
  temporales/exportados en data\render_queue (nunca toca Legatix pro\Videos).

  Ejemplos:
    .\workers\iniciar_worker_local.ps1 -Once
    .\workers\iniciar_worker_local.ps1 -Url https://oficina-virtual-bu4u.onrender.com -Watch
    .\workers\iniciar_worker_local.ps1 -Url https://oficina-virtual-bu4u.onrender.com -PingOnly
#>
param(
    [string]$Url = "http://localhost:8000",
    [switch]$Once,
    [switch]$Watch,
    [switch]$AllPending,
    [switch]$PingOnly,
    [string]$Pieza = "",
    [string]$WhisperModel = "base",
    [string]$Bgm = "",
    [int]$Interval = 15
)

$RepoDir = Split-Path -Parent $PSScriptRoot
$VenvPy = Join-Path $env:USERPROFILE ".venvs\legatix-video\Scripts\python.exe"
$PythonExe = if (Test-Path $VenvPy) { $VenvPy } else { "python" }
$WorkerScript = Join-Path $RepoDir "workers\video_worker.py"

$ArgsList = @($WorkerScript, "--url", $Url, "--whisper-model", $WhisperModel, "--interval", "$Interval")
if ($Watch) { $ArgsList += "--watch" } elseif ($PingOnly) { $ArgsList += "--ping-only" } else { $ArgsList += "--once" }
if ($AllPending) { $ArgsList += "--all-pending" }
if ($Pieza) { $ArgsList += @("--pieza", $Pieza) }
if ($Bgm) { $ArgsList += @("--bgm", $Bgm) }

Write-Host "Iniciando Worker Local Aislado con: $PythonExe" -ForegroundColor Cyan
& $PythonExe @ArgsList
