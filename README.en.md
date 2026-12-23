# Building a Local AI Genealogy Workshop for Polish & Central European Research

[Wersja polska (README.md)](./README.md) | License: MIT

Most people make one fundamental mistake when doing genealogy with AI: they open a chat window and ask "find my ancestors from parish X." The model hallucinates dates, invents children, or merges unrelated people who share the same name.

In Central and Eastern European genealogy (Polish partitions, 19th-century Cyrillic and Latin parish registers, Austrian Galician records, wartime gaps, and minimal OCR), chat-only prompting fails quickly. This starter kit treats AI as a junior archivist working inside a local folder on your computer. It queries real archive MCP servers, reads high-resolution scans of handwritten records, and follows a strict evidentiary charter (`AGENTS.md`). You remain the editor-in-chief who decides what enters the main tree.

```mermaid
flowchart LR
    A["baza_osob_start.csv (known ancestors)"] --> B["4 MCP servers + Polish tools"]
    B --> C["poczekalnia_poszlak.csv (P0-P3 staging)"]
    C --> D["Scans + Transcripts + Blind 2nd reader"]
    D --> E["audyt_i_walidacja.py (biology, dupes, privacy)"]
    E --> F["GEDCOM 5.5.1 / family exports"]
```

This workflow has been battle-tested in practice to build a 400+ person database with over 85% of records cross-verified by at least two independent primary sources, hundreds of original scans stored locally, zero silent duplicates, and a separate historical context log.

---

## 1. Core Design ("Zero Hallucination" System)

Quality comes from three simple guardrails:

1) P0-P3 evidentiary confidence scale for every person:
- P0: raw lead or hypothesis (online trees on Geni/MyHeritage, family memory without a document).
- P1: secondary index (Geneteka, Lubgens, cemetery index, military/IPN database without an original scan saved locally).
- P2: scan-confirmed (original parish record scan, full civil registry copy from USC, or gravestone photo stored in `03_skany_do_tlumaczenia/`).
- P3: cross-verified (minimum two independent primary sources, e.g., baptism + marriage or marriage + death; an index entry and a scan of the same record count as one source, not two).

2) Lead quarantine staging file (hard gate before the main database):
No discovery from the web or an archive index goes straight into the main CSV. Every lead lands first in `00_kontrola/poczekalnia_poszlak.csv`. Rejected leads and collateral lines stay there with a short rationale so you never waste time re-checking the same dead end a month later.

3) Negative memory (you log empty checks too):
Alongside the person database, you keep four lightweight control logs:
- source coverage matrix (`00_kontrola/matryca_zrodel.csv`) - parishes and years marked ZAKONCZONE, CZESCIOWO, WYMAGA_RECZNIE, NIE_SPRAWDZONO,
- person search log (`00_kontrola/dziennik_poszukiwan_osob.csv`) - logs empty checks as well (PUSTO, LUKA_W_KSIEDZE, CZESCIOWO, WYMAGA_WNIOSKU),
- scan transcription registry (`00_kontrola/transkrypcje_skanow.csv`) - literal transcription separated from research conclusions, dual dates (Julian / Gregorian for Russian Poland), house number, and margin notes,
- historical curiosities log (`00_kontrola/rejestr_ciekawostek.csv`) - press clippings, military records, censuses, and historical context kept separate from hard vital records.

---

## 2. Step-by-Step Research Workflow

1) Seed your tree: enter 5-15 known relatives (parents, grandparents, great-grandparents) from family papers and grave photos into `04_baza_zweryfikowana/baza_osob_start.csv`.
2) Check index coverage first: before searching a surname in Geneteka, run `geneteka_coverage` to see which years are actually indexed for that parish. No hit outside that range means "unindexed" (`CZESCIOWO`), not "record missing" (`PUSTO`).
3) Secondary queries: the agent searches Geneteka, Lubgens, GenealogyIndexer, cemetery databases, FamilySearch, digital press, WWI casualty lists (GWAR), and IPN. All hits are logged strictly in `poczekalnia_poszlak.csv` as P1.
4) Fetch originals: download scans from Skanoteka (`00_kontrola/pobierz_skanoteka.py`), Szukaj w Archiwach, or FamilySearch. For unindexed books, narrow the year via bisection (`--bisekcja`) or build contact sheets (`scan_montage.py`). For 20th-century Polish civil records ordered via gov.pl, always request the full extract ("odpis zupełny", 33 PLN) instead of the short form ("odpis skrócony", 22 PLN) so you get margin notes and full parent details.
5) Multimodal paleography: large scans (>1.5 MB) are split into halves by `00_kontrola/przygotuj_skan_do_odczytu.py` (`--polowa lewa` / `prawa`) so the vision model sees every Cyrillic or Latin letter at full clarity. If an act breaks across pages, always download the next page with witnesses and signatures.
6) Automated audit: `00_kontrola/audyt_i_walidacja.py` checks database integrity, parent-child age anomalies (outside 17-55 years), duplicate persons, binary scan duplicates (SHA-256), potentially living individuals prior to publishing, and regenerates the open gaps list and control report.
7) One-command GEDCOM export: `00_kontrola/eksport_gedcom.py` (with `--ukryj-zyjacych` to redact potentially living people) generates a clean GEDCOM 5.5.1 file ready for MyHeritage, Ancestry, Geneanet, or Geni.

