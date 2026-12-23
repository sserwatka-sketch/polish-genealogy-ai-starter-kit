#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Uniwersalny eksport bazy 04_baza_zweryfikowana/baza_osob_start.csv do formatu GEDCOM 5.5.1.
"""

import argparse
import csv
import os
import re
import sys
import unicodedata
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLIK_BAZA = os.path.join(ROOT, "04_baza_zweryfikowana", "baza_osob_start.csv")
PLIK_OUT = os.path.join(ROOT, "04_baza_zweryfikowana", "drzewo_rodzinne.ged")

MIESIACE_GED = {
    1: "JAN", 2: "FEB", 3: "MAR", 4: "APR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AUG", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DEC",
}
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


def formatuj_date_ged(tekst: str) -> str:
    if not tekst:
        return ""
    t = str(tekst).strip()
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", t)
    if m_iso:
        r, m, d = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{d} {MIESIACE_GED[m]} {r}"
    m_pl = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$", t)
    if m_pl:
        d, m, r = int(m_pl.group(1)), int(m_pl.group(2)), int(m_pl.group(3))
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{d} {MIESIACE_GED[m]} {r}"
    m_rok = re.match(r"^(?:ok\.?\s*|ca\.?\s*)?(\d{4})$", t, re.I)
    if m_rok:
        prefix = "ABT " if re.search(r"ok|ca", t, re.I) else ""
        return f"{prefix}{m_rok.group(1)}"
    rok = wyciagnij_rok(t)
    return f"ABT {rok}" if rok else ""


def zgadnij_plec(imie: str, nazwisko_panienskie: str) -> str:
    if nazwisko_panienskie:
        return "F"
    pierwsze = norm(imie.split()[0]) if imie else ""
    if not pierwsze:
        return "U"
    meskie_na_a = {"kuba", "bonawentura", "barnaba", "kosma", "nikita"}
    if pierwsze in meskie_na_a:
        return "M"
    if pierwsze.endswith("a"):
        return "F"
    return "M"


def rozbij_imiona(tekst: str):
    if not tekst:
        return []
    n = norm(tekst)
    if "przyklad" in n or "brak" in n or n in {"-", "?"}:
        return []
    czesci = re.split(r"\s+(?:i|oraz|&)\s+|[,;/]", tekst)
    return [c.strip() for c in czesci if len(c.strip().split()) >= 2]


def eksportuj(sciezka_in: str, sciezka_out: str, ukryj_zyjacych: bool):
    if not os.path.isfile(sciezka_in):
        raise FileNotFoundError(f"Brak pliku bazy: {sciezka_in}")

    with open(sciezka_in, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))

    osoby = []
    lookup = {}
    for i, r in enumerate(rows, start=1):
        iid = f"@I{i}@"
        imie = (r.get("Imie") or "").strip()
        nazw = (r.get("Nazwisko") or "").strip()
        pan = (r.get("Nazwisko_panienskie") or "").strip()
        rok_ur = wyciagnij_rok(r.get("Data_urodzenia", ""))
        rok_zm = wyciagnij_rok(r.get("Data_smierci", ""))
        zyjaca = bool(rok_ur and not rok_zm and (ROK_BIEZACY - rok_ur) <= 105)
        plec = zgadnij_plec(imie, pan)

        osoba = {
            "id": iid,
            "imie": imie,
            "nazw": nazw,
            "pan": pan,
            "birt": formatuj_date_ged(r.get("Data_urodzenia", "")),
            "deat": formatuj_date_ged(r.get("Data_smierci", "")),
            "cmentarz": (r.get("Cmentarz") or "").strip(),
            "zrodlo": (r.get("Zrodlo") or "").strip(),
            "status": (r.get("Status") or "").strip(),
            "rodzice_raw": (r.get("Rodzice") or "").strip(),
            "malzonek_raw": (r.get("Malzonek") or "").strip(),
            "plec": plec,
            "zyjaca": zyjaca,
            "fams": [],
            "famc": None,
        }
        osoby.append(osoba)
        lookup[norm(f"{imie} {nazw}")] = osoba
        if pan:
            lookup[norm(f"{imie} {pan}")] = osoba

    rodziny = {}
    fam_seq = 1

    def pobierz_lub_utworz_rodzine(husb_id, wife_id):
        nonlocal fam_seq
        klucz = (husb_id or "", wife_id or "")
        if klucz not in rodziny:
            rodziny[klucz] = {
                "id": f"@F{fam_seq}@",
                "husb": husb_id,
                "wife": wife_id,
                "chil": [],
            }
            fam_seq += 1
        return rodziny[klucz]

    # Relacje malzenskie
    for o in osoby:
        for malz_nazwa in rozbij_imiona(o["malzonek_raw"]):
            m = lookup.get(norm(malz_nazwa))
            if not m or m["id"] == o["id"]:
                continue
            if o["plec"] == "M" or m["plec"] == "F":
                fam = pobierz_lub_utworz_rodzine(o["id"], m["id"])
            else:
                fam = pobierz_lub_utworz_rodzine(m["id"], o["id"])
            if fam["id"] not in o["fams"]:
                o["fams"].append(fam["id"])
            if fam["id"] not in m["fams"]:
                m["fams"].append(fam["id"])

    # Relacje rodzice -> dziecko
    for o in osoby:
        znalezieni = []
        for rn in rozbij_imiona(o["rodzice_raw"]):
            r = lookup.get(norm(rn))
            if r and r["id"] != o["id"] and r not in znalezieni:
                znalezieni.append(r)
        if not znalezieni:
            continue
        husb_id = next((r["id"] for r in znalezieni if r["plec"] == "M"), None)
        wife_id = next((r["id"] for r in znalezieni if r["plec"] == "F"), None)
        if not husb_id and not wife_id:
            husb_id = znalezieni[0]["id"]
            wife_id = znalezieni[1]["id"] if len(znalezieni) > 1 else None
        fam = pobierz_lub_utworz_rodzine(husb_id, wife_id)
        if o["id"] not in fam["chil"]:
            fam["chil"].append(o["id"])
        o["famc"] = fam["id"]
        for r in znalezieni:
            if fam["id"] not in r["fams"]:
                r["fams"].append(fam["id"])

    teraz = datetime.now()
    data_head = f"{teraz.day} {MIESIACE_GED[teraz.month]} {teraz.year}"
    linie = [
        "0 HEAD",
        "1 SOUR Genealogia_AI_Starter_Kit",
        "2 VERS 1.0",
        "1 DEST ANY",
        f"1 DATE {data_head}",
        "1 SUBM @SUBM1@",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        "0 @SUBM1@ SUBM",
        "1 NAME Administrator drzewa",
    ]

    for o in osoby:
        linie.append(f"0 {o['id']} INDI")
        if ukryj_zyjacych and o["zyjaca"]:
            linie.append("1 NAME Osoba /Zyjaca/")
            linie.append(f"1 SEX {o['plec']}")
            linie.append("1 NOTE Dane ukryte ze wzgledu na prywatnosc.")
        else:
            nazw_ged = o["pan"] if o["pan"] else o["nazw"]
            linie.append(f"1 NAME {o['imie']} /{nazw_ged}/")
            linie.append(f"2 GIVN {o['imie']}")
            linie.append(f"2 SURN {nazw_ged}")
            if o["pan"] and o["nazw"] and norm(o["pan"]) != norm(o["nazw"]):
                linie.append(f"1 NAME {o['imie']} /{o['nazw']}/")
                linie.append("2 TYPE married")
            linie.append(f"1 SEX {o['plec']}")
            if o["birt"]:
                linie.append("1 BIRT")
                linie.append(f"2 DATE {o['birt']}")
            if o["deat"] or o["cmentarz"]:
                linie.append("1 DEAT Y" if not o["deat"] else "1 DEAT")
                if o["deat"]:
                    linie.append(f"2 DATE {o['deat']}")
                if o["cmentarz"]:
                    linie.append(f"2 PLAC {o['cmentarz']}")
            notatka = " | ".join(p for p in [f"Poziom: {o['status']}" if o["status"] else "", f"Zrodlo: {o['zrodlo']}" if o["zrodlo"] else ""] if p)
            if notatka:
                linie.append(f"1 NOTE {notatka[:240]}")
        if o["famc"]:
            linie.append(f"1 FAMC {o['famc']}")
        for fid in o["fams"]:
            linie.append(f"1 FAMS {fid}")

    for fam in rodziny.values():
        linie.append(f"0 {fam['id']} FAM")
        if fam["husb"]:
            linie.append(f"1 HUSB {fam['husb']}")
        if fam["wife"]:
            linie.append(f"1 WIFE {fam['wife']}")
        for cid in fam["chil"]:
            linie.append(f"1 CHIL {cid}")

    linie.append("0 TRLR")
    os.makedirs(os.path.dirname(sciezka_out), exist_ok=True)
    with open(sciezka_out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linie) + "\n")

    print(
        f"[GEDCOM OK] Wyeksportowano {len(osoby)} osob i {len(rodziny)} rodzin -> {sciezka_out}"
        + (" (ukryto zyjacych)" if ukryj_zyjacych else "")
    )


def main():
    parser = argparse.ArgumentParser(description="Eksport bazy CSV do formatu GEDCOM 5.5.1.")
    parser.add_argument("--input", default=PLIK_BAZA, help="Sciezka do pliku CSV bazy osob")
    parser.add_argument("--output", default=PLIK_OUT, help="Sciezka docelowa pliku .ged")
    parser.add_argument("--ukryj-zyjacych", action="store_true", help="Ukryj dane osob potencjalnie zyjacych")
    args = parser.parse_args()
    eksportuj(args.input, args.output, args.ukryj_zyjacych)


if __name__ == "__main__":
    main()
