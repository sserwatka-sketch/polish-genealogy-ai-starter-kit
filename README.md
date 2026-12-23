# Jak zbudować lokalny warsztat genealogiczny z AI (koncept, proces i ustawienie od zera)

[English version (README.en.md)](./README.en.md) | Licencja: MIT

Większość osób robi w genealogii z AI jeden podstawowy błąd: otwiera okno czatu i pisze "znajdź moich przodków z gminy X". Model wtedy halucynuje, zmyśla daty albo miesza imienników.

W tym podejściu AI nie jest encyklopedią, tylko młodszym archiwistą, który pracuje w lokalnym folderze na Twoim dysku, odpytuje archiwa przez serwery MCP, umie czytać stare skany (łacina, cyrylica, gotyk) i trzyma się sztywnego regulaminu dowodowego (`AGENTS.md`). Ty jesteś redaktorem naczelnym i decydujesz, co trafia do drzewa.

```mermaid
flowchart LR
    A["baza_osob_start.csv (znani przodkowie)"] --> B["4 serwery MCP + narzedzia PL"]
    B --> C["poczekalnia_poszlak.csv (bramka P0-P3)"]
    C --> D["Skany + Transkrypcje + Slepy drugi czytelnik"]
    D --> E["audyt_i_walidacja.py (biologia, duplikaty, prywatnosc)"]
    E --> F["GEDCOM 5.5.1 / eksporty rodzinne"]
```

Z takiego systemu da się w praktyce zbudować bazę ponad 400 osób, w której ponad 85% rekordów jest zamkniętych krzyżowo minimum dwoma niezależnymi źródłami pierwotnymi, z setkami oryginalnych skanów metryk na dysku, bez duplikatów i z osobnym rejestrem historii z epoki.

Ten przewodnik jest sparowany z gotową paczką `Genealogia_AI_Starter_Kit` - wrzucasz swoich przodków do jednego pliku CSV, podpinasz serwery MCP i od razu ruszasz.

---

## 1. Główne założenia (system "zero halucynacji")

Cała jakość bierze się z trzech prostych zasad:

1) Skala pewności dowodowej P0-P3 dla każdej osoby:
- P0: surowy trop lub hipoteza (drzewa z Geni/MyHeritage, pamięć rodzinna bez dokumentu).
- P1: indeks wtórny (wpis w Genetece, bazie cmentarnej, IPN - bez oryginalnego skanu na dysku).
- P2: potwierdzone skanem (oryginalny akt metrykalny, odpis z USC, zdjęcie nagrobka w `03_skany_do_tlumaczenia/`).
- P3: zamknięte krzyżowo (minimum dwa niezależne źródła pierwotne, np. chrzest + ślub albo ślub + zgon; indeks i skan tego samego aktu nie są dwoma niezależnymi źródłami).

2) Poczekalnia poszlak (twarda bramka przed bazą):
Żaden nowy trop z internetu ani z baz archiwalnych nie trafia od razu do bazy głównej. Wszystko ląduje najpierw w osobnym pliku `00_kontrola/poczekalnia_poszlak.csv`. Zostają tam też odrzucone tropy i linie boczne z krótkim uzasadnieniem, dzięki czemu za miesiąc nie sprawdzasz drugi raz tej samej ślepej uliczki.

3) Pamięć negatywna (zapisujesz też puste sprawdzenia):
Oprócz bazy osób utrzymujesz cztery proste rejestry kontrolne:
- matrycę źródeł (`00_kontrola/matryca_zrodel.csv`) - parafie i roczniki ze statusem ZAKONCZONE, CZESCIOWO, WYMAGA_RECZNIE, NIE_SPRAWDZONO,
- dziennik poszukiwań osób (`00_kontrola/dziennik_poszukiwan_osob.csv`) - gdzie logujesz też puste sprawdzenia (PUSTO, LUKA_W_KSIEDZE, CZESCIOWO, WYMAGA_WNIOSKU),
- rejestr odczytanych skanów (`00_kontrola/transkrypcje_skanow.csv`) - literalna transkrypcja oddzielona od wniosków badawczych, podwójna data (stary i nowy styl dla zaboru rosyjskiego), numer domu i przypiski marginesowe,
- rejestr ciekawostek historycznych (`00_kontrola/rejestr_ciekawostek.csv`) - wycinki prasowe, wojsko, spisy, tabele likwidacyjne oddzielone od twardych metryk.

---

## 2. Proces badawczy krok po kroku