---

## 3. Setup (Google Antigravity & OpenAI Codex)

This kit runs locally inside an agentic AI environment that can read/write files, execute CLI tools, and connect to MCP servers. The exact same folder, `AGENTS.md`, Python scripts, and 4 MCP servers work in both Google Antigravity and OpenAI Codex.

| Criterion | Google Antigravity | OpenAI Codex (CLI / App / IDE) |
| :--- | :--- | :--- |
| **Project rules file** | `AGENTS.md` (same file) | `AGENTS.md` (same file) |
| **MCP config file** | `~/.gemini/config/mcp_config.json` | `~/.codex/config.toml` |
| **Handwritten scan workflow** | More comfortable (App/IDE UI, strong Cyrillic/Latin reading) | Works, slightly less convenient in pure CLI |
| **Learning curve** | Lower for non-programmers | Higher (terminal + TOML) |
| **Best pick** | Default starting point | If you already use ChatGPT Plus/Pro & Codex |

### Step 1: Prerequisites
- Google Antigravity (recommended) or OpenAI Codex.
- Python 3.11+ (on Windows, check "Add python.exe to PATH").
- Optional: Node.js (if you later attach Chrome DevTools MCP).

### Step 2: Install MCP Servers & Libraries

Four free MCP servers do the heavy lifting:
- `polish-archives-mcp` - Geneteka with year coverage, Poznań Project, BaSIA, and Szukaj w Archiwach scan download (`github.com/ianderso/polish-archives-mcp`).
- `familysearch-mcp` - historical place gazetteer, collection/microfilm catalog; works partially even without an API token (`github.com/ianderso/familysearch-mcp`).
- `genealogy-mcp` - Julian/Gregorian calendar conversion, church feast dates, surname variants, match checking, and 170+ archive guides (`github.com/igormel81/genealogy-mcp`).
- `zrodla-cyfrowe` - remote MCP server at `https://zrodlacyfrowe.pl/mcp` for full-text search of transcribed books, directories, and Polona (zero local setup).

Run the installer script in `konfiguracja_mcp/` (creates an isolated venv, installs the 3 local MCP servers plus `pillow`, `beautifulsoup4`, and `pymupdf`):

Windows (PowerShell):
```powershell
cd C:\path\to\Genealogia_AI_Starter_Kit
.\konfiguracja_mcp\setup_mcp.ps1
```
Default install dir: `C:\Genealogia_MCP` (override with `-InstallDir`).

macOS / Linux:
```bash
cd /path/to/Genealogia_AI_Starter_Kit
bash ./konfiguracja_mcp/setup_mcp.sh
```
Default install dir: `$HOME/Genealogia_MCP`.

### Step 3: Register the MCP Servers

Replace `twoj_email@domena.pl` with your real contact email (archives require it in the User-Agent header) and verify the paths match Step 2.

- For Google Antigravity: copy `konfiguracja_mcp/mcp_config.antigravity.example.json` into `~/.gemini/config/mcp_config.json` (on macOS/Linux adjust `.exe` paths to `venv/bin/...`), then restart Antigravity.
- For OpenAI Codex: copy `konfiguracja_mcp/config.codex.example.toml` into `~/.codex/config.toml` and verify with `codex mcp list` (or `/mcp` inside a session).

### Step 4: Repository Layout & Tool Inventory

- `AGENTS.md` - core evidence rules and CLI cheat sheet read automatically by Antigravity and Codex.
- `00_kontrola/` - control registries and Python utilities:
  - `poczekalnia_poszlak.csv` - staging gate for all new leads and rejections,
  - `dziennik_poszukiwan_osob.csv` - positive and negative search log,
  - `matryca_zrodel.csv` - parish and year coverage matrix,
  - `katalog_baz_i_zrodel.csv` - map of 32 Polish and international genealogy databases,
  - `archiwa_diecezjalne_katalog.csv` - directory of 12 major Polish diocesan archives,
  - `transkrypcje_skanow.csv` - text registry of transcribed scans,
  - `rejestr_ciekawostek.csv` - historical context log (press, military, censuses),
  - `zadania_i_luki.csv` and `RAPORT_KONTROLNY.md` - auto-generated by the audit script,
  - `audyt_i_walidacja.py` - biology validator (17-55 years), duplicate/SHA-256 detector, living-person report, and staging promotion (`--zatwierdz-poszlaki`),
  - `podglad.py` - lightweight CSV filtering without blowing up LLM context,
  - `indeks_skanow.py` - scan transcription lookup and registration,
  - `przygotuj_skan_do_odczytu.py` - split/downscale large scans (>1.5 MB) for crisp vision reads,
  - `pobierz_skanoteka.py` - Skanoteka downloader with `--skorowidz` and `--bisekcja`,
  - `polskie_zrodla_ext.py` - Polish source extensions: Lubgens, GenealogyIndexer, and diocesan archive lookup,
  - `prasa_pdf_skaner.py` - local PDF press/print scanner using PyMuPDF + fuzzy search via `htr_search.py`,
  - `eksport_gedcom.py` - GEDCOM 5.5.1 exporter (`--ukryj-zyjacych` redacts living individuals),
  - `narzedzia_mit/` - bundled MIT-licensed utilities: `table_index.py`, `scan_montage.py`, `htr_search.py`, `gwar.py`, `evidence_crop.py`, `coverage_checklist.py`, `evidence_audit.py`, `gedcom_check.py`, plus `evals/` (agent QA scenarios) and `references/` (Galicia, WWI, IIIF guides).
