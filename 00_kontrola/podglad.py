#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lekki podglad bazy i rejestrow 00_kontrola bez ladowania calych plikow do kontekstu modelu.
"""

import argparse
import csv
import os
import re
import sys
import unicodedata
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_KONTROLA = os.path.join(ROOT, "00_kontrola")

PLIK_POCZEKALNIA = os.path.join(DIR_KONTROLA, "poczekalnia_poszlak.csv")
PLIK_ZADANIA = os.path.join(DIR_KONTROLA, "zadania_i_luki.csv")
PLIK_DZIENNIK = os.path.join(DIR_KONTROLA, "dziennik_poszukiwan_osob.csv")
PLIK_TRANSKRYPCJE = os.path.join(DIR_KONTROLA, "transkrypcje_skanow.csv")
PLIK_RAPORT = os.path.join(DIR_KONTROLA, "RAPORT_KONTROLNY.md")
PLIK_BAZA_OSOB = os.path.join(ROOT, "04_baza_zweryfikowana", "baza_osob_start.csv")


def norm(tekst: str) -> str:
    if not tekst:
        return ""
    tekst = str(tekst).replace("ł", "l").replace("Ł", "L")
    nfkd = unicodedata.normalize("NFD", tekst)
    return "".join(c for c in nfkd if unicodedata.category(c) != "Mn").lower().strip()


def wczytaj_csv(sciezka: str):
    if not os.path.exists(sciezka):
        return []
    with open(sciezka, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def skroc(tekst: str, maks: int = 90) -> str:
    t = re.sub(r"\s+", " ", str(tekst or "")).strip()
    return t if len(t) <= maks else t[: maks - 3] + "..."


def pokaz_stan():
    pocz = wczytaj_csv(PLIK_POCZEKALNIA)
    zad = wczytaj_csv(PLIK_ZADANIA)
    dz = wczytaj_csv(PLIK_DZIENNIK)
    baza = wczytaj_csv(PLIK_BAZA_OSOB)

    licznik_pocz = Counter((r.get("Status_bramki") or "BRAK").strip() for r in pocz)
    licznik_zad = Counter((r.get("Typ_luki") or "INNE").strip() for r in zad)
    licznik_dz = Counter((r.get("Wynik") or "BRAK").strip() for r in dz)

    print(f"PROJEKT: {ROOT}")
    print(f"Baza osob: {len(baza)}")
    if os.path.exists(PLIK_RAPORT):
        with open(PLIK_RAPORT, "r", encoding="utf-8") as f:
            linie = [l.strip() for l in f.readlines()[:16] if l.strip()]
        for l in linie[:6]:
            print(l)
    print(f"Poczekalnia ({len(pocz)}): {dict(licznik_pocz)}")
    print(f"Luki otwarte ({len(zad)}): {dict(licznik_zad)}")
    print(f"Dziennik ({len(dz)}): {dict(licznik_dz)}")
    if os.path.exists(PLIK_TRANSKRYPCJE):
        sk = wczytaj_csv(PLIK_TRANSKRYPCJE)
        licznik_sk = Counter((r.get("Status_odczytu") or "BRAK").strip() for r in sk)
        print(f"Skany w rejestrze ({len(sk)}): {dict(licznik_sk)}")


def pokaz_poczekalnie(status: str, limit: int):
    wiersze = wczytaj_csv(PLIK_POCZEKALNIA)
    cel = status.upper()
    pasujace = [
        r for r in wiersze
        if cel == "ALL" or (r.get("Status_bramki") or "").strip().upper() == cel
    ]
    print(f"=== POCZEKALNIA [{cel}] ({len(pasujace)} pasujacych, pokazano max {limit}) ===")
    for r in pasujace[:limit]:
        osoba = f"{r.get('Imie', '')} {r.get('Nazwisko', '')}".strip()
        if r.get("Nazwisko_panienskie"):
            osoba += f" (z d. {r['Nazwisko_panienskie']})"
        print(
            f"{r.get('ID_Poszlaki', '?')} | {r.get('Poziom_pewnosci', '?')} | {osoba} | "
            f"ur:{r.get('Data_urodzenia', '-')} zm:{r.get('Data_smierci', '-')} | "
            f"{skroc(r.get('Zrodlo_szczegoly', ''), 70)} | {r.get('Status_bramki', '')}"
        )


def pokaz_luki(typ: str, limit: int):
    wiersze = wczytaj_csv(PLIK_ZADANIA)
    cel = norm(typ) if typ else ""
    pasujace = [
        r for r in wiersze
        if not cel or cel in norm(r.get("Typ_luki", "")) or cel in norm(r.get("Priorytet", ""))
    ]
    print(f"=== LUKI ({len(pasujace)} pasujacych, pokazano max {limit}) ===")
    for r in pasujace[:limit]:
        print(
            f"{r.get('Priorytet', '?')} | {r.get('Osoba', '?')} ({r.get('Rok_ur', '-')}) | "
            f"{r.get('Poziom_obecny', '?')} | {r.get('Typ_luki', '?')} -> {skroc(r.get('Sugerowany_krok', ''), 80)}"
        )


def pokaz_dziennik(wynik: str, limit: int):
    wiersze = wczytaj_csv(PLIK_DZIENNIK)
    cel = norm(wynik) if wynik else ""
    pasujace = [
        r for r in wiersze
        if not cel or cel in norm(r.get("Wynik", ""))
    ]
    print(f"=== DZIENNIK ({len(pasujace)} pasujacych, pokazano max {limit}) ===")
    for r in pasujace[:limit]:
        print(
            f"{r.get('ID_Wpisu', '?')} | {r.get('Wynik', '?')} | {skroc(r.get('Osoba', ''), 40)} | "
            f"{r.get('Nazwa_bazy', '')} ({r.get('Zakres_lat', '')}) -> {skroc(r.get('Kolejny_krok', ''), 70)}"
        )


def szukaj_wszedzie(fraza: str, limit: int):
    f_norm = norm(fraza)
    print(f"=== SZUKAJ: '{fraza}' (max {limit} na sekcje) ===")

    if os.path.exists(PLIK_BAZA_OSOB):
        wiersze = wczytaj_csv(PLIK_BAZA_OSOB)
        traf = [
            r for r in wiersze
            if f_norm in norm(" ".join(str(v) for v in r.values()))
        ]
        print(f"[Baza osob: {len(traf)} trafien]")
        for r in traf[:limit]:
            print(
                f"  {r.get('Imie', '')} {r.get('Nazwisko', '')} (zd.{r.get('Nazwisko_panienskie', '-')}) | "
                f"ur:{r.get('Data_urodzenia', '-')} zm:{r.get('Data_smierci', '-')} | "
                f"{skroc(r.get('Rodzice', ''), 50)} | {r.get('Status', '')}"
            )

    for nazwa, sciezka, pola in [
        ("Poczekalnia", PLIK_POCZEKALNIA, ("ID_Poszlaki", "Imie", "Nazwisko", "Data_urodzenia", "Status_bramki")),
        ("Luki", PLIK_ZADANIA, ("Priorytet", "Osoba", "Typ_luki", "Sugerowany_krok")),
        ("Dziennik", PLIK_DZIENNIK, ("ID_Wpisu", "Osoba", "Wynik", "Kolejny_krok")),
        ("Skany (transkrypcje)", PLIK_TRANSKRYPCJE, ("Status_odczytu", "Plik_skanu", "Osoby_i_rok", "Streszczenie_odczytu")),
    ]:
        if os.path.exists(sciezka):
            wiersze = wczytaj_csv(sciezka)
            traf = [
                r for r in wiersze
                if f_norm in norm(" ".join(str(v) for v in r.values()))
            ]
            if traf:
                print(f"[{nazwa}: {len(traf)} trafien]")
                for r in traf[:limit]:
                    print("  " + " | ".join(skroc(r.get(p, ""), 55) for p in pola))


def main():
    parser = argparse.ArgumentParser(description="Lekki podglad 00_kontrola i bazy bez ladowania calych plikow.")
    parser.add_argument("--stan", action="store_true", help="Krotkie podsumowanie stanu projektu")
    parser.add_argument("--szukaj", type=str, help="Szukaj frazy (nazwisko, wies, ID) we wszystkich rejestrach")
    parser.add_argument("--poczekalnia", nargs="?", const="OCZEKUJE", help="Pokaz wpisy z poczekalni (domyslnie OCZEKUJE)")
    parser.add_argument("--luki", nargs="?", const="", help="Pokaz otwarte luki (opcjonalnie filtr typu/priorytetu)")
    parser.add_argument("--dziennik", nargs="?", const="", help="Pokaz wpisy z dziennika (opcjonalnie filtr wyniku)")
    parser.add_argument("--limit", type=int, default=15, help="Maksymalna liczba wynikow na sekcje (domyslnie 15)")
    args = parser.parse_args()

    if args.szukaj:
        szukaj_wszedzie(args.szukaj, args.limit)
    elif args.poczekalnia is not None:
        pokaz_poczekalnie(args.poczekalnia, args.limit)
    elif args.luki is not None:
        pokaz_luki(args.luki, args.limit)
    elif args.dziennik is not None:
        pokaz_dziennik(args.dziennik, args.limit)
    else:
        pokaz_stan()


if __name__ == "__main__":
    main()