1) Fundament: wpisujesz 5-15 znanych osób (rodzice, dziadkowie, pradziadkowie) z domowych papierów i zdjęć nagrobków do `04_baza_zweryfikowana/baza_osob_start.csv`.
2) Pokrycie źródeł: zanim zaczniesz szukać nazwiska w Genetece, sprawdzasz przez `geneteka_coverage`, jakie roczniki w danej parafii są w ogóle zindeksowane. Brak wyniku poza tym zakresem to "niezindeksowane" (`CZESCIOWO`), a nie "brak aktu" (`PUSTO`).
3) Kwerendy wtórne: agent przeszukuje Genetekę, bazy cmentarne, FamilySearch, prasę cyfrową (FBC, Polona, biblioteki regionalne, ANNO), listy strat z I WŚ (GWAR) i IPN. Wszystkie znaleziska zapisuje wyłącznie w `poczekalnia_poszlak.csv` jako P1.
4) Oryginały: pobierasz skany ze Skanoteki (`00_kontrola/pobierz_skanoteka.py`), Szukaj w Archiwach albo FamilySearch. Jeśli księga nie ma indeksu, agent zawęża rocznik metodą bisekcji (`--bisekcja`) albo składa arkusze kontaktowe ze skanów. Dla XX w. składasz wnioski do USC przez gov.pl - zawsze o odpis zupełny (33 zł), nigdy skrócony (22 zł), bo tylko zupełny zawiera pełną treść aktu ze wzmiankami dodatkowymi.
5) Odczyt paleograficzny przez multimodalne AI: duże skany (>1,5 MB) skrypt `00_kontrola/przygotuj_skan_do_odczytu.py` tnie na połówki (`--polowa lewa` / `prawa`), żeby model widział każdy znak w cyrylicy czy łacinie bez straty rozdzielczości. Jeśli akt urywa się u dołu strony, zawsze pobierasz też kolejną stronę ze świadkami i podpisami.
6) Automatyczny audyt: skrypt `00_kontrola/audyt_i_walidacja.py` sprawdza spójność bazy, anomalie wieku rodzic-dziecko (poza 17-55 lat), duplikaty osób, duplikaty binarne skanów (SHA-256), listę osób potencjalnie żyjących przed publikacją oraz generuje listę otwartych luk i raport kontrolny.
7) Eksport jednym poleceniem: z tej samej czystej bazy CSV generujesz poprawny plik GEDCOM 5.5.1 (`00_kontrola/eksport_gedcom.py`, z opcją `--ukryj-zyjacych`), który możesz wgrać do MyHeritage, Ancestry, Geneanet albo Geni.

---

## 3. Ustawienie narzędzia krok po kroku (Antigravity i OpenAI Codex)

Ten zestaw nie jest zamkniętą aplikacją w przeglądarce. Działa lokalnie na Twoim komputerze w środowisku agentowym AI, które potrafi czytać/zapisywać pliki, uruchamiać komendy i łączyć się z serwerami MCP. Ten sam folder, ten sam plik `AGENTS.md`, te same skrypty i te same 4 serwery MCP działają identycznie w Google Antigravity oraz w OpenAI Codex - różni się wyłącznie plik, w którym rejestrujesz serwery MCP.

### Wybór narzędzia: Google Antigravity vs OpenAI Codex

| Kryterium | Google Antigravity | OpenAI Codex (CLI / App / IDE) |
| :--- | :--- | :--- |
| **Plik zasad w projekcie** | `AGENTS.md` (ten sam plik) | `AGENTS.md` (ten sam plik) |
| **Konfiguracja MCP** | `~/.gemini/config/mcp_config.json` (albo menu MCP w aplikacji) | `~/.codex/config.toml` (albo komenda `codex mcp add`) |
| **Praca ze skanami metryk** | Wygodniejsza (natywne App/IDE, świetny odczyt cyrylicy i łaciny) | Działa, ale mniej wygodne w czystym CLI |
| **Próg wejścia** | Niższy dla osoby nietechnicznej | Wyższy (terminal + plik TOML) |
| **Kiedy wybrać** | Domyślny wybór na start | Gdy już płacisz za ChatGPT Plus/Pro i pracujesz w Codexie |

### Krok 1: Wymagania bazowe
- Zainstalowane jedno ze środowisk: Google Antigravity (zalecane) albo OpenAI Codex (CLI / Desktop / rozszerzenie IDE).
- Python 3.11+ (na Windows przy instalacji koniecznie zaznacz "Add python.exe to PATH").
- Opcjonalnie Node.js (jeśli później zechcesz podpiąć sterowanie przeglądarką przez Chrome DevTools MCP).

