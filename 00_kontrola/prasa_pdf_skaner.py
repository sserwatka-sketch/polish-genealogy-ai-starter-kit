#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lekki lokalny skaner PDF prasy i drukow (PyMuPDF + opcjonalne htr_search.py).

Dziala w pelni lokalnie bez ciezkiego PyTorch/Marker (bezpieczny dla malego dysku C:).
Dla kazdego pliku PDF:
  1. Wyciaga wbudowana warstwe tekstowa OCR strona po stronie do pliku .txt
     ze znacznikami [STRONA N].
  2. Diagnozuje kazda strone: czy ma warstwe OCR (>= --min-znaki znakow),
     czy jest czystym skanem wymagajacym Gemini/Claude Vision.
  3. Zapisuje raport diagnostyczny raport_ocr_pdf.json.
  4. Opcjonalnie odpala 00_kontrola/narzedzia_mit/htr_search.py dla wyszukiwania
     rozmytego (PL + cyrylica) na wyciagnietych plikach tekstowych.
"""

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pymupdf  # PyMuPDF

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
MACIERZ_CSV = BASE_DIR / "macierz_nazwisk_i_baz.csv"
HTR_SEARCH_PY = BASE_DIR / "narzedzia_mit" / "htr_search.py"
DEFAULT_OUT = BASE_DIR.parent / "_tmp_roboczy" / "prasa_ocr"


def load_surnames_from_matrix(limit: int = 0) -> list[str]:
    if not MACIERZ_CSV.exists():
        return []
    names = []
    with open(MACIERZ_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            val = (row.get("Nazwisko") or row.get("nazwisko") or next(iter(row.values()), "")).strip()
            if val and val not in names:
                names.append(val)
    return names[:limit] if limit > 0 else names


def collect_pdfs(inp: Path) -> list[Path]:
    if inp.is_file() and inp.suffix.lower() == ".pdf":
        return [inp]
    if inp.is_dir():
        return sorted(p for p in inp.rglob("*.pdf"))
    return []


def scan_pdf(pdf_path: Path, out_dir: Path, min_chars: int) -> dict:
    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)
    ocr_pages = []
    scan_only_pages = []
    total_chars = 0
    chunks = []

    for idx, page in enumerate(doc, 1):
        txt = (page.get_text("text") or "").strip()
        n_chars = len(txt)
        total_chars += n_chars
        if n_chars >= min_chars:
            ocr_pages.append(idx)
        else:
            scan_only_pages.append(idx)
        chunks.append(f"\n[STRONA {idx} | znakow={n_chars}]\n{txt}\n")

    doc.close()

    safe_stem = "".join(c if c.isalnum() or c in "-_." else "_" for c in pdf_path.stem)
    txt_path = out_dir / f"{safe_stem}.txt"
    txt_path.write_text("".join(chunks), encoding="utf-8")

    if len(ocr_pages) == 0:
        status = "TYLKO_SKAN_WYMAGA_VISION"
    elif len(scan_only_pages) == 0:
        status = "MA_WARSTWE_OCR"
    else:
        status = "MIESZANY_CZESC_OCR"

    return {
        "pdf": str(pdf_path),
        "txt": str(txt_path),
        "status": status,
        "strony_razem": total_pages,
        "strony_z_ocr": len(ocr_pages),
        "strony_bez_ocr": scan_only_pages[:50],
        "znakow_razem": total_chars,
        "sr_znakow_na_strone": round(total_chars / total_pages, 1) if total_pages else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lokalny skaner PDF prasy (PyMuPDF + htr_search.py)")
    parser.add_argument("--input", required=True, help="Plik PDF lub katalog z plikami PDF")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Katalog wyjsciowy na pliki .txt i raport")
    parser.add_argument("--min-znaki", type=int, default=40, help="Minimalna liczba znakow na stronie, aby uznac ja za OCR")
    parser.add_argument("--szukaj", default="", help="Wzorzec nazwisk oddzielonych '|' do htr_search.py")
    parser.add_argument("--z-macierzy", action="store_true", help="Zaladuj nazwiska z macierz_nazwisk_i_baz.csv i uruchom htr_search.py")
    parser.add_argument("--limit-nazwisk", type=int, default=20, help="Limit nazwisk z macierzy dla jednego przebiegu (0 = wszystkie)")
    args = parser.parse_args()

    inp = Path(args.input)
    out_dir = Path(args.out)
    pdfs = collect_pdfs(inp)
    if not pdfs:
        print(f"[BLAD] Nie znaleziono plikow PDF w: {inp}", file=sys.stderr)
        return 1

    txt_dir = out_dir / "txt"
    txt_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for pdf in pdfs:
        info = scan_pdf(pdf, txt_dir, args.min_znaki)
        report.append(info)
        print(
            f"[{info['status']}] {pdf.name} | stron={info['strony_razem']} "
            f"(OCR={info['strony_z_ocr']}, bezOCR={len(info['strony_bez_ocr'])}) | "
            f"sr.znakow={info['sr_znakow_na_strone']}"
        )

    rep_path = out_dir / "raport_ocr_pdf.json"
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[RAPORT] Zapisano diagnoze ({len(report)} PDF) -> {rep_path}")

    terms_raw = args.szukaj.strip()
    term_list = [t.strip() for t in terms_raw.split("|") if t.strip()] if terms_raw else []
    if args.z_macierzy and not term_list:
        term_list = load_surnames_from_matrix(args.limit_nazwisk)
        print(f"[MACIERZ] Zaladowano {len(term_list)} nazwisk do wyszukiwania rozmytego.")

    if term_list and HTR_SEARCH_PY.exists():
        cmd = [sys.executable, str(HTR_SEARCH_PY), str(txt_dir)]
        for t in term_list:
            cmd.extend(["--term", t])
        cmd.append("--locations")
        print(f"[HTR_SEARCH] Uruchamiam htr_search.py dla {len(term_list)} terminow na {txt_dir}")
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.stdout:
            print(res.stdout[:4000])
        if res.returncode != 0 and res.stderr:
            print(f"[HTR_SEARCH STDERR] {res.stderr[:1000]}", file=sys.stderr)
            return res.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
