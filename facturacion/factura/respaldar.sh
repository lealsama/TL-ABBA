#!/usr/bin/env bash
# Respaldo completo: bases de datos + archivos (logos, PDFs, fotos) + configuración.
# Uso:  sudo bash respaldar.sh
# Programar cada noche a las 2:00 (crontab -e como root):
#   0 2 * * * cd /opt/kit-facturacion && bash respaldar.sh >> /var/log/respaldo-facturacion.log 2>&1
# Borra solo respaldos de ESTE kit con más de RESPALDO_DIAS días.
set -euo pipefail

source "$(dirname "$0")/scripts/comun.sh"
cd "$KIT_DIR"
[ -f "$ENV_FILE" ] || fallar "No existe .env. Primero ejecute instalar.sh."

BASE="$(leer_var RESPALDO_CARPETA)"; BASE="${BASE:-/opt/respaldos-facturacion}"
DIAS="$(leer_var RESPALDO_DIAS)"; DIAS="${DIAS:-14}"
FECHA="$(date +%Y-%m-%d_%H%M)"
DESTINO="$BASE/respaldo_$FECHA"
mkdir -p "$DESTINO"
chmod 700 "$BASE" "$DESTINO"

echo ">> [$FECHA] Volcando base de Invoice Ninja..."
dc exec -T in_mysql sh -c 'exec mysqldump --single-transaction --routines --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  | gzip > "$DESTINO/invoiceninja.sql.gz"

echo ">> Volcando base de OSPOS..."
dc exec -T ospos_db sh -c 'D=$(command -v mariadb-dump || command -v mysqldump); exec "$D" --single-transaction --routines -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  | gzip > "$DESTINO/ospos.sql.gz"

# Volúmenes con archivos subidos (el nombre real lleva el prefijo del proyecto "kitfacturacion_").
for vol in in_storage ospos_uploads; do
  echo ">> Copiando volumen $vol..."
  docker run --rm -v "kitfacturacion_${vol}:/datos:ro" -v "$DESTINO:/respaldo" alpine \
    tar czf "/respaldo/${vol}.tar.gz" -C /datos .
done

echo ">> Copiando configuración (.env y claves de OSPOS)..."
tar czf "$DESTINO/config.tar.gz" .env invoiceninja.env docker-config
chmod 600 "$DESTINO"/*

# Revisión mínima: ningún archivo vacío.
for f in "$DESTINO"/*.gz; do
  [ -s "$f" ] || fallar "Respaldo vacío: $f"
done

echo ">> Borrando respaldos con más de $DIAS días..."
find "$BASE" -maxdepth 1 -type d -name 'respaldo_*' -mtime "+$DIAS" -exec rm -rf {} +

echo ">> Listo: $DESTINO"
echo "   IMPORTANTE: copie esta carpeta FUERA del VPS (otra nube o disco)."
