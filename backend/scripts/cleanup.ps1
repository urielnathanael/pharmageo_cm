param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Status
)

$TASK_NAME     = "PharmaGeo-Cleanup"
$TASK_DESCR    = "PharmaGeo CM - Nettoyage quotidien base de donnees"
$SCRIPT_DIR    = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_DIR   = Split-Path -Parent $SCRIPT_DIR
$LOG_DIR       = Join-Path $PROJECT_DIR "logs"
$PYTHON_SCRIPT = Join-Path $SCRIPT_DIR "cleanup.py"
$LOG_FILE      = Join-Path $LOG_DIR "cleanup_windows_$(Get-Date -Format 'yyyy-MM-dd').log"

function Write-Ok($msg)   { Write-Host "[OK]     $msg" -ForegroundColor Green  }
function Write-Info($msg) { Write-Host "[INFO]   $msg" -ForegroundColor Cyan   }
function Write-Warn($msg) { Write-Host "[WARN]   $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "[ERREUR] $msg" -ForegroundColor Red    }

function Write-Log($level, $msg) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "$ts | $level | $msg"
    if (-not (Test-Path $LOG_DIR)) { New-Item -ItemType Directory -Path $LOG_DIR -Force | Out-Null }
    Add-Content -Path $LOG_FILE -Value $line -Encoding UTF8
    switch ($level) {
        "OK"    { Write-Ok   $msg }
        "INFO"  { Write-Info $msg }
        "WARN"  { Write-Warn $msg }
        "ERROR" { Write-Err  $msg }
    }
}

function Get-PythonExe {
    foreach ($candidate in @("python", "python3", "py")) {
        try {
            $ver = & $candidate --version 2>&1
            if ($ver -match "Python 3") { return $candidate }
        } catch { }
    }
    return $null
}

