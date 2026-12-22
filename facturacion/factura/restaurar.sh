#!/usr/bin/env bash
# Restaura un respaldo hecho con respaldar.sh.
# Uso:  sudo bash restaurar.sh /opt/respaldos-facturacion/respaldo_2026-12-21_0200
# CUIDADO: REEMPLAZA los datos actuales por los del respaldo.
# Antes de restaurar, este script hace un respaldo de lo actual (por si acaso).
set -euo pipefail

source "$(dirname "$0")/scripts/comun.sh"
cd "$KIT_DIR"

ORIGEN="${1:-}"
[ -n "$ORIGEN" ] && [ -d "$ORIGEN" ] || fallar "Indique la carpeta del respaldo. Ej: sudo bash restaurar.sh /opt/respaldos-facturacion/respaldo_2026-12-21_0200"
for f in invoiceninja.sql.gz ospos.sql.gz in_storage.tar.gz ospos_uploads.tar.gz; do
  [ -s "$ORIGEN/$f" ] || fallar "Falta $f en $ORIGEN"
done

# En un VPS nuevo: primero recuperar .env y claves, para que las claves coincidan.
if [ ! -f "$ENV_FILE" ] && [ -f "$ORIGEN/config.tar.gz" ]; then
  echo ">> No hay .env: se recupera la configuración del respaldo."
  tar xzf "$ORIGEN/config.tar.gz" -C "$KIT_DIR"
fi
[ -f "$ENV_FILE" ] || fallar "No hay .env ni config.tar.gz en el respaldo."

echo "Se van a REEMPLAZAR las bases y archivos actuales por: $ORIGEN"
read -r -p "Escriba SI para seguir: " ok
[ "$ok" = "SI" ] || { echo "Cancelado."; exit 0; }

# Respaldo de seguridad de lo actual, si el sistema está corriendo.
if dc ps --status running --services 2>/dev/null | grep -q in_mysql; then
  echo ">> Respaldo de seguridad del estado actual..."
  bash "$KIT_DIR/respaldar.sh"
fi

echo ">> Levantando solo las bases de datos..."
dc stop app in_nginx ospos 2>/dev/null || true
dc up -d in_mysql ospos_db in_redis
echo ">> Esperando a las bases (30 s)..."
sleep 30

echo ">> Restaurando base de Invoice Ninja..."
gunzip -c "$ORIGEN/invoiceninja.sql.gz" | dc exec -T in_mysql sh -c 'exec mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'

echo ">> Restaurando base de OSPOS..."
gunzip -c "$ORIGEN/ospos.sql.gz" | dc exec -T ospos_db sh -c 'C=$(command -v mariadb || command -v mysql); exec "$C" -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'

for vol in in_storage ospos_uploads; do
  echo ">> Restaurando volumen $vol..."
  docker volume create "kitfacturacion_${vol}" >/dev/null
  docker run --rm -v "kitfacturacion_${vol}:/datos" -v "$ORIGEN:/respaldo:ro" alpine \
    sh -c "find /datos -mindepth 1 -delete && tar xzf /respaldo/${vol}.tar.gz -C /datos"
done

echo ">> Levantando todo..."
dc up -d
echo ">> Listo. Entre y revise las últimas facturas y ventas."
