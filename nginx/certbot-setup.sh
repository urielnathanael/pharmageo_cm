#!/bin/bash
# ============================================================
# PharmaGeo CM — Setup certificat SSL Let's Encrypt
# Fichier    : nginx/certbot-setup.sh
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Usage      : sudo bash nginx/certbot-setup.sh
# ============================================================
set -euo pipefail

DOMAIN="pharmageo.cm"
EMAIL="${LETSENCRYPT_EMAIL:-admin@pharmageo.cm}"

echo "=================================================="
echo "  PharmaGeo CM — Certificat SSL Let's Encrypt"
echo "  Domaine : $DOMAIN"
echo "  Email   : $EMAIL"
echo "=================================================="

# Vérifier certbot
if ! command -v certbot &>/dev/null; then
    echo "Installation de certbot..."
    apt-get update -qq
    apt-get install -y certbot python3-certbot-nginx
fi

mkdir -p nginx/certbot/www nginx/ssl

# Obtenir le certificat
certbot certonly \
    --webroot \
    -w /var/www/certbot \
    -d "$DOMAIN" \
    -d "www.$DOMAIN" \
    --email "$EMAIL" \
    --agree-tos \
    --non-interactive \
    --keep-until-expiring

# Copier vers le dossier SSL Nginx
cp -rL /etc/letsencrypt/live/"$DOMAIN" nginx/ssl/live/"$DOMAIN"
echo "Certificat installé dans nginx/ssl/live/$DOMAIN"

# Configurer le renouvellement automatique
CRON_RENEW="0 0 1 * * certbot renew --quiet && docker-compose -f $(pwd)/docker-compose.yml exec nginx nginx -s reload"
(crontab -l 2>/dev/null | grep -v "certbot renew"; echo "$CRON_RENEW") | crontab -
echo "Renouvellement automatique configuré (1er du mois à 00h00)."

echo ""
echo "✅ SSL configuré pour $DOMAIN"
