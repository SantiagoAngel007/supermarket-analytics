#!/bin/bash
# Restaura el sistema al estado original (datos de las 4 tiendas base).
# Ejecutar ANTES de la demo para crear el backup, y DESPUÉS si quieres revertir.

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DB="$SCRIPT_DIR/data/supermarket.db"
BACKUP="$SCRIPT_DIR/data/supermarket_original.db"
UPLOADED="$SCRIPT_DIR/DataSet/Transactions/uploaded.csv"
STATUS="$SCRIPT_DIR/data/ingest_status.json"

case "${1:-}" in
  backup)
    if [ -f "$BACKUP" ]; then
      echo "Ya existe backup en data/supermarket_original.db — no se sobreescribe."
      echo "Si quieres regenerarlo borra el backup primero."
    else
      cp "$DB" "$BACKUP"
      echo "Backup creado: data/supermarket_original.db ($(du -h "$BACKUP" | cut -f1))"
    fi
    ;;

  restore)
    if [ ! -f "$BACKUP" ]; then
      echo "No hay backup. Ejecuta primero:  bash restore_original.sh backup"
      exit 1
    fi
    cp "$BACKUP" "$DB"
    [ -f "$UPLOADED" ] && rm "$UPLOADED" && echo "uploaded.csv eliminado."
    [ -f "$STATUS" ]   && rm "$STATUS"   && echo "ingest_status.json eliminado."
    echo "Sistema restaurado a datos originales."
    ;;

  *)
    echo "Uso:"
    echo "  bash restore_original.sh backup   # antes de la demo"
    echo "  bash restore_original.sh restore  # para volver a los datos originales"
    ;;
esac
