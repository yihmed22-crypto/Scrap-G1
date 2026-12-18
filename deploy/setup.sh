#!/usr/bin/env bash
# One-shot setup for Ubuntu/Debian. Usage:  sudo bash deploy/setup.sh example.com you@email.com ["admin password"]
# Admin sign-in after setup: username admin / the 3rd argument, or a random password printed at the end if omitted.
set -euo pipefail
DOMAIN="${1:?usage: setup.sh <domain> <email>}"; EMAIL="${2:?usage: setup.sh <domain> <email>}"
ADMIN_PW="${3:-}"
[ -n "$ADMIN_PW" ] || ADMIN_PW="$(python3 -c 'import secrets;print(secrets.token_urlsafe(12))')"
APP=/opt/scrap; DATA=/var/lib/scrap

apt-get update
apt-get install -y nginx certbot python3-certbot-nginx python3-venv rsync

id scrap >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin scrap
mkdir -p "$APP" "$DATA/uploads"
rsync -a --delete --exclude data --exclude venv --exclude __pycache__ --exclude .git ./ "$APP/"
python3 -m venv "$APP/venv"; "$APP/venv/bin/pip" install -q -r "$APP/requirements.txt"
chown -R scrap:scrap "$DATA"; chmod 755 "$APP"
chmod -R a+rX "$APP/public"; chmod 755 "$DATA" "$DATA/uploads"   # nginx serves these directly

if [ ! -f /etc/scrap.env ]; then
  sed -e "s#https://example.com#https://$DOMAIN#" -e '/^SCRAP_ADMIN_PASSWORD=/d' "$APP/.env.example" > /etc/scrap.env
  printf 'SCRAP_ADMIN_PASSWORD="%s"\n' "$ADMIN_PW" >> /etc/scrap.env
  chmod 600 /etc/scrap.env
  echo ">>> Admin login:  admin / $ADMIN_PW   (change it from the admin panel > My account)"
fi

cp "$APP/deploy/scrap.service" /etc/systemd/system/scrap.service
systemctl daemon-reload; systemctl enable --now scrap

sed "s/example\.com/$DOMAIN/g" "$APP/deploy/nginx.conf" > /etc/nginx/sites-available/scrap
# first get a certificate with a temporary HTTP-only site, then enable the full config
cat > /etc/nginx/sites-enabled/scrap <<EOT
server { listen 80; server_name $DOMAIN www.$DOMAIN; location /.well-known/acme-challenge/ { root /var/www/html; } location / { return 200 'ok'; } }
EOT
rm -f /etc/nginx/sites-enabled/default; nginx -t && systemctl reload nginx
certbot certonly --webroot -w /var/www/html -d "$DOMAIN" -d "www.$DOMAIN" -m "$EMAIL" --agree-tos -n
ln -sf /etc/nginx/sites-available/scrap /etc/nginx/sites-enabled/scrap
nginx -t && systemctl reload nginx
echo "Done. Open https://$DOMAIN  and  https://$DOMAIN/admin   (admin / $ADMIN_PW)"
