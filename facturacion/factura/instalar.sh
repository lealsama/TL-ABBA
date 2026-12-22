#!/usr/bin/env bash
# Instala el kit de facturación en un VPS Ubuntu (22.04 o 24.04).
# Uso:  sudo bash instalar.sh
# Qué hace:
#   1. Instala Docker (repositorio oficial de Docker) si no está.
#   2. Crea .env con claves al azar (si no existe) y pregunta los datos básicos.
#   3. Prepara archivos de Invoice Ninja y OSPOS.
#   4. Descarga las imágenes y levanta todo.
set -euo pipefail

source "$(dirname "$0")/scripts/comun.sh"
cd "$KIT_DIR"

[ "$(id -u)" -eq 0 ] || fallar "Ejecute con sudo: sudo bash instalar.sh"
grep -qi ubuntu /etc/os-release || echo "AVISO: este script está probado para Ubuntu."

# ---------- 1. Docker ----------
if ! command -v docker >/dev/null 2>&1; then
  echo ">> Instalando Docker (repositorio oficial)..."
  apt-get update
  apt-get install -y ca-certificates curl openssl
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  systemctl enable --now docker
fi
docker compose version >/dev/null 2>&1 || fallar "Falta 'docker compose'. Instale docker-compose-plugin."
command -v openssl >/dev/null 2>&1 || apt-get install -y openssl

# ---------- 2. .env ----------
if [ ! -f "$ENV_FILE" ]; then
  echo ">> Creando .env con claves nuevas..."
  cp .env.example "$ENV_FILE"
  chmod 600 "$ENV_FILE"

  for clave in IN_ADMIN_CLAVE IN_DB_CLAVE IN_DB_CLAVE_ROOT OSPOS_DB_CLAVE OSPOS_DB_CLAVE_ROOT OSPOS_THROTTLE_KEY; do
    poner_var "$clave" "$(clave_azar 24)"
  done
  # Clave de cifrado de OSPOS: 32 bytes en hexadecimal (como indica su INSTALL.md).
  poner_var OSPOS_ENCRYPTION_KEY "$(openssl rand -hex 32)"
  # APP_KEY de Laravel/Invoice Ninja: "base64:" + 32 bytes al azar.
  # Es el mismo formato que da "php artisan key:generate --show".
  poner_var IN_APP_KEY "base64:$(openssl rand -base64 32)"

  read -r -p "Nombre comercial de la empresa: " v; [ -n "$v" ] && poner_var EMPRESA_NOMBRE "$v"
  read -r -p "Correo del administrador (para entrar a Invoice Ninja): " v; [ -n "$v" ] && poner_var IN_ADMIN_CORREO "$v" && poner_var EMPRESA_CORREO "$v" && poner_var CORREO_TLS "$v"
  read -r -p "¿Usar HTTPS con dominio propio? (si/no) [no]: " v
  if [ "${v:-no}" = "si" ]; then
    poner_var USAR_HTTPS si
    read -r -p "Dominio para facturas (ej. facturas.empresa.com): " df
    read -r -p "Dominio para caja (ej. caja.empresa.com): " dcj
    poner_var DOMINIO_FACTURAS "$df"
    poner_var DOMINIO_CAJA "$dcj"
    poner_var IN_URL "https://$df"
    poner_var IN_REQUIRE_HTTPS true
    poner_var OSPOS_HOSTS_PERMITIDOS "$dcj"
    poner_var OSPOS_FORZAR_HTTPS true
    poner_var PUERTO_IP 127.0.0.1
  else
    ip="$(hostname -I | awk '{print $1}')"
    poner_var IN_URL "http://$ip:$(leer_var PUERTO_FACTURAS)"
    poner_var OSPOS_HOSTS_PERMITIDOS "$ip"
  fi
else
  echo ">> Ya existe .env: se usa tal cual (no se cambian claves)."
fi