### Krok 2: Instalacja serwerów MCP i bibliotek (gotowy skrypt)

Największą przewagą tego warsztatu są cztery darmowe serwery MCP (dzięki którym AI bezpośrednio odpytuje archiwa i narzędzia pomocnicze zamiast zgadywać):
- `polish-archives-mcp` - Geneteka z listą pokrycia roczników, Poznań Project, BaSIA oraz pobieranie skanów z Szukaj w Archiwach (`github.com/ianderso/polish-archives-mcp`).
- `familysearch-mcp` - historyczny gazetteer miejsc, katalog kolekcji i mikrofilmów, działa częściowo nawet bez tokena API (`github.com/ianderso/familysearch-mcp`).
- `genealogy-mcp` - kalendarz juliański/gregoriański, daty świąt kościelnych, warianty nazwisk, dopasowywanie osób i baza 187 archiwów (`github.com/igormel81/genealogy-mcp`).
- `zrodla-cyfrowe` - zdalny serwer MCP pod adresem `https://zrodlacyfrowe.pl/mcp` (pełnotekstowe wyszukiwanie w transkrypcjach ksiąg, księgach adresowych i Polonie; zero instalacji lokalnej).

W folderze `konfiguracja_mcp/` masz gotowe skrypty instalacyjne, które tworzą izolowane środowisko Python, instalują 3 lokalne pakiety MCP oraz `pillow`, `beautifulsoup4` i `pymupdf` (wymagane przez skrypty cięcia skanów, Skanoteki i skanera PDF prasy), a także zakładają potrzebne katalogi robocze.

Na Windows (PowerShell):
```powershell
cd C:\sciezka\do\Genealogia_AI_Starter_Kit
.\konfiguracja_mcp\setup_mcp.ps1
```
Domyślnie skrypt instaluje serwery w `C:\Genealogia_MCP` (możesz zmienić parametr `-InstallDir`).

Na macOS / Linux:
```bash
cd /sciezka/do/Genealogia_AI_Starter_Kit
bash ./konfiguracja_mcp/setup_mcp.sh
```
Domyślnie skrypt instaluje serwery w `$HOME/Genealogia_MCP`.

### Krok 3: Podpięcie serwerów MCP (wybierz swoje narzędzie)

W obu przypadkach zamień `twoj_email@domena.pl` na swój prawdziwy adres e-mail (archiwa wymagają kontaktu w nagłówku User-Agent) oraz upewnij się, że ścieżki pasują do katalogu z Kroku 2.

#### Wariant A: Google Antigravity (zalecane)
W aplikacji otwórz panel agenta, kliknij menu `...` -> `MCP Servers` -> `Manage MCP Servers` -> `View raw config` (lub edytuj bezpośrednio `~/.gemini/config/mcp_config.json`; na Windows: `C:\Users\<TwojaNazwa>\.gemini\config\mcp_config.json`). Gotowy wzór leży też w `konfiguracja_mcp/mcp_config.antigravity.example.json`:

```json
{
  "mcpServers": {
    "zrodla-cyfrowe": {
      "url": "https://zrodlacyfrowe.pl/mcp"
    },
    "polish-archives": {
      "command": "C:\\Genealogia_MCP\\venv\\Scripts\\polish-archives-mcp.exe",
      "args": [],
      "env": {
        "POLISH_ARCHIVES_DOWNLOAD_DIR": "C:\\Genealogia_MCP\\swa_pobrane",
        "POLISH_ARCHIVES_CACHE_DIR": "C:\\Genealogia_MCP\\cache_polish_archives",
        "POLISH_ARCHIVES_CONTACT": "twoj_email@domena.pl"
      }
    },
    "familysearch": {
      "command": "C:\\Genealogia_MCP\\venv\\Scripts\\familysearch-mcp.exe",
      "args": []
    },
    "genealogy": {
      "command": "C:\\Genealogia_MCP\\venv\\Scripts\\genealogy-mcp.exe",
      "args": [],
      "env": {
        "GENEALOGY_MCP_HOME": "C:\\Genealogia_MCP\\projekty",
        "GENEALOGY_MCP_SITE_BUILD": "0"
      }
    }
  }
}
```
Na macOS/Linux zamień ścieżki typu `C:\\Genealogia_MCP\\venv\\Scripts\\*.exe` na `/Users/<TwojaNazwa>/Genealogia_MCP/venv/bin/polish-archives-mcp` (itd.). Po zapisaniu zrestartuj Antigravity i sprawdź, czy wszystkie 4 serwery są aktywne.

