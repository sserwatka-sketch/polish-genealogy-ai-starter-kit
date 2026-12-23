#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pobieranie oryginalnych skanow JPG ze Skanoteki PTG oraz podglad skorowidzow i bisekcja po dacie.
"""

import argparse
import os
import re
import sys
import urllib.request
from bs4 import BeautifulSoup

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER_SKANY = os.path.join(ROOT, "03_skany_do_tlumaczenia")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}


def pobierz_html(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="replace")


def wylistuj_jednostke(zespol_id, sygnatura, katalog=None):
    sufiks = f"-kt{katalog}" if katalog else ""
    url = f"https://skanoteka.genealodzy.pl/id{zespol_id}-sy{sygnatura}{sufiks}"
    html = pobierz_html(url)
    sp = BeautifulSoup(html, "html.parser")
    pliki = []
    katalogi = []
    for a in sp.find_all("a", href=True):
        m = re.search(r"kt=(\d+)&plik=([^&\"']+)", a["href"])
        if m:
            pliki.append((m.group(1), m.group(2), a["href"]))
        mk = re.search(rf"id{zespol_id}-sy{sygnatura}-kt(\d+)", a["href"])
        if mk:
            katalogi.append((mk.group(1), a.get_text(" ", strip=True)))
    return pliki, list(dict.fromkeys(katalogi))


def pobierz_plik_skanoteka(zespol_id, sygnatura, katalog, nazwa_pliku, prefiks=""):
    os.makedirs(FOLDER_SKANY, exist_ok=True)
    strona_url = f"https://skanoteka.genealodzy.pl/index.php?op=pg&id={zespol_id}&sy={sygnatura}&kt={katalog}&plik={nazwa_pliku}"
    html = pobierz_html(strona_url)
    sp = BeautifulSoup(html, "html.parser")
    dl_url = None
    for a in sp.find_all("a", href=True):
        if "metryka_get.php?op=download" in a["href"]:
            dl_url = a["href"]
            break
    if not dl_url:
        raise RuntimeError(f"Nie znaleziono linku pobierania dla {strona_url}")

    czysta = re.sub(r"[^A-Za-z0-9_.-]", "_", nazwa_pliku)
    out_name = (
        f"{prefiks}_id{zespol_id}_sy{sygnatura}_kt{katalog}_{czysta}"
        if prefiks
        else f"Skanoteka_id{zespol_id}_sy{sygnatura}_kt{katalog}_{czysta}"
    )
    sciezka = os.path.join(FOLDER_SKANY, out_name)

    req = urllib.request.Request(dl_url, headers={**HEADERS, "Referer": strona_url})
    with urllib.request.urlopen(req, timeout=30) as r, open(sciezka, "wb") as out:
        out.write(r.read())
    print(f"[SKANOTEKA] Pobrano skan: {sciezka} ({os.path.getsize(sciezka) // 1024} KB)")
    return sciezka


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pobieranie oryginalnych skanow JPG ze Skanoteki PTG")
    parser.add_argument("--id", required=True, help="ID zespolu w Skanotece (z adresu URL jednostki)")
    parser.add_argument("--sy", required=True, help="Sygnatura jednostki (np. 1927, 7010)")
    parser.add_argument("--kt", help="Numer katalogu (opcjonalnie; bez --kt wypisuje liste plikow)")
    parser.add_argument("--plik", nargs="+", help="Nazwa pliku lub lista plikow (np. 001.jpg)")
    parser.add_argument("--prefiks", default="", help="Czytelny prefiks nazwy pliku (np. Parafia_1927)")
    parser.add_argument("--skorowidz", action="store_true", help="Pokaz pierwsze 3 i ostatnie 6 plikow jednostki")
    parser.add_argument("--bisekcja", action="store_true", help="Pokaz 5 punktow kontrolnych (0%%, 25%%, 50%%, 75%%, 100%%)")
    args = parser.parse_args()

    if not args.plik:
        lista, katy = wylistuj_jednostke(args.id, args.sy, args.kt)
        if katy and not lista:
            print(f"Podkatalogi w id{args.id}-sy{args.sy}: {katy}")
        print(f"Znaleziono {len(lista)} plikow w id{args.id}-sy{args.sy}" + (f"-kt{args.kt}" if args.kt else "") + ":")
        if args.skorowidz and len(lista) > 9:
            wybrane = lista[:3] + [("...", "...", "...")] + lista[-6:]
            for kt, pl, _ in wybrane:
                print("  ..." if kt == "..." else f"  kt={kt} | plik={pl}")
        elif args.bisekcja and len(lista) >= 5:
            n = len(lista)
            indeksy = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
            for idx in indeksy:
                kt, pl, _ = lista[idx]
                proc = round(100 * idx / max(1, n - 1))
                print(f"  [{proc:3d}% | poz.{idx+1}/{n}] kt={kt} | plik={pl}")
        else:
            for kt, pl, _ in lista:
                print(f"  kt={kt} | plik={pl}")
    else:
        for pl in args.plik:
            pobierz_plik_skanoteka(args.id, args.sy, args.kt, pl, args.prefiks)
