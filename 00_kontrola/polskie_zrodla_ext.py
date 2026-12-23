#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rozszerzenie zrodel polskich i srodkowoeuropejskich (oryginalna implementacja):
  - lubgens:           indeksy Lubgens (https://regestry.lubgens.eu/viewpage.php?page_id=1057)
  - genealogyindexer:  pelnotekstowe OCR GenealogyIndexer (https://genealogyindexer.org/)
  - diecezje:          lokalny katalog archiwow diecezjalnych (Krakow, Tarnow, Kielce, Lublin...)

UWAGA DOWODOWA:
  Wyniki indeksowe z Lubgens i GenealogyIndexer sa WYLACZNIE tropami P1 (do weryfikacji skanem).
  Skrypt stosuje uprzejme ograniczenie tempa (domyslnie 5 s miedzy zapytaniami HTTP)
  i nie zapisuje niczego do glownej bazy 04_baza_zweryfikowana/baza_osob_start.csv.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from bs4 import BeautifulSoup

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIECEZJE_CSV = os.path.join(BASE_DIR, "archiwa_diecezjalne_katalog.csv")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
_LAST_REQ_TS = 0.0


def polite_sleep(min_delay: float = 5.0) -> None:
    global _LAST_REQ_TS
    now = time.monotonic()
    elapsed = now - _LAST_REQ_TS
    if _LAST_REQ_TS > 0 and elapsed < min_delay:
        time.sleep(min_delay - elapsed)
    _LAST_REQ_TS = time.monotonic()


def http_post_form(url: str, params: dict[str, Any], delay: float = 5.0, timeout: int = 25) -> str:
    polite_sleep(delay)
    encoded = urllib.parse.urlencode(params, doseq=True).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        method="POST",
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pl-PL,pl;q=0.9,en-US;q=0.7,en;q=0.5",
            "Referer": url,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()


def save_output(rows: list[dict[str, Any]], out_path: str | None) -> None:
    if not out_path:
        return
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    ext = os.path.splitext(out_path)[1].lower()
    if ext == ".csv":
        if not rows:
            with open(out_path, "w", encoding="utf-8", newline="") as f:
                f.write("")
            return
        fieldnames = list(rows[0].keys())
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"[ZAPISANO] {len(rows)} wpisow -> {out_path}")


def cmd_lubgens(args: argparse.Namespace) -> int:
    url = "https://regestry.lubgens.eu/viewpage.php?page_id=1057"
    typy_set = {t.strip().lower() for t in (args.typy or "urodz,sluby,zgony").split(",") if t.strip()}
    params: dict[str, Any] = {
        "nazwisko": args.nazwisko,
        "imie": args.imie or "",
        "rok_od": args.rok_od or "",
        "rok_do": args.rok_do or "",
        "parafia": args.parafia or "",
        "wildmode": args.wildmode,
        "sort1": "5",
        "sort2": "1",
        "sort3": "3",
        "uwagi": "1",
    }
    if "urodz" in typy_set:
        params["urodz"] = "1"
    if "sluby" in typy_set:
        params["sluby"] = "1"
    if "zgony" in typy_set:
        params["zgony"] = "1"

    try:
        html_txt = http_post_form(url, params, delay=args.delay)
    except urllib.error.URLError as e:
        print(f"[BLAD HTTP] Lubgens: {e}", file=sys.stderr)
        return 1

    soup = BeautifulSoup(html_txt, "html.parser")
    results: list[dict[str, Any]] = []

    # Wybierz tabele wynikowe (wiersze z danymi maja zazwyczaj 4+ kolumny bez zagniezdzonych formularzy)
    for table in soup.find_all("table"):
        if table.find("form"):
            continue
        trs = table.find_all("tr")
        if len(trs) < 2:
            continue
        header_cells = [clean_ws(c.get_text(" ", strip=True)).lower() for c in trs[0].find_all(["th", "td"])]
        header_joined = " | ".join(header_cells)
        if not any(k in header_joined for k in ("rok", "parafia", "nazwisko", "imie", "imię", "akt")):
            continue

        for tr in trs[1:]:
            tds = tr.find_all("td")
            if len(tds) < 3:
                continue
            vals = [clean_ws(td.get_text(" ", strip=True)) for td in tds]
            if not any(vals):
                continue
            links = []
            for td in tds:
                for a in td.find_all("a", href=True):
                    href = a["href"]
                    if href.startswith("//"):
                        href = "https:" + href
                    elif href.startswith("/"):
                        href = "https://regestry.lubgens.eu" + href
                    elif not href.startswith("http"):
                        href = "https://regestry.lubgens.eu/" + href.lstrip("./")
                    links.append(href)
            row: dict[str, Any] = {
                "zrodlo": "Lubgens (P1 - wymaga skanu)",
                "kolumny": " | ".join(vals),
            }
            for i, col_name in enumerate(header_cells):
                if i < len(vals):
                    safe_key = re.sub(r"[^a-z0-9_]+", "_", col_name.replace("ą", "a").replace("ć", "c").replace("ę", "e").replace("ł", "l").replace("ń", "n").replace("ó", "o").replace("ś", "s").replace("ź", "z").replace("ż", "z")).strip("_") or f"kol_{i+1}"
                    row[safe_key] = vals[i]
            row["link"] = links[0] if links else ""
            results.append(row)
            if len(results) >= args.limit:
                break
        if results:
            break

    # Fallback: wyciagnij komunikat o liczbie wynikow lub braku wynikow
    body_text = clean_ws(soup.get_text(" ", strip=True))
    m_cnt = re.search(r"(Znaleziono|Wynik[oó]w|Brak wynik[oó]w)[^.]{0,80}", body_text, re.I)
    status_msg = m_cnt.group(0) if m_cnt else f"HTML {len(html_txt)} bajtow"

    print(f"[LUBGENS] Zapytanie='{args.nazwisko}' | Status: {status_msg} | Sparsowano: {len(results)} wierszy (limit {args.limit})")
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['kolumny']}" + (f" [{r['link']}]" if r.get("link") else ""))

    if args.save_raw:
        with open(args.save_raw, "w", encoding="utf-8") as f:
            f.write(html_txt)
        print(f"[RAW] Zapisano surowy HTML -> {args.save_raw}")

    save_output(results, args.out)
    return 0