#### Wariant B: OpenAI Codex (CLI / Desktop / rozszerzenie IDE)
Edytuj plik `~/.codex/config.toml` (na Windows: `C:\Users\<TwojaNazwa>\.codex\config.toml`) i wklej zawartość `konfiguracja_mcp/config.codex.example.toml`:

```toml
[mcp_servers.zrodla_cyfrowe]
url = "https://zrodlacyfrowe.pl/mcp"

[mcp_servers.polish_archives]
command = "C:\\Genealogia_MCP\\venv\\Scripts\\polish-archives-mcp.exe"
args = []
[mcp_servers.polish_archives.env]
POLISH_ARCHIVES_DOWNLOAD_DIR = "C:\\Genealogia_MCP\\swa_pobrane"
POLISH_ARCHIVES_CACHE_DIR = "C:\\Genealogia_MCP\\cache_polish_archives"
POLISH_ARCHIVES_CONTACT = "twoj_email@domena.pl"

[mcp_servers.familysearch]
command = "C:\\Genealogia_MCP\\venv\\Scripts\\familysearch-mcp.exe"
args = []

[mcp_servers.genealogy]
command = "C:\\Genealogia_MCP\\venv\\Scripts\\genealogy-mcp.exe"
args = []
[mcp_servers.genealogy.env]
GENEALOGY_MCP_HOME = "C:\\Genealogia_MCP\\projekty"
GENEALOGY_MCP_SITE_BUILD = "0"
```
Na macOS/Linux podaj ścieżki z `venv/bin/...`. Po zapisaniu sprawdź w terminalu komendę `codex mcp list` (albo wpisz `/mcp` wewnątrz sesji Codexa). Wszystkie 4 serwery powinny się zgłosić.

### Krok 4: Struktura folderów i narzędzia w paczce

Po rozpakowaniu `Genealogia_AI_Starter_Kit` masz gotowy warsztat:
- `AGENTS.md` - główny regulamin dla agenta (czytany automatycznie przez Antigravity i Codex).
- `00_kontrola/` - rejestry kontrolne i skrypty:
  - `poczekalnia_poszlak.csv` - bramka wejściowa dla wszystkich nowych tropów i odrzuceń,
  - `dziennik_poszukiwan_osob.csv` - pamięć negatywna i pozytywna sprawdzeń,
  - `matryca_zrodel.csv` - pokrycie parafii i roczników,
  - `katalog_baz_i_zrodel.csv` - mapa 32 polskich i międzynarodowych baz oraz archiwów,
  - `transkrypcje_skanow.csv` - tekstowy rejestr odczytanych skanów,
  - `rejestr_ciekawostek.csv` - kontekst historyczny (prasa, wojsko, spisy),
  - `zadania_i_luki.csv` i `RAPORT_KONTROLNY.md` - generowane automatycznie przez audyt,
  - `audyt_i_walidacja.py` - walidator biologii (wiek rodzic-dziecko 17-55 lat), duplikatów osób i skanów (SHA-256), osób żyjących i włączanie wierszy `ZATWIERDZONE` z poczekalni (`--zatwierdz-poszlaki`),
  - `podglad.py` - lekkie filtrowanie CSV bez zatykania kontekstu modelu,
  - `indeks_skanow.py` - rejestr i wyszukiwanie transkrypcji bez ponownego otwierania JPG,
  - `przygotuj_skan_do_odczytu.py` - tworzenie lekkich kopii i połówek dużych skanów (>1,5 MB),
  - `pobierz_skanoteka.py` - pobieranie skanów oraz tryby `--skorowidz` i `--bisekcja`,
  - `polskie_zrodla_ext.py` - rozszerzenie źródeł polskich: Lubgens, GenealogyIndexer i katalog archiwów diecezjalnych (`archiwa_diecezjalne_katalog.csv`),
  - `prasa_pdf_skaner.py` - lokalny skaner PDF prasy i druków (PyMuPDF + rozmyte szukanie przez `htr_search.py`),
  - `eksport_gedcom.py` - eksport bazy do GEDCOM 5.5.1 (flaga `--ukryj-zyjacych` maskuje osoby potencjalnie żyjące),
  - `narzedzia_mit/` - gotowe narzędzia open-source (MIT) do dużych plików CSV (`table_index.py`), arkuszy kontaktowych nieindeksowanych ksiąg (`scan_montage.py`), szukania rozmytego OCR/HTR po polsku i cyrylicy (`htr_search.py`), kwerend GWAR całymi gminami (`gwar.py`), wycinania fragmentów aktów (`evidence_crop.py`), kontroli pokrycia źródeł (`coverage_checklist.py`), audytu dowodów (`evidence_audit.py`), technicznej kontroli plików `.ged` (`gedcom_check.py`), a także zestawy `evals/` (scenariusze testowe jakości agenta) oraz `references/` (poradniki m.in. Galicja, I WŚ, widoki IIIF).
