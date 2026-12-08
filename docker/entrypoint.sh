#!/bin/sh
set -e

# Persistent secret key: use $SECRET_KEY if given, else generate one once in the data volume.
if [ -z "$SECRET_KEY" ]; then
    KEY_FILE=/app/data/secret_key
    if [ ! -s "$KEY_FILE" ]; then
        python -c "import secrets; print(secrets.token_urlsafe(50))" > "$KEY_FILE"
        chmod 600 "$KEY_FILE"
    fi
    SECRET_KEY="$(cat "$KEY_FILE")"
    export SECRET_KEY
fi

python manage.py migrate --noinput

exec "$@"
