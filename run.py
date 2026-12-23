"""Lance Opidia sur ce Mac :  python3 run.py  puis ouvrir http://localhost:8787"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))     # pymongo, rangé dans le projet

from server.local import main  # noqa: E402

if __name__ == "__main__":
    main()