grep -q "CAMBIAR_LO_GENERA_INSTALAR" "$ENV_FILE" && fallar "Quedan valores CAMBIAR_LO_GENERA_INSTALAR en .env."

# ---------- 3. Archivos de cada programa ----------
# Invoice Ninja lee sus variables con los nombres oficiales (ver invoiceninja/dockerfiles, debian/.env).
echo ">> Escribiendo invoiceninja.env..."
umask 077
cat > invoiceninja.env <<EOF
APP_URL=$(leer_var IN_URL)
APP_KEY=$(leer_var IN_APP_KEY)
APP_ENV=production
APP_DEBUG=false
REQUIRE_HTTPS=$(leer_var IN_REQUIRE_HTTPS)
PHANTOMJS_PDF_GENERATION=false
PDF_GENERATOR=snappdf
TRUSTED_PROXIES='*'

CACHE_DRIVER=redis
QUEUE_CONNECTION=redis
SESSION_DRIVER=redis
REDIS_HOST=in_redis
REDIS_PASSWORD=null
REDIS_PORT=6379

FILESYSTEM_DISK=debian_docker

DB_HOST=in_mysql
DB_PORT=3306
DB_DATABASE=$(leer_var IN_DB_NOMBRE)
DB_USERNAME=$(leer_var IN_DB_USUARIO)
DB_PASSWORD=$(leer_var IN_DB_CLAVE)
DB_CONNECTION=mysql

IN_USER_EMAIL=$(leer_var IN_ADMIN_CORREO)
IN_PASSWORD=$(leer_var IN_ADMIN_CLAVE)

MAIL_MAILER=$(leer_var IN_MAIL_MAILER)
MAIL_HOST=$(leer_var IN_MAIL_HOST)
MAIL_PORT=$(leer_var IN_MAIL_PORT)
MAIL_USERNAME=$(leer_var IN_MAIL_USERNAME)
MAIL_PASSWORD=$(leer_var IN_MAIL_PASSWORD)
MAIL_ENCRYPTION=$(leer_var IN_MAIL_ENCRYPTION)
MAIL_FROM_ADDRESS='$(leer_var EMPRESA_CORREO)'
MAIL_FROM_NAME='$(leer_var EMPRESA_NOMBRE)'

IS_DOCKER=true
SCOUT_DRIVER=null
EOF

# OSPOS: claves en docker-config/.env (método manual de su docs/INSTALL.md).
echo ">> Escribiendo docker-config/.env de OSPOS..."
mkdir -p docker-config
chmod 711 docker-config
if [ ! -f docker-config/.env ]; then
  printf 'encryption.key=%s\nthrottle.key=%s\n' \
    "$(leer_var OSPOS_ENCRYPTION_KEY)" "$(leer_var OSPOS_THROTTLE_KEY)" > docker-config/.env
fi
chgrp 33 docker-config/.env   # 33 = www-data dentro del contenedor
chmod 640 docker-config/.env
umask 022

# ---------- 4. Levantar ----------
echo ">> Descargando imágenes (tarda unos minutos)..."
dc pull
dc up -d

echo
echo "=========================================================="
echo " Listo. Espere 2-3 minutos la primera vez."
if [ "$(leer_var USAR_HTTPS)" = "si" ]; then
  echo " Facturas: https://$(leer_var DOMINIO_FACTURAS)"
  echo " Caja:     https://$(leer_var DOMINIO_CAJA)"
else
  echo " Facturas: $(leer_var IN_URL)"
  echo " Caja:     http://$(leer_var OSPOS_HOSTS_PERMITIDOS):$(leer_var PUERTO_CAJA)"
fi
echo " Usuario Invoice Ninja: $(leer_var IN_ADMIN_CORREO)"
echo " Su clave está en .env (IN_ADMIN_CLAVE). Cámbiela al entrar."
echo " OSPOS: usuario admin / clave pointofsale -> CÁMBIELA YA."
echo " Luego siga CONFIGURAR.md y programe respaldar.sh (ver README.md)."
echo "=========================================================="
