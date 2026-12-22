#!/usr/bin/env bash
# Funciones que usan instalar.sh, respaldar.sh y restaurar.sh.
# No se ejecuta solo: los otros scripts lo cargan con "source".

KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$KIT_DIR/.env"

# Lee una variable del .env sin ejecutarlo (los valores pueden tener espacios).
leer_var() {
  local clave="$1"
  grep -E "^${clave}=" "$ENV_FILE" | tail -n1 | cut -d= -f2-
}

# Cambia (o agrega) una variable del .env.
poner_var() {
  local clave="$1" valor="$2" tmp
  tmp="$(mktemp)"
  if grep -qE "^${clave}=" "$ENV_FILE"; then
    awk -v k="$clave" -v v="$valor" 'BEGIN{FS=OFS="="} $1==k {print k "=" v; next} {print}' "$ENV_FILE" > "$tmp"
  else
    cat "$ENV_FILE" > "$tmp"
    printf '%s=%s\n' "$clave" "$valor" >> "$tmp"
  fi
  cat "$tmp" > "$ENV_FILE"
  rm -f "$tmp"
}

# Clave al azar: solo letras y números (seguro para YAML, MySQL y la línea de comandos).
clave_azar() {
  local largo="${1:-24}"
  LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c "$largo"
}

# docker compose con el perfil https si la empresa lo pidió.
dc() {
  if [ "$(leer_var USAR_HTTPS)" = "si" ]; then
    docker compose --project-directory "$KIT_DIR" --profile https "$@"
  else
    docker compose --project-directory "$KIT_DIR" "$@"
  fi
}

fallar() { echo "ERROR: $*" >&2; exit 1; }