def cmd_genealogyindexer(args: argparse.Namespace) -> int:
    url = "https://genealogyindexer.org/"
    params: dict[str, Any] = {
        "term": args.term,
        "search": "1",
        "scope": args.scope,
        "match": args.match,
        "sort": "dist",
        "collection": args.collection,
        "date": args.date,
        "transliteration": args.transliteration,
    }
    try:
        html_txt = http_post_form(url, params, delay=args.delay)
    except urllib.error.URLError as e:
        print(f"[BLAD HTTP] GenealogyIndexer: {e}", file=sys.stderr)
        return 1

    soup = BeautifulSoup(html_txt, "html.parser")
    results: list[dict[str, Any]] = []

    # Parsuj glowna liste wynikow (ol.pl-0 > li: h2 > a + span.i_num + div.snippet)
    seen_keys: set[str] = set()
    for li in soup.select("ol.pl-0 > li"):
        a = li.select_one("h2 a[href]")
        if not a:
            continue
        href = a["href"]
        full_url = href if href.startswith("http") else urllib.parse.urljoin(url, href)
        title = clean_ws(a.get_text(" ", strip=True))
        img_el = li.select_one("span.i_num")
        img_num = clean_ws(img_el.get_text(" ", strip=True)) if img_el else ""
        snip_el = li.select_one("div.snippet")
        if snip_el:
            full_snip = clean_ws(snip_el.get_text(" ", strip=True))
            hl = snip_el.select_one("span.hl")
            if hl:
                hl_txt = clean_ws(hl.get_text(" ", strip=True))
                pos = full_snip.lower().find(hl_txt.lower()) if hl_txt else -1
                if pos >= 0:
                    s_start = max(0, pos - 160)
                    s_end = min(len(full_snip), pos + len(hl_txt) + 220)
                    snippet = ("... " if s_start > 0 else "") + full_snip[s_start:s_end] + (" ..." if s_end < len(full_snip) else "")
                else:
                    snippet = full_snip[:380]
            else:
                snippet = full_snip[:380]
        else:
            snippet = ""
        dedup_key = f"{full_url}|{title[:40]}"
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        results.append({
            "zrodlo": "GenealogyIndexer (P1 - wymaga skanu)",
            "tytul": title,
            "strona_obraz": img_num,
            "link": full_url,
            "fragment": snippet[:380],
        })
        if len(results) >= args.limit:
            break

    # Wyciagnij liczbe wynikow i wybrane filtry geograficzne
    cnt_msg = ""
    for el in soup.find_all(["div", "p", "span"]):
        t = clean_ws(el.get_text(" ", strip=True))
        if t.startswith("Matches Found:") and len(t) < 60:
            cnt_msg = t
            break
    status_msg = cnt_msg or f"HTML {len(html_txt)} bajtow"

    scopes = []
    seen_sc: set[str] = set()
    for btn in soup.select("button.filter"):
        txt = clean_ws(btn.get_text(" ", strip=True))
        val = btn.get("value") or ""
        if any(k in txt for k in ("Poland", "Galicia", "Krak", "Warsaw", "Lublin", "Kielce")):
            lbl = f"{txt} [scope={val}]"
            if lbl not in seen_sc:
                seen_sc.add(lbl)
                scopes.append(lbl)

    print(f"[GENEALOGYINDEXER] Zapytanie='{args.term}' | scope={args.scope} | Status: {status_msg} | Sparsowano: {len(results)} wynikow (limit {args.limit})")
    if scopes:
        print("  Regiony PL/Galicja: " + ", ".join(scopes[:8]))
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['tytul']} ({r['strona_obraz']}) -> {r['link']}")
        print(f"     {r['fragment'][:200]}")

    if args.save_raw:
        with open(args.save_raw, "w", encoding="utf-8") as f:
            f.write(html_txt)
        print(f"[RAW] Zapisano surowy HTML -> {args.save_raw}")

    save_output(results, args.out)
    return 0


