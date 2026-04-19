#!/bin/bash
# ============================================================
# PharmaGeo CM — Configuration des tâches cron
# Fichier    : backend/scripts/cron_setup.sh
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Usage      : sudo bash scripts/cron_setup.sh
# Prérequis  : Python 3.11+, mysqldump installé, .env configuré
# ============================================================

set -euo pipefail

# ── Couleurs ──────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info()    { echo -e "${BLUE}[INFO]${NC}    $1"; }
log_success() { echo -e "${GREEN}[OK]${NC}      $1"; }
log_warning() { echo -e "${YELLOW}[WARN]${NC}    $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC}   $1"; }

# ── Configuration ─────────────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"
LOG_DIR="${BACKEND_DIR}/logs"
CRON_USER="${SUDO_USER:-$(whoami)}"

BACKUP_SCRIPT="${SCRIPT_DIR}/backup.py"
CLEANUP_SCRIPT="${SCRIPT_DIR}/cleanup.py"

echo ""
echo "============================================================"
echo "  PharmaGeo CM — Configuration cron — Nathanael Ketsiam"
echo "============================================================"
echo ""

# ── Vérifications préalables ──────────────────────────────────────────────
log_info "Vérification de l'environnement..."

if [ ! -f "$BACKUP_SCRIPT" ]; then
    log_error "Script backup introuvable : $BACKUP_SCRIPT"
    exit 1
fi

if [ ! -f "$CLEANUP_SCRIPT" ]; then
    log_error "Script cleanup introuvable : $CLEANUP_SCRIPT"
    exit 1
fi

if [ ! -f "${BACKEND_DIR}/.env" ]; then
    log_warning ".env introuvable dans ${BACKEND_DIR} — assurez-vous de le configurer avant d'exécuter les scripts."
fi

if ! command -v "$PYTHON_BIN" &>/dev/null; then
    log_error "Python3 introuvable à $PYTHON_BIN. Exportez PYTHON_BIN=/chemin/vers/python3"
    exit 1
fi

PYTHON_VERSION=$("$PYTHON_BIN" --version 2>&1)
log_info "Python détecté : $PYTHON_VERSION"

if ! command -v mysqldump &>/dev/null; then
    log_warning "mysqldump introuvable — le backup échouera si MySQL n'est pas installé."
fi

# ── Création dossiers ─────────────────────────────────────────────────────
mkdir -p "$LOG_DIR"
mkdir -p "${BACKEND_DIR}/backups"
log_success "Dossiers créés : logs/ et backups/"

# ── Rendre les scripts exécutables ────────────────────────────────────────
chmod +x "$BACKUP_SCRIPT"
chmod +x "$CLEANUP_SCRIPT"
log_success "Scripts rendus exécutables."

# ── Construction des entrées cron ─────────────────────────────────────────
# Backup DB      : tous les jours à 02h00
# Cleanup        : tous les jours à 03h00
# Rotation logs  : chaque dimanche à 04h00 (loguru gère la rotation,
#                  ce job force la compression des anciens fichiers)

CRON_BACKUP="0 2 * * * cd ${BACKEND_DIR} && ${PYTHON_BIN} ${BACKUP_SCRIPT} >> ${LOG_DIR}/cron_backup.log 2>&1"
CRON_CLEANUP="0 3 * * * cd ${BACKEND_DIR} && ${PYTHON_BIN} ${CLEANUP_SCRIPT} >> ${LOG_DIR}/cron_cleanup.log 2>&1"
CRON_LOGSROT="0 4 * * 0 find ${LOG_DIR} -name '*.log' -mtime +7 -exec gzip -f {} \; >> ${LOG_DIR}/cron_logrotate.log 2>&1"

# ── Installation dans crontab ─────────────────────────────────────────────
log_info "Installation des tâches cron pour l'utilisateur : $CRON_USER"

# Sauvegarder crontab actuel
TMPFILE=$(mktemp)
crontab -u "$CRON_USER" -l 2>/dev/null > "$TMPFILE" || true

# Supprimer les anciennes entrées pharmageo (idempotent)
grep -v "pharmageo\|backup\.py\|cleanup\.py\|cron_logrotate" "$TMPFILE" > "${TMPFILE}.clean" || true
mv "${TMPFILE}.clean" "$TMPFILE"

# Ajouter les nouvelles entrées avec commentaire
cat >> "$TMPFILE" << EOF

# ── PharmaGeo CM — Nathanael Ketsiam ─────────────────────────────────────
# Backup base de données — tous les jours à 02h00
${CRON_BACKUP}
# Nettoyage automatique — tous les jours à 03h00
${CRON_CLEANUP}
# Rotation des logs Loguru — chaque dimanche à 04h00
${CRON_LOGSROT}
EOF

# Installer le nouveau crontab
crontab -u "$CRON_USER" "$TMPFILE"
rm -f "$TMPFILE"

log_success "Tâches cron installées avec succès."

# ── Affichage du crontab installé ─────────────────────────────────────────
echo ""
echo "─────────────────────────────────────────────────────────────"
echo "  Tâches cron actives pour l'utilisateur : $CRON_USER"
echo "─────────────────────────────────────────────────────────────"
crontab -u "$CRON_USER" -l | grep -A1 "PharmaGeo"
echo "─────────────────────────────────────────────────────────────"
echo ""

# ── Test optionnel ────────────────────────────────────────────────────────
echo -n "Voulez-vous tester le script de cleanup maintenant ? [o/N] "
read -r REPLY
if [[ "$REPLY" =~ ^[Oo]$ ]]; then
    log_info "Exécution du cleanup en mode test..."
    cd "$BACKEND_DIR"
    "$PYTHON_BIN" "$CLEANUP_SCRIPT" && log_success "Cleanup OK." || log_warning "Cleanup terminé avec avertissements."
fi

echo ""
log_success "Configuration cron PharmaGeo CM terminée."
echo ""
echo "  Prochaines exécutions :"
echo "    02h00 → backup.py  (sauvegarde base de données)"
echo "    03h00 → cleanup.py (purge logs/tokens/stocks périmés)"
echo "    04h00 dim → rotation des fichiers de logs"
echo ""
echo "  Logs consultables dans : $LOG_DIR"
echo ""
