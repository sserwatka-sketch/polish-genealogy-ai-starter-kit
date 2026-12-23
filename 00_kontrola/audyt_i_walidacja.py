#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Uniwersalny audyt, walidacja biologiczna i bramka poczekalni poszlak.
"""

import argparse
import csv
import hashlib
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_KONTROLA = os.path.join(ROOT, "00_kontrola")
DIR_SKANY = os.path.join(ROOT, "03_skany_do_tlumaczenia")
PLIK_BAZA = os.path.join(ROOT, "04_baza_zweryfikowana", "baza_osob_start.csv")
PLIK_POCZEKALNIA = os.path.join(DIR_KONTROLA, "poczekalnia_poszlak.csv")
PLIK_DZIENNIK = os.path.join(DIR_KONTROLA, "dziennik_poszukiwan_osob.csv")
PLIK_MATRYCA = os.path.join(DIR_KONTROLA, "matryca_zrodel.csv")
PLIK_KATALOG = os.path.join(DIR_KONTROLA, "katalog_baz_i_zrodel.csv")
PLIK_CIEKAWOSTKI = os.path.join(DIR_KONTROLA, "rejestr_ciekawostek.csv")
PLIK_ZADANIA = os.path.join(DIR_KONTROLA, "zadania_i_luki.csv")
PLIK_RAPORT = os.path.join(DIR_KONTROLA, "RAPORT_KONTROLNY.md")

POLA_BAZY = [
    "Imie", "Nazwisko", "Nazwisko_panienskie", "Data_urodzenia",
    "Data_smierci", "Rodzice", "Malzonek", "Cmentarz", "Zrodlo", "Status",
]
POLA_ZADAN = [
    "Priorytet", "Osoba", "Rok_ur", "Poziom_obecny",
    "Typ_luki", "Sugerowany_krok", "Status", "Notatka",
]
EXT_SKANY = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".pdf"}
ROK_BIEZACY = datetime.now().year


def norm(tekst: str) -> str:
    if not tekst:
        return ""
    tekst = str(tekst).replace("ł", "l").replace("Ł", "L")
    nfkd = unicodedata.normalize("NFD", tekst)
    return "".join(c for c in nfkd if unicodedata.category(c) != "Mn").lower().strip()


def wyciagnij_rok(tekst: str):
    if not tekst:
        return None
    m = re.search(r"\b(1[5-9]\d{2}|20[0-2]\d)\b", str(tekst))
    return int(m.group(1)) if m else None


def klasyfikuj_poziom(status_txt: str) -> str:
    s = norm(status_txt).upper()
    if s.startswith("P3") or "ZAMKNIETE" in s:
        return "P3"
    if s.startswith("P2") or "SKAN" in s or "POTWIERDZONE" in s or "USC" in s:
        return "P2"
    if s.startswith("P1") or "INDEKS" in s or "GENETEKA" in s:
        return "P1"
    return "P0"


def wczytaj_csv(sciezka: str):
    if not os.path.isfile(sciezka):
        return [], []
    with open(sciezka, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        return list(reader), list(reader.fieldnames or [])


def zapisz_csv(sciezka: str, fieldnames, rows):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    with open(sciezka, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        w.writeheader()
        w.writerows(rows)


def zatwierdz_poszlaki() -> int:
    pocz_rows, pocz_fields = wczytaj_csv(PLIK_POCZEKALNIA)
    baza_rows, baza_fields = wczytaj_csv(PLIK_BAZA)
    if not baza_fields:
        baza_fields = POLA_BAZY
    if not pocz_rows:
        return 0

    istniejace_klucze = {
        (norm(r.get("Imie", "")), norm(r.get("Nazwisko", "")), wyciagnij_rok(r.get("Data_urodzenia", "")))
        for r in baza_rows
    }
    dodane = 0
    for r in pocz_rows:
        if (r.get("Status_bramki") or "").strip().upper() != "ZATWIERDZONE":
            continue
        klucz = (norm(r.get("Imie", "")), norm(r.get("Nazwisko", "")), wyciagnij_rok(r.get("Data_urodzenia", "")))
        zrodlo_lacz = " | ".join(
            p for p in [r.get("Baza_zrodlowa", ""), r.get("Zrodlo_szczegoly", ""), r.get("Plik_skanu", "")] if p
        )
        if klucz in istniejace_klucze and (r.get("Typ_operacji") or "").upper() == "NOWA_OSOBA":
            r["Status_bramki"] = "DUPLIKAT_POMINIETO"
            continue
        nowy = {k: "" for k in baza_fields}
        for k in ("Imie", "Nazwisko", "Nazwisko_panienskie", "Data_urodzenia", "Data_smierci", "Rodzice", "Malzonek", "Cmentarz"):
            if k in nowy:
                nowy[k] = (r.get(k) or "").strip()
        nowy["Zrodlo"] = zrodlo_lacz
        nowy["Status"] = (r.get("Poziom_pewnosci") or "P0").strip().upper()
        baza_rows.append(nowy)
        istniejace_klucze.add(klucz)
        r["Status_bramki"] = "WLACZONE_DO_BAZY"
        dodane += 1

    if dodane or any((r.get("Status_bramki") or "") == "DUPLIKAT_POMINIETO" for r in pocz_rows):
        zapisz_csv(PLIK_BAZA, baza_fields, baza_rows)
        zapisz_csv(PLIK_POCZEKALNIA, pocz_fields, pocz_rows)
    return dodane


def rozbij_rodzicow(tekst: str):
    if not tekst:
        return []
    n = norm(tekst)
    if "przyklad" in n or "brak" in n or n in {"-", "?"}:
        return []
    czesci = re.split(r"\s+(?:i|oraz|&)\s+|[,;/]", tekst)
    return [c.strip() for c in czesci if len(c.strip().split()) >= 2]


def hash_pliku(sciezka: str) -> str:
    h = hashlib.sha256()
    with open(sciezka, "rb") as f:
        for blok in iter(lambda: f.read(65536), b""):
            h.update(blok)
    return h.hexdigest()


def wykonaj_audyt():
    baza_rows, _ = wczytaj_csv(PLIK_BAZA)
    pocz_rows, _ = wczytaj_csv(PLIK_POCZEKALNIA)
    dz_rows, _ = wczytaj_csv(PLIK_DZIENNIK)
    mat_rows, _ = wczytaj_csv(PLIK_MATRYCA)
    kat_rows, _ = wczytaj_csv(PLIK_KATALOG)
    ciek_rows, _ = wczytaj_csv(PLIK_CIEKAWOSTKI)

    poziomy = Counter()
    duplikaty = defaultdict(list)
    indeks_osob = {}
    zyjacy = []
    zadania = []

    for idx, r in enumerate(baza_rows, start=1):
        imie = (r.get("Imie") or "").strip()
        nazw = (r.get("Nazwisko") or "").strip()
        pelne = f"{imie} {nazw}".strip()
        rok_ur = wyciagnij_rok(r.get("Data_urodzenia", ""))
        rok_zm = wyciagnij_rok(r.get("Data_smierci", ""))
        poziom = klasyfikuj_poziom(r.get("Status", ""))
        poziomy[poziom] += 1

        klucz_dup = (norm(imie), norm(nazw), rok_ur)
        duplikaty[klucz_dup].append(pelne or f"Wiersz #{idx}")

        indeks_osob[norm(pelne)] = (pelne, rok_ur)
        panienskie = (r.get("Nazwisko_panienskie") or "").strip()
        if panienskie:
            indeks_osob[norm(f"{imie} {panienskie}")] = (pelne, rok_ur)

        if rok_ur and not rok_zm and (ROK_BIEZACY - rok_ur) <= 105:
            zyjacy.append(f"{pelne} (ur. {rok_ur})")

        rodzice_raw = (r.get("Rodzice") or "").strip()
        if not rodzice_raw or "brak" in norm(rodzice_raw) or "przyklad" in norm(rodzice_raw):
            zadania.append({
                "Priorytet": "WYSOKI",
                "Osoba": pelne,
                "Rok_ur": str(rok_ur or ""),
                "Poziom_obecny": poziom,
                "Typ_luki": "BRAK_RODZICOW",
                "Sugerowany_krok": "Sprawdz pokrycie parafii (geneteka_coverage) i odszukaj akt urodzenia lub slubu",
                "Status": "OTWARTE",
                "Notatka": "Brak potwierdzonych rodzicow w bazie",
            })
        if rok_ur and not rok_zm and (ROK_BIEZACY - rok_ur) > 105:
            zadania.append({
                "Priorytet": "SREDNI",
                "Osoba": pelne,
                "Rok_ur": str(rok_ur),
                "Poziom_obecny": poziom,
                "Typ_luki": "BRAK_DATY_ZGONU",
                "Sugerowany_krok": "Sprawdz bazy cmentarne, zgony w parafii lub zloz wniosek o odpis zupelny USC",
                "Status": "OTWARTE",
                "Notatka": "Osoba ur. ponad 105 lat temu bez daty zgonu",
            })
        if poziom in ("P0", "P1"):
            zadania.append({
                "Priorytet": "WYSOKI",
                "Osoba": pelne,
                "Rok_ur": str(rok_ur or ""),
                "Poziom_obecny": poziom,
                "Typ_luki": "BRAK_SKANU_DO_WERYFIKACJI",
                "Sugerowany_krok": "Pobierz oryginalny skan metryki lub odpis zupelny USC (33 zl)",
                "Status": "OTWARTE",
                "Notatka": f"Poziom {poziom} wymaga potwierdzenia skanem",
            })

    duplikaty_list = {k: v for k, v in duplikaty.items() if len(v) > 1 and k[0] and k[1]}

    anomalie_wieku = []
    for r in baza_rows:
        dziecko = f"{r.get('Imie', '')} {r.get('Nazwisko', '')}".strip()
        rok_dz = wyciagnij_rok(r.get("Data_urodzenia", ""))
        if not rok_dz:
            continue
        for rodzic_raw in rozbij_rodzicow(r.get("Rodzice", "")):
            dane_r = indeks_osob.get(norm(rodzic_raw))
            if not dane_r or not dane_r[1]:
                continue
            roznica = rok_dz - dane_r[1]
            if roznica < 17 or roznica > 55:
                anomalie_wieku.append(f"{dane_r[0]} (ur. {dane_r[1]}) -> {dziecko} (ur. {rok_dz}): roznica {roznica} lat")

    skany_hash = defaultdict(list)
    liczba_skanow = 0
    if os.path.isdir(DIR_SKANY):
        for root_dir, _, files in os.walk(DIR_SKANY):
            for fn in sorted(files):
                if os.path.splitext(fn)[1].lower() in EXT_SKANY:
                    pelna = os.path.join(root_dir, fn)
                    rel = os.path.relpath(pelna, ROOT).replace("\\", "/")
                    skany_hash[hash_pliku(pelna)].append(rel)
                    liczba_skanow += 1
    dup_skany = {h: pl for h, pl in skany_hash.items() if len(pl) > 1}

    zapisz_csv(PLIK_ZADANIA, POLA_ZADAN, zadania)

    pocz_status = Counter((r.get("Status_bramki") or "BRAK").strip() for r in pocz_rows)
    dz_status = Counter((r.get("Wynik") or "BRAK").strip() for r in dz_rows)
    mat_status = Counter((r.get("Status") or "BRAK").strip() for r in mat_rows)
    luki_typ = Counter(z["Typ_luki"] for z in zadania)

    linie = [
        "# Raport Kontrolny Poszukiwan Genealogicznych",
        "",
        f"Data wygenerowania: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## 1. Stan bazy glownej (poziomy pewnosci dowodowej)",
        "",
        f"Laczna liczba osob w bazie: {len(baza_rows)}",
        "",
        "| Poziom | Znaczenie | Liczba osob |",
        "| :--- | :--- | :---: |",
        f"| **P3** | Zamkniete krzyzowo (2+ zrodla pierwotne) | {poziomy['P3']} |",
        f"| **P2** | Potwierdzone skanem / dokumentem | {poziomy['P2']} |",
        f"| **P1** | Indeks wtorny (wymaga skanu) | {poziomy['P1']} |",
        f"| **P0** | Surowy trop / hipoteza | {poziomy['P0']} |",
        "",
        "## 2. Rejestry i pokrycie zrodel",
        "",
        f"- Katalog baz i archiwow (`katalog_baz_i_zrodel.csv`): {len(kat_rows)}",
        f"- Matryca zrodel (`matryca_zrodel.csv`): {len(mat_rows)} ({dict(mat_status)})",
        f"- Dziennik poszukiwan (`dziennik_poszukiwan_osob.csv`): {len(dz_rows)} ({dict(dz_status)})",
        f"- Poczekalnia poszlak (`poczekalnia_poszlak.csv`): {len(pocz_rows)} ({dict(pocz_status)})",
        f"- Rejestr ciekawostek (`rejestr_ciekawostek.csv`): {len(ciek_rows)}",
        "",
        "## 3. Otwarte luki (`zadania_i_luki.csv`)",
        "",
    ]
    if luki_typ:
        linie += ["| Typ luki | Liczba |", "| :--- | :---: |"]
        for k, v in sorted(luki_typ.items()):
            linie.append(f"| **{k}** | {v} |")
    else:
        linie.append("Brak otwartych luk.")

    linie += [
        "",
        "## 4. Kontrola jakosci, skanow i prywatnosci",
        "",
        f"- Duplikaty osob (imie + nazwisko + rok ur.): {len(duplikaty_list)}",
        f"- Anomalie wieku rodzic-dziecko (poza 17-55 lat): {len(anomalie_wieku)}",
        f"- Skany w `03_skany_do_tlumaczenia/`: {liczba_skanow}",
        f"- Binarne duplikaty skanow (SHA-256): {len(dup_skany)}",
        f"- Osoby potencjalnie zyjace (ur. w ostatnich 105 latach bez zgonu): {len(zyjacy)}",
    ]

    if duplikaty_list:
        linie += ["", "### Wykryte duplikaty osob"]
        for k, v in duplikaty_list.items():
            linie.append(f"- {k}: {', '.join(v)}")
    if anomalie_wieku:
        linie += ["", "### Wykryte anomalie wieku rodzic-dziecko"]
        for a in anomalie_wieku:
            linie.append(f"- {a}")
    if dup_skany:
        linie += ["", "### Binarne duplikaty skanow (SHA-256)"]
        for h, pl in dup_skany.items():
            linie.append(f"- SHA `{h[:12]}`: {', '.join(pl)}")
    if zyjacy:
        linie += ["", "### Osoby potencjalnie zyjace (checklista prywatnosci przed eksportem)"]
        for z in zyjacy:
            linie.append(f"- {z}")

    with open(PLIK_RAPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(linie) + "\n")

    print(
        f"[AUDYT OK] Osoby: {len(baza_rows)} (P3={poziomy['P3']}, P2={poziomy['P2']}, "
        f"P1={poziomy['P1']}, P0={poziomy['P0']}) | Luki: {len(zadania)} | "
        f"Duplikaty: {len(duplikaty_list)} | Anomalie wieku: {len(anomalie_wieku)} | "
        f"Skany: {liczba_skanow} (dup SHA: {len(dup_skany)})"
    )
    print(f"Raport zapisany: {PLIK_RAPORT}")


def main():
    parser = argparse.ArgumentParser(description="Audyt bazy genealogicznej i bramka poczekalni poszlak.")
    parser.add_argument(
        "--zatwierdz-poszlaki",
        action="store_true",
        help="Wlacz wiersze ze statusem ZATWIERDZONE z poczekalnia_poszlak.csv do bazy glownej przed audytem",
    )
    args = parser.parse_args()
    if args.zatwierdz_poszlaki:
        n = zatwierdz_poszlaki()
        print(f"[BRAMKA] Wlaczono zatwierdzone poszlaki do bazy: {n}")
    wykonaj_audyt()


if __name__ == "__main__":
    main()