def cmd_diecezje(args: argparse.Namespace) -> int:
    if not os.path.exists(DIECEZJE_CSV):
        print(f"[BLAD] Brak katalogu: {DIECEZJE_CSV}", file=sys.stderr)
        return 1
    q = (args.szukaj or "").strip().lower()
    rows = []
    with open(DIECEZJE_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            blob = " ".join(str(v) for v in row.values()).lower()
            if not q or q in blob:
                rows.append(row)
    print(f"[ARCHIWA DIECEZJALNE] Filtr='{args.szukaj or '*'}' | Trafien: {len(rows)}")
    for r in rows:
        print(f"  {r['ID']} | {r['Nazwa_archiwum']} ({r['Diecezja']})")
        print(f"    Region: {r['Region_kluczowy']} | URL: {r['URL']}")
        print(f"    Kontakt: {r['Kontakt_kwerendy']}")
        print(f"    Zakres: {r['Zakres_parafii_i_uwagi']}")
        print(f"    Procedura: {r['Procedura']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Rozszerzenie zrodel polskich (Lubgens, GenealogyIndexer, diecezje)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lub = sub.add_parser("lubgens", help="Szukaj w indeksach Lubgens (regestry.lubgens.eu)")
    p_lub.add_argument("--nazwisko", required=True)
    p_lub.add_argument("--imie", default="")
    p_lub.add_argument("--rok-od", default="")
    p_lub.add_argument("--rok-do", default="")
    p_lub.add_argument("--parafia", default="")
    p_lub.add_argument("--typy", default="urodz,sluby,zgony")
    p_lub.add_argument("--wildmode", default="2", choices=["1", "2", "3"], help="1=poczatek, 2=dokladnie, 3=w srodku")
    p_lub.add_argument("--limit", type=int, default=30)
    p_lub.add_argument("--delay", type=float, default=5.0)
    p_lub.add_argument("--out", default="")
    p_lub.add_argument("--save-raw", default="")
    p_lub.set_defaults(func=cmd_lubgens)

    p_gi = sub.add_parser("genealogyindexer", help="Szukaj w OCR GenealogyIndexer.org")
    p_gi.add_argument("--term", required=True)
    p_gi.add_argument("--scope", default="any")
    p_gi.add_argument("--match", default="regular", choices=["regular", "dm", "ocr"])
    p_gi.add_argument("--collection", default="any")
    p_gi.add_argument("--date", default="any")
    p_gi.add_argument("--transliteration", default="none", choices=["none", "addcyr", "addall", "addheb", "onlycyr"])
    p_gi.add_argument("--limit", type=int, default=20)
    p_gi.add_argument("--delay", type=float, default=5.0)
    p_gi.add_argument("--out", default="")
    p_gi.add_argument("--save-raw", default="")
    p_gi.set_defaults(func=cmd_genealogyindexer)

    p_diec = sub.add_parser("diecezje", help="Przeszukaj katalog archiwow diecezjalnych")
    p_diec.add_argument("--szukaj", default="")
    p_diec.set_defaults(func=cmd_diecezje)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