- `01_dane_zrodlowe/`, `02_surowe_wyniki/`, `03_skany_do_tlumaczenia/` - private local folders (git-ignored by default).
- `04_baza_zweryfikowana/` - main `baza_osob_start.csv` (ships with 3 fictional Kowalski/Nowak examples to replace).
- `konfiguracja_mcp/` - installers and example configs for Antigravity and Codex.

### Step 5: Seed Data & Starter Prompt

1) Open `04_baza_zweryfikowana/baza_osob_start.csv` (UTF-8, semicolon-delimited) and replace the 3 fictional sample rows with 5-10 known ancestors. Clear the sample rows in the CSV logs under `00_kontrola/` while keeping their headers.
2) Open the folder in Google Antigravity or run `codex` inside it.
3) Paste this starter prompt:

```text
Read AGENTS.md and 04_baza_zweryfikowana/baza_osob_start.csv.
1. Run `python 00_kontrola/audyt_i_walidacja.py` and confirm the environment works cleanly.
2. For the parishes and towns of my ancestors, check index coverage first in Geneteka (`geneteka_coverage` via `polish-archives`) and the FamilySearch gazetteer (`search_places_at_date` using Polish diacritics), and log results in `00_kontrola/matryca_zrodel.csv`.
3. Start researching from the oldest generation in my seed file. Log every found lead strictly in `00_kontrola/poczekalnia_poszlak.csv` as P1, and record every check (including empty ones) in `00_kontrola/dziennik_poszukiwan_osob.csv`.
4. Finish with a concise table: what was found, remaining gaps, and which scans to fetch next (or which full USC extracts to order).
```

---

## 4. Archival Pitfalls & Anti-Hallucination Rules

1) Maiden name (`z d.`) is not a former husband's surname (`1v.`) - confusing the two creates bogus family branches.
2) Missing from an index does not mean missing from the book - always check `geneteka_coverage` first and bisect unindexed years.
3) In Russian Poland (1868-1915), Cyrillic frequently mangles Polish surnames (`Sz/S/Cz`, `ę/ą`, `ó/u/o`) and uses the Julian calendar (+12 days in the 19th c., +13 days in the 20th c.) - record dual dates and search by whole parish/volost (`gwar.py volost`).
4) In Austrian Galicia, the house number (`Hausnummer`) is your primary anchor to separate two identically named families in the same village.
5) Blind Second Reader: for hard 19th-century Cyrillic or Latin handwriting, run a second independent transcription without hinting the expected surname or date, forcing `[nieczytelne]` instead of guessing.
6) Adjacent pages & reverse side: whenever you find a record, also check the previous page, next page, and reverse side of the sheet (catches twins, corrections, same-week siblings, and margin notes).
7) No generative face reconstruction: on old family photos, only cropping and contrast adjustments are allowed - never AI colorization or hallucinated facial features.
8) Fresh-Reader QA: before sharing a family website or book, run a zero-context readability and privacy check assuming the reader knows no genealogy jargon.
9) Treat online trees (Geni/MyHeritage) strictly as P0 hints, and only attach military or IPN files when father's name, birth year, and county/town all match.

Note: `AGENTS.md` and CSV headers/scripts use Polish terminology because Polish parish and state archive records use those terms directly; your AI agent handles Polish/English seamlessly in conversation.

---

## 5. Privacy, Anti-Bot Policy & License

- Privacy & `.gitignore`: the included `.gitignore` blocks personal scans, raw dumps, and exports inside `01_dane_zrodlowe/`, `02_surowe_wyniki/`, `03_skany_do_tlumaczenia/`, plus `.ged`, `.zip`, and `.html` files in `04_baza_zweryfikowana/`. Never commit data about living relatives or document ID numbers.
- No bot-check bypass: this kit never bypasses CAPTCHAs or anti-bot gates (e.g., on Szukaj w Archiwach). If an archive page presents a check, open it manually in your browser.
- As-is template: provided free as-is for the genealogy community. Bug reports and PRs adding regional Polish or CEE sources are welcome.
- License & credits: MIT License (`LICENSE`). Bundled third-party MIT scripts under `00_kontrola/narzedzia_mit/` keep their original licenses (`LICENSE_sliday.txt` for `sliday/genealogy-research`, `LICENSE_DenisSergeevitch.txt` for `DenisSergeevitch/ex-ussr-kinship-research`). Works seamlessly with `polish-archives-mcp`, `familysearch-mcp`, `genealogy-mcp`, and `zrodla-cyfrowe`.