function Test-Admin {
    return ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if ($Install) {
    Write-Info "Installation de la tache planifiee '$TASK_NAME'..."

    if (-not (Test-Admin)) {
        Write-Err "Droits administrateur requis."
        Write-Err "Clic droit sur PowerShell -> Executer en tant qu'administrateur"
        exit 1
    }

    $pythonExe = Get-PythonExe
    if (-not $pythonExe) {
        Write-Err "Python 3 introuvable dans le PATH."
        exit 1
    }
    Write-Ok "Python detecte : $pythonExe"

    if (-not (Test-Path $PYTHON_SCRIPT)) {
        Write-Err "cleanup.py introuvable : $PYTHON_SCRIPT"
        exit 1
    }

    $existing = Get-ScheduledTask -TaskName $TASK_NAME -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $TASK_NAME -Confirm:$false
        Write-Info "Ancienne tache supprimee."
    }

    $psExe  = (Get-Command "powershell.exe").Source
    $action = New-ScheduledTaskAction `
        -Execute $psExe `
        -Argument "-NonInteractive -NoProfile -ExecutionPolicy Bypass -File `"$($MyInvocation.MyCommand.Path)`"" `
        -WorkingDirectory $PROJECT_DIR

    $trigger  = New-ScheduledTaskTrigger -Daily -At "03:00"
    $settings = New-ScheduledTaskSettingsSet `
        -ExecutionTimeLimit (New-TimeSpan -Hours 1) `
        -StartWhenAvailable `
        -MultipleInstances IgnoreNew

    $principal = New-ScheduledTaskPrincipal `
        -UserId $env:USERNAME `
        -LogonType S4U `
        -RunLevel Highest

    Register-ScheduledTask `
        -TaskName    $TASK_NAME `
        -Description $TASK_DESCR `
        -Action      $action `
        -Trigger     $trigger `
        -Settings    $settings `
        -Principal   $principal `
        -Force | Out-Null

    Write-Ok "Tache '$TASK_NAME' installee - execution quotidienne a 3h00."
    Write-Info "Pour tester : Start-ScheduledTask -TaskName '$TASK_NAME'"
    exit 0
}

if ($Uninstall) {
    if (-not (Test-Admin)) { Write-Err "Droits administrateur requis."; exit 1 }

    $existing = Get-ScheduledTask -TaskName $TASK_NAME -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $TASK_NAME -Confirm:$false
        Write-Ok "Tache '$TASK_NAME' supprimee."
    } else {
        Write-Warn "Tache '$TASK_NAME' introuvable."
    }
    exit 0
}

if ($Status) {
    $task = Get-ScheduledTask -TaskName $TASK_NAME -ErrorAction SilentlyContinue
    if (-not $task) {
        Write-Warn "Tache '$TASK_NAME' non installee."
        Write-Info "Lance : .\cleanup.ps1 -Install  (en administrateur)"
        exit 1
    }
    $info = Get-ScheduledTaskInfo -TaskName $TASK_NAME
    Write-Info "Tache          : $($task.TaskName)"
    Write-Info "Etat           : $($task.State)"
    Write-Info "Derniere exec  : $($info.LastRunTime)"
    Write-Info "Resultat       : $($info.LastTaskResult)  (0 = succes)"
    Write-Info "Prochaine exec : $($info.NextRunTime)"
    exit 0
}

Write-Log "INFO" "========================================"
Write-Log "INFO" "PharmaGeo CM - Cleanup quotidien Windows"
Write-Log "INFO" "Demarrage : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Log "INFO" "========================================"

$pythonExe = Get-PythonExe
if (-not $pythonExe) {
    Write-Log "ERROR" "Python 3 introuvable dans le PATH. Abandon."
    exit 1
}
Write-Log "INFO" "Python : $pythonExe"

if (-not (Test-Path $PYTHON_SCRIPT)) {
    Write-Log "ERROR" "cleanup.py introuvable : $PYTHON_SCRIPT"
    exit 1
}

$envFile = Join-Path $PROJECT_DIR ".env"
if (-not (Test-Path $envFile)) {
    Write-Log "ERROR" ".env introuvable : $envFile"
    Write-Log "ERROR" "Copie .env.example en .env et configure DATABASE_URL."
    exit 1
}
Write-Log "INFO" ".env detecte."

$venvActivate = Join-Path $PROJECT_DIR "venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    Write-Log "INFO" "Activation du venv..."
    try { & $venvActivate; Write-Log "OK" "Venv active." }
    catch { Write-Log "WARN" "Impossible d'activer le venv - Python systeme utilise." }
} else {
    Write-Log "INFO" "Pas de venv - Python systeme utilise."
}

Write-Log "INFO" "Lancement de cleanup.py..."
$startTime = Get-Date

try {
    $output   = & $pythonExe $PYTHON_SCRIPT 2>&1
    $exitCode = $LASTEXITCODE
} catch {
    Write-Log "ERROR" "Impossible de lancer Python : $_"
    exit 1
}

$duration = [math]::Round(((Get-Date) - $startTime).TotalSeconds, 1)

foreach ($line in $output) {
    $s = "$line"
    if     ($s -match "ERROR|Exception|Erreur") { Write-Log "ERROR" $s }
    elseif ($s -match "WARNING|WARN")            { Write-Log "WARN"  $s }
    else                                         { Write-Log "INFO"  $s }
}

Write-Log "INFO" "========================================"
if ($exitCode -eq 0) {
    Write-Log "OK"    "Cleanup termine avec succes en ${duration}s."
} else {
    Write-Log "ERROR" "Cleanup echoue (code $exitCode) apres ${duration}s."
    Write-Log "ERROR" "Consulte le log : $LOG_FILE"
}
Write-Log "INFO" "========================================"

$cutoff  = (Get-Date).AddDays(-30)
$oldLogs = Get-ChildItem -Path $LOG_DIR -Filter "cleanup_windows_*.log" -ErrorAction SilentlyContinue |
           Where-Object { $_.LastWriteTime -lt $cutoff }
if ($oldLogs) {
    $oldLogs | Remove-Item -Force -ErrorAction SilentlyContinue
    Write-Log "INFO" "$($oldLogs.Count) ancien(s) log(s) supprimes (> 30j)."
}

exit $exitCode