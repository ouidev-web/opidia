#!/bin/bash
# Double-cliquez sur ce fichier pour lancer Opidia sur ce Mac.
# Une fenêtre Terminal s'ouvre : laissez-la ouverte, fermez-la pour arrêter Opidia.

cd "$(dirname "$0")" || exit 1
PORT="${PORT:-8787}"
URL="http://localhost:$PORT"

if curl -s -o /dev/null --max-time 2 "$URL/api/me"; then
  echo "Opidia tourne déjà : ouverture de $URL"
  [ -z "$OPIDIA_NO_OPEN" ] && open "$URL"
  exit 0
fi

PYTHON="$(command -v python3)"
if [ -z "$PYTHON" ]; then
  echo "Python 3 est introuvable sur ce Mac."
  read -r -p "Appuyez sur Entrée pour fermer."
  exit 1
fi

echo "Lancement d'Opidia… Laissez cette fenêtre ouverte ; fermez-la pour arrêter."
if [ -z "$OPIDIA_NO_OPEN" ]; then
  # La page s'ouvre dès que le serveur et la base répondent.
  ( for _ in $(seq 60); do
      curl -s -f -o /dev/null --max-time 2 "$URL/api/me" && open "$URL" && break
      sleep 0.5
    done ) &
fi
PORT="$PORT" exec "$PYTHON" run.py
