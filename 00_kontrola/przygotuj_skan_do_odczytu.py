#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tworzy lekka kopie robocza skanu w _tmp_roboczy/ (bez modyfikacji oryginalu).
Zmniejsza zuzycie tokenow vision z ~3-4 MB do ~200-400 KB oraz umozliwia przyciecie
podwojnej karty ksiegi (--polowa lewa|prawa|gora|dol).
"""

import argparse
import os
import sys
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP_DIR = os.path.join(ROOT, "_tmp_roboczy")


def przygotuj(sciezka: str, polowa: str, max_szer: int, jakosc: int) -> str:
    src = sciezka if os.path.isabs(sciezka) else os.path.join(ROOT, sciezka)
    if not os.path.isfile(src):
        raise FileNotFoundError(f"Brak pliku: {src}")

    os.makedirs(TMP_DIR, exist_ok=True)
    bazowa = os.path.splitext(os.path.basename(src))[0]
    sufiks = f"_{polowa}" if polowa else ""
    dst = os.path.join(TMP_DIR, f"{bazowa}{sufiks}_lekki.jpg")

    with Image.open(src) as img:
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        w, h = img.size
        if polowa == "lewa":
            img = img.crop((0, 0, int(w * 0.54), h))
        elif polowa == "prawa":
            img = img.crop((int(w * 0.46), 0, w, h))
        elif polowa == "gora":
            img = img.crop((0, 0, w, int(h * 0.54)))
        elif polowa == "dol":
            img = img.crop((0, int(h * 0.46), w, h))

        w2, h2 = img.size
        if w2 > max_szer:
            nowa_wys = int(h2 * (max_szer / w2))
            img = img.resize((max_szer, nowa_wys), Image.Resampling.LANCZOS)

        img.save(dst, "JPEG", quality=jakosc, optimize=True)

    przed_kb = os.path.getsize(src) // 1024
    po_kb = os.path.getsize(dst) // 1024
    print(f"OK: {dst} ({przed_kb} KB -> {po_kb} KB)")
    return dst


def main():
    parser = argparse.ArgumentParser(description="Przygotuj lekka kopie skanu do odczytu AI.")
    parser.add_argument("plik", help="Sciezka do skanu (wzgledna lub pelna)")
    parser.add_argument("--polowa", choices=["lewa", "prawa", "gora", "dol"], default="", help="Opcjonalne przyciecie strony")
    parser.add_argument("--max-szer", type=int, default=1800, help="Maksymalna szerokosc w px (domyslnie 1800)")
    parser.add_argument("--jakosc", type=int, default=85, help="Jakosc JPEG (domyslnie 85)")
    args = parser.parse_args()
    przygotuj(args.plik, args.polowa, args.max_szer, args.jakosc)


if __name__ == "__main__":
    main()
