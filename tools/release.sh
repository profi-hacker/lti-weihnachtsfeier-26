#!/bin/sh
# Vor jedem Push ausführen: neue Versionsnummer, damit Handys (auch Home-Bildschirm-App) automatisch neu laden
cd "$(dirname "$0")/.." && V=$(date +%s) && printf %s "$V" > version.txt && sed -i -E "s/const BUILD=\"[0-9]+\"/const BUILD=\"$V\"/" index.html && echo "Version $V"