- `01_dane_zrodlowe/` - Twoje notatki z wywiadów, stare zdjęcia i skany dokumentów rodzinnych.
- `02_surowe_wyniki/` - zrzuty CSV z baz i indeksów.
- `03_skany_do_tlumaczenia/` - oryginalne skany metryk (nazywane spójnie: `Parafia_Typ_Rok_Akt_Imie_Nazwisko.jpg`).
- `04_baza_zweryfikowana/` - główny plik `baza_osob_start.csv` (z trzema fikcyjnymi przykładami Kowalski/Nowak do podmiany) oraz wyeksportowane pliki `.ged`.
- `konfiguracja_mcp/` - skrypty instalacyjne i przykładowe pliki konfiguracji dla Antigravity i Codexa.

### Krok 5: Pierwszy wsad danych i pierwszy prompt

1) Otwórz `04_baza_zweryfikowana/baza_osob_start.csv` (UTF-8 z separatorem `;`, otwiera się prosto w Excelu) i podmień 3 fikcyjne wiersze przykładowe na 5-10 swoich znanych przodków. To samo zrób z przykładami w `poczekalnia_poszlak.csv`, `dziennik_poszukiwan_osob.csv`, `matryca_zrodel.csv` i `rejestr_ciekawostek.csv` (możesz po prostu wyczyścić ich wiersze danych, zostawiając nagłówek).
2) Otwórz główny folder projektu w Antigravity albo uruchom w nim `codex`.
3) Wklej pierwszy prompt startowy:

```text
Przeczytaj AGENTS.md oraz 04_baza_zweryfikowana/baza_osob_start.csv.
1. Uruchom `python 00_kontrola/audyt_i_walidacja.py` i potwierdź, że środowisko działa poprawnie.
2. Dla parafii i miejscowości moich przodków sprawdź najpierw pokrycie w Genetece (narzędzie `geneteka_coverage` z serwera `polish-archives`) oraz katalog FamilySearch (`search_places_at_date` z polskimi znakami) i zapisz wyniki w `00_kontrola/matryca_zrodel.csv`.
3. Zacznij kwerendy od najstarszego pokolenia z mojej bazy startowej. Wszystkie znalezione tropy wpisuj wyłącznie do `00_kontrola/poczekalnia_poszlak.csv` jako P1 i dopisuj sprawdzenia (również puste) do `00_kontrola/dziennik_poszukiwan_osob.csv`.
4. Na koniec pokaż krótką tabelę: co znalazłeś, jakie są białe plamy oraz które skany warto teraz pobrać lub o jakie odpisy zupełne z USC wystąpić.
```

### Krok 6: Opcjonalne bezpieczniki (gdy projekt urośnie)

- Duże skany (>1,5 MB): każ agentowi najpierw uruchamiać `przygotuj_skan_do_odczytu.py` z `--polowa lewa` / `prawa`, żeby nie tracił ostrości na małym piśmie ręcznym i nie przepalał tokenów.
- Hook `PreToolUse` (w Antigravity): gdy skanów i CSV zrobi się dużo, możesz podpiąć prosty lokalny skrypt strażnik, który blokuje ponowne otwieranie obrazów oznaczonych w `transkrypcje_skanow.csv` jako `PELNY_OPIS` i zmusza do filtrowania dużych CSV przez `podglad.py` lub `table_index.py`.
- Walidacja składni GEDCOM: uruchamiaj `python 00_kontrola/narzedzia_mit/gedcom_check.py 04_baza_zweryfikowana/drzewo_rodzinne.ged` (a jeśli doinstalujesz `gedcom-cli`, możesz też dodatkowo walidować surową składnię GEDCOM 5.5.1).

---

## 4. Pułapki archiwalne i dobre praktyki, które oszczędzą Ci kilkadziesiąt godzin

