"""
Génère le logo du média. Depuis décembre 2026 (direction artistique « Rotative »),
le vrai générateur est da/outils/logo_machinal.py ; ce fichier garde l'ancienne
commande valable.
    ~/media-ia/.venv/bin/python da/outils/logo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from logo_machinal import main  # noqa: E402

if __name__ == "__main__":
    main()
