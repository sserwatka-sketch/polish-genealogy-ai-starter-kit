#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rejestr tekstowych transkrypcji i opisow skanow (00_kontrola/transkrypcje_skanow.csv).
Zapobiega wielokrotnemu wczytywaniu tych samych obrazow JPG/PNG do kontekstu modelu AI.
"""

import argparse
import csv
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_KONTROLA = os.path.join(ROOT, "00_kontrola")
OUT_CSV = os.path.join(DIR_KONTROLA, "transkrypcje_skanow.csv")
DIR_SKANY = os.path.join(ROOT, "03_skany_do_tlumaczenia")

POLA = [
    "Plik_skanu",
    "Sciezka_wzgledna",
    "Rozmiar_KB",
    "Status_odczytu",
    "Osoby_i_rok",
    "Streszczenie_odczytu",
    "Zrodlo_opisu",
]

EXT_OBRAZY = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".pdf"}


def norm(tekst: str) -> str:
    if not tekst:
        return ""
    tekst = str(tekst).replace("ł", "l").replace("Ł", "L")
    nfkd = unicodedata.normalize("NFD", tekst)
    return "".join(c for c in nfkd if unicodedata.category(c) != "Mn").lower().strip()


def wyczysc(tekst: str, maks: int = 320) -> str:
    t = re.sub(r"\s+", " ", str(tekst or "")).replace(";", ",").strip()
    return t if len(t) <= maks else t[: maks - 3] + "..."


def wczytaj_istniejace():
    mapa = {}
    if not os.path.isfile(OUT_CSV):
        return mapa
    with open(OUT_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            klucz = (r.get("Plik_skanu") or "").strip()
            if klucz:
                mapa[klucz] = r
    return mapa


def zbierz_opisy_z_projektu():
    """Zbiera istniejace opisy skanow z poczekalni i bazy osob."""
    opisy = defaultdict(list)
    osoby_mapa = defaultdict(list)
    zrodla_mapa = defaultdict(set)

    pocz_path = os.path.join(DIR_KONTROLA, "poczekalnia_poszlak.csv")
    if os.path.isfile(pocz_path):
        with open(pocz_path, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                pliki_raw = r.get("Plik_skanu") or ""
                for m in re.findall(r"[^;,\"\s]+\.(?:jpg|jpeg|png|webp|pdf)", pliki_raw, re.I):
                    bn = os.path.basename(m)
                    im_naz = f"{r.get('Imie', '')} {r.get('Nazwisko', '')}".strip()
                    rok = r.get("Data_urodzenia") or r.get("Data_smierci") or ""
                    if im_naz:
                        osoby_mapa[bn].append(f"{im_naz} ({rok})".strip())
                    szcz = r.get("Zrodlo_szczegoly") or ""
                    if szcz:
                        opisy[bn].append(szcz)
                    zrodla_mapa[bn].add("poczekalnia_poszlak.csv")

    baza_path = os.path.join(ROOT, "04_baza_zweryfikowana", "baza_osob_start.csv")
    if os.path.isfile(baza_path):
        with open(baza_path, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                zr = r.get("Zrodlo") or ""
                for m in re.findall(r"[^;,\"\(\)\s]+\.(?:jpg|jpeg|png|webp|pdf)", zr, re.I):
                    bn = os.path.basename(m)
                    im_naz = f"{r.get('Imie', '')} {r.get('Nazwisko', '')}".strip()
                    rok = r.get("Data_urodzenia") or r.get("Data_smierci") or ""
                    if im_naz:
                        osoby_mapa[bn].append(f"{im_naz} ({rok})".strip())
                    opisy[bn].append(zr)
                    zrodla_mapa[bn].add("baza_osob_start.csv")

    return osoby_mapa, opisy, zrodla_mapa


def opis_z_nazwy_pliku(bn: str):
    """Sprawdza, czy nazwa pliku niesie czytelna informacje (parafia, rok, nazwisko)."""
    rdzen = os.path.splitext(bn)[0]
    if re.match(r"^(PXL_|IMG_|DSC_|Skanoteka_id\d+_sy\d+_kt\d+_\d+$|skan\d+$)", rdzen, re.I):
        return "", ""
    tokeny = [t for t in re.split(r"[_\-]+", rdzen) if t]
    ma_rok = any(re.search(r"(?:^|[A-Za-z])(1[5-9]\d{2}|20[0-2]\d)$", t) for t in tokeny)
    slowa = [
        t for t in tokeny
        if re.match(r"^[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}$", t)
        and t.lower() not in {"skanoteka", "akt", "skan", "str"}
    ]
    if ma_rok and len(slowa) >= 2:
        return " ".join(tokeny[:6]), "Opis wyciagniety z nazwy pliku: " + " ".join(tokeny)
    return "", ""


def synchronizuj():
    if not os.path.isdir(DIR_SKANY):
        print(f"Brak katalogu skanow: {DIR_SKANY}")
        return

    istniejace = wczytaj_istniejace()
    osoby_mapa, opisy_mapa, zrodla_mapa = zbierz_opisy_z_projektu()

    wiersze = []
    for root_dir, _, files in os.walk(DIR_SKANY):
        for fn in sorted(files):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in EXT_OBRAZY:
                continue
            pelna = os.path.join(root_dir, fn)
            rel = os.path.relpath(pelna, ROOT).replace("\\", "/")
            kb = os.path.getsize(pelna) // 1024

            stary = istniejace.get(fn)
            if stary and stary.get("Zrodlo_opisu") == "RECZNY_WPIS" and stary.get("Streszczenie_odczytu"):
                stary["Rozmiar_KB"] = str(kb)
                stary["Sciezka_wzgledna"] = rel
                wiersze.append(stary)
                continue

            osoby = list(dict.fromkeys(osoby_mapa.get(fn, [])))
            opisy = list(dict.fromkeys(opisy_mapa.get(fn, [])))
            zrodla = sorted(zrodla_mapa.get(fn, set()))

            if opisy:
                status = "PELNY_OPIS"
                osoby_str = wyczysc(", ".join(osoby[:4]), 120)
                streszcz = wyczysc(" | ".join(opisy[:2]), 320)
                zr_str = ",".join(zrodla)
            else:
                os_n, op_n = opis_z_nazwy_pliku(fn)
                if op_n:
                    status = "OPIS_Z_NAZWY"
                    osoby_str = wyczysc(os_n, 120)
                    streszcz = wyczysc(op_n, 320)
                    zr_str = "nazwa_pliku"
                else:
                    status = "DO_OPISANIA"
                    osoby_str = ""
                    streszcz = ""
                    zr_str = ""

            wiersze.append({
                "Plik_skanu": fn,
                "Sciezka_wzgledna": rel,
                "Rozmiar_KB": str(kb),
                "Status_odczytu": status,
                "Osoby_i_rok": osoby_str,
                "Streszczenie_odczytu": streszcz,
                "Zrodlo_opisu": zr_str,
            })

    wiersze.sort(key=lambda r: r["Plik_skanu"].lower())
    os.makedirs(DIR_KONTROLA, exist_ok=True)
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=POLA, delimiter=";")
        w.writeheader()
        w.writerows(wiersze)

    licznik = Counter(r["Status_odczytu"] for r in wiersze)
    duze = sum(1 for r in wiersze if int(r["Rozmiar_KB"] or 0) > 1536)
    print(f"[INDEKS SKANOW] Zapisano {len(wiersze)} skanow -> {OUT_CSV}")
    print(f"  Statusy: {dict(licznik)} | Pliki >1.5 MB: {duze}")


def dopisz_recznie(plik: str, osoby: str, opis: str):
    bn = os.path.basename(plik)
    istniejace = wczytaj_istniejace()
    if not istniejace:
        synchronizuj()
        istniejace = wczytaj_istniejace()

    wiersz = istniejace.get(bn)
    if not wiersz:
        cand = os.path.join(DIR_SKANY, bn)
        kb = (os.path.getsize(cand) // 1024) if os.path.isfile(cand) else 0
        rel = os.path.relpath(cand, ROOT).replace("\\", "/") if os.path.isfile(cand) else bn
        wiersz = {
            "Plik_skanu": bn,
            "Sciezka_wzgledna": rel,
            "Rozmiar_KB": str(kb),
        }

    wiersz["Status_odczytu"] = "PELNY_OPIS"
    wiersz["Osoby_i_rok"] = wyczysc(osoby, 120)
    wiersz["Streszczenie_odczytu"] = wyczysc(opis, 350)
    wiersz["Zrodlo_opisu"] = "RECZNY_WPIS"
    istniejace[bn] = wiersz

    wiersze = sorted(istniejace.values(), key=lambda r: r["Plik_skanu"].lower())
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=POLA, delimiter=";")
        w.writeheader()
        w.writerows(wiersze)
    print(f"[INDEKS SKANOW] Zaktualizowano wpis: {bn} -> PELNY_OPIS")


def szukaj(fraza: str, limit: int):
    if not os.path.isfile(OUT_CSV):
        synchronizuj()
    fn = norm(fraza)
    wiersze = list(wczytaj_istniejace().values())
    traf = [
        r for r in wiersze
        if fn in norm(f"{r.get('Plik_skanu', '')} {r.get('Osoby_i_rok', '')} {r.get('Streszczenie_odczytu', '')}")
    ]
    print(f"=== SKANY PASUJACE DO '{fraza}': {len(traf)} (pokazano max {limit}) ===")
    for r in traf[:limit]:
        print(
            f"  [{r.get('Status_odczytu')}] {r.get('Plik_skanu')} ({r.get('Rozmiar_KB')} KB) | "
            f"{r.get('Osoby_i_rok') or '-'} | {wyczysc(r.get('Streszczenie_odczytu'), 110)}"
        )


def pokaz_nieopisane(limit: int):
    if not os.path.isfile(OUT_CSV):
        synchronizuj()
    wiersze = [r for r in wczytaj_istniejace().values() if r.get("Status_odczytu") == "DO_OPISANIA"]
    print(f"=== SKANY DO OPISANIA ({len(wiersze)}, pokazano max {limit}) ===")
    for r in wiersze[:limit]:
        print(f"  {r.get('Plik_skanu')} ({r.get('Rozmiar_KB')} KB) -> {r.get('Sciezka_wzgledna')}")


def main():
    parser = argparse.ArgumentParser(description="Rejestr tekstowych opisow skanow (oszczednosc tokenow vision).")
    parser.add_argument("--sync", "--odswiez", dest="sync", action="store_true", help="Zbuduj lub odswiez transkrypcje_skanow.csv")
    parser.add_argument("--szukaj", type=str, help="Szukaj skanu po nazwisku, roku lub nazwie pliku bez otwierania JPG")
    parser.add_argument("--nieopisane", action="store_true", help="Pokaz skany bez opisu (DO_OPISANIA)")
    parser.add_argument("--dopisz", type=str, help="Nazwa pliku skanu do recznego zapisania transkrypcji")
    parser.add_argument("--osoby", type=str, default="", help="Osoby i rok do --dopisz")
    parser.add_argument("--opis", type=str, default="", help="Tekstowe streszczenie aktu do --dopisz")
    parser.add_argument("--limit", type=int, default=15, help="Limit wynikow (domyslnie 15)")
    args = parser.parse_args()

    if args.dopisz:
        if not args.opis:
            parser.error("--dopisz wymaga podania --opis")
        dopisz_recznie(args.dopisz, args.osoby, args.opis)
    elif args.szukaj:
        szukaj(args.szukaj, args.limit)
    elif args.nieopisane:
        pokaz_nieopisane(args.limit)
    else:
        synchronizuj()


if __name__ == "__main__":
    main()