1) Nazwisko panieńskie (`z d.`) to nie nazwisko po pierwszym mężu (`1v.`) - mylenie tych dwóch zapisów to najczęstszy powód błędnych gałęzi w amatorskich drzewach.
2) Brak wpisu w Genetece lub skorowidzu nie oznacza braku aktu - sprawdzaj najpierw pokrycie roczników (`geneteka_coverage`), a w księgach bez indeksu przeglądaj rocznik bisekcją.
3) W zaborze rosyjskim (1868-1915) cyrylica często przekręca polskie nazwiska (`Sz/S/Cz`, `ę/ą`, `ó/u/o`) oraz stosuje kalendarz juliański - zawsze zapisuj podwójną datę (+12 dni w XIX w., +13 dni w XX w.), testuj warianty pisowni albo przeszukuj całą gminę (`gwar.py volost`).
4) W Galicji numer domu (`Hausnummer`) w metryce jest główną kotwicą do rozdzielania dwóch imienników mieszkających w tej samej wsi.
5) Drzewa innych użytkowników na Geni i MyHeritage traktuj wyłącznie jako mapę podpowiedzi (P0), a teczki wojskowe i IPN przypisuj tylko przy zgodności imienia ojca, roku urodzenia oraz powiatu lub miejscowości. W USC przez gov.pl zawsze wybieraj odpis zupełny (33 zł), nigdy skrócony (22 zł).
6) Ślepy drugi czytelnik (`Blind Second Reader`) przy trudnych rękopisach: wykonuj drugi niezależny odczyt cyrylicy lub łaciny bez podpowiadania oczekiwanego nazwiska i daty, wymuszając znacznik `[nieczytelne]` zamiast zgadywania.
7) Zasada sąsiednich stron i rewersu: przy każdym znalezionym akcie sprawdzaj stronę poprzednią, następną oraz rewers karty (wyłapuje bliźniaków, korekty, rodzeństwo z tego samego tygodnia i przypiski marginesowe).
8) Zakaz generatywnej rekonstrukcji twarzy: na starych zdjęciach rodzinnych dopuszczalne jest wyłącznie kadrowanie i korekta kontrastu, nigdy AI-koloryzacja ani generatywne "domyślanie" rysów twarzy przodków.
9) Kontrola świeżego czytelnika (`Fresh-Reader QA`): przed przekazaniem rodzinie nowej wersji strony WWW lub księgi historii wykonaj test zrozumiałości i prywatności bez zakładania znajomości żargonu genealogicznego.

---

## 5. FAQ, prywatność i licencja

- Prywatność i `.gitignore`: repozytorium zawiera gotowy plik `.gitignore`, który blokuje wysyłanie prywatnych skanów, surowych zrzutów i eksportów z katalogów `01_dane_zrodlowe/`, `02_surowe_wyniki/`, `03_skany_do_tlumaczenia/` oraz plików `.ged`, `.zip` i `.html` w `04_baza_zweryfikowana/`. Nigdy nie publikuj danych żyjących krewnych ani numerów identyfikacyjnych z aktów.
- Zabezpieczenia antybotowe (SWA i inne archiwa): ten zestaw nie służy do omijania CAPTCHA ani mechanizmów bot-check. Jeśli strona jednostki na Szukaj w Archiwach wymaga weryfikacji, otwiera ją człowiek w przeglądarce.
- Charakter projektu (as-is): starter jest udostępniany "tak jak jest" jako bezpłatny szablon dla społeczności. Pytania techniczne o instalację Pythona lub MCP oraz propozycje nowych źródeł (PR-y z kolejnymi bazami regionalnymi) najlepiej zgłaszać w zakładce Issues / Pull Requests na GitHubie.
- Licencja i źródła open-source: kod i szablony tego repozytorium są udostępniane na licencji MIT (zobacz plik `LICENSE`). Zewnętrzne narzędzia MIT dołączone w `00_kontrola/narzedzia_mit/` zachowują swoje oryginalne licencje (`LICENSE_sliday.txt` dla `sliday/genealogy-research` oraz `LICENSE_DenisSergeevitch.txt` dla `DenisSergeevitch/ex-ussr-kinship-research`). Warsztat korzysta z darmowych serwerów MCP: `polish-archives-mcp`, `familysearch-mcp`, `genealogy-mcp` oraz `zrodla-cyfrowe`.

Tyle. Jeśli coś się przytnie przy instalacji MCP albo pierwszym audycie, daj znać!
