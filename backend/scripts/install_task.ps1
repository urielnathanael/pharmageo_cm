# ============================================================
# PharmaGeo CM — Installation rapide de la tâche planifiée
# Fichier    : backend/scripts/install_task.ps1
# Usage      : Clic droit → "Exécuter avec PowerShell"
#              (doit être lancé en Administrateur)
# ============================================================

# Auto-élévation si pas admin
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "Relancement en administrateur..." -ForegroundColor Yellow
    Start-Process powershell.exe "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

$SCRIPT_DIR    = Split-Path -Parent $MyInvocation.MyCommand.Path
$CLEANUP_PS1   = Join-Path $SCRIPT_DIR "cleanup.ps1"

if (-not (Test-Path $CLEANUP_PS1)) {
    Write-Host "[ERREUR] cleanup.ps1 introuvable : $CLEANUP_PS1" -ForegroundColor Red
    Read-Host "Appuie sur Entrée pour quitter"
    exit 1
}

Write-Host ""
Write-Host "  PharmaGeo CM — Installation tâche planifiée" -ForegroundColor Cyan
Write-Host "  ============================================" -ForegroundColor Cyan
Write-Host ""

& $CLEANUP_PS1 -Install

Write-Host ""
Write-Host "  Installation terminée." -ForegroundColor Green
Write-Host "  Le cleanup tournera automatiquement chaque nuit à 3h00." -ForegroundColor Green
Write-Host ""
Write-Host "  Commandes utiles :" -ForegroundColor Cyan
Write-Host "    Voir l'état    :  .\cleanup.ps1 -Status"
Write-Host "    Tester maint.  :  Start-ScheduledTask -TaskName 'PharmaGeo-Cleanup'"
Write-Host "    Désinstaller   :  .\cleanup.ps1 -Uninstall  (en admin)"
Write-Host ""
Read-Host "Appuie sur Entrée pour fermer"
