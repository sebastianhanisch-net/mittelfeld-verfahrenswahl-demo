"""Prüfsumme der Regeldatei `mfv_regel.py` (SHA-256 über den Text mit Zeilenende \\n). Aufruf: `python mfv_pruefsumme.py` schreibt `mfv_regel.sha256` (nur BEVOR die Regelprobe gerechnet wird),
`python mfv_pruefsumme.py --check` prüft."""

import hashlib
import sys
from pathlib import Path

ORT = Path(__file__).resolve().parent
REGEL = ORT / "mfv_regel.py"
SUMME = ORT / "mfv_regel.sha256"


def regel_pruefsumme() -> str:
    text = REGEL.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(text).hexdigest()


def gespeichert() -> str:
    return SUMME.read_text(encoding="utf-8").split()[0]


if __name__ == "__main__":
    if "--check" in sys.argv:
        ist, soll = regel_pruefsumme(), gespeichert()
        print("gleich" if ist == soll else f"ABWEICHUNG: Datei {ist}, gespeichert {soll}")
        sys.exit(0 if ist == soll else 1)
    SUMME.write_text(regel_pruefsumme() + "  mfv_regel.py\n", encoding="utf-8")
    print(regel_pruefsumme())
