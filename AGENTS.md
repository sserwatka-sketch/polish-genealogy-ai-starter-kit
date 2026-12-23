# Zasady przestrzeni: Projekt genealogiczny (szablon uniwersalny)

## Cel i kontekst
Ten folder służy do rzetelnych badań genealogicznych z użyciem AI jako młodszego archiwisty. Człowiek pełni rolę redaktora naczelnego i zatwierdza zmiany w głównej bazie.
- Główna baza osób: `04_baza_zweryfikowana/baza_osob_start.csv` (separator `;`, kodowanie UTF-8 z BOM).
- Rejestry kontrolne w `00_kontrola/`: `poczekalnia_poszlak.csv`, `dziennik_poszukiwan_osob.csv`, `matryca_zrodel.csv`, `katalog_baz_i_zrodel.csv`, `transkrypcje_skanow.csv`, `rejestr_ciekawostek.csv`, a generowane automatycznie: `zadania_i_luki.csv` i `RAPORT_KONTROLNY.md`.
- Pozostałe foldery: `01_dane_zrodlowe/` (notatki rodzinne, dokumenty), `02_surowe_wyniki/` (zrzuty CSV z indeksów), `03_skany_do_tlumaczenia/` (oryginalne skany metryk i zdjęć nagrobków).

## Skala pewności dowodowej (P0-P3)
- P0: surowy trop lub hipoteza (drzewa Geni/MyHeritage, pamięć rodzinna bez dokumentu).
- P1: indeks wtórny (Geneteka, bazy cmentarne, IPN - bez oryginalnego skanu na dysku).
- P2: potwierdzone skanem (oryginalny akt metrykalny, odpis zupełny z USC, zdjęcie nagrobka w `03_skany_do_tlumaczenia/`).
- P3: zamknięte krzyżowo (minimum 2 niezależne źródła pierwotne, np. chrzest + ślub lub ślub + zgon). Indeks i skan dokładnie tego samego aktu nie są dwoma niezależnymi źródłami.

## Zasady pracy i reguły dowodowe
- Wszystkie nowe tropy, hipotezy, linie boczne i odrzucone dopasowania wpisuj najpierw do `00_kontrola/poczekalnia_poszlak.csv` ze skalą P0-P3 i statusem `OCZEKUJE`. Nigdy nie dopisuj bezpośrednio do `04_baza_zweryfikowana/baza_osob_start.csv` bez wcześniejszego wpisu w poczekalni i akceptacji człowieka (zmiana statusu na `ZATWIERDZONE` i uruchomienie `python 00_kontrola/audyt_i_walidacja.py --zatwierdz-poszlaki`).
- Każde sprawdzenie bazy (także puste: `PUSTO`, `CZESCIOWO` lub `LUKA_W_KSIEDZE`) zapisuj w `00_kontrola/dziennik_poszukiwan_osob.csv` oraz aktualizuj `00_kontrola/matryca_zrodel.csv`, żeby kolejne sesje nie powtarzały tej samej kwerendy.
- Przy odczycie skanów metrykalnych oddzielaj literalną treść aktu od wniosków badawczych, zapisuj podwójne daty zaboru rosyjskiego (stary i nowy styl: +12 dni w XIX w., +13 dni w XX w.), numer domu oraz dopiski na marginesie.
- Jeśli akt urywa się u dołu strony, pobierz też kolejną stronę ze świadkami i podpisami, zanim nazwiesz plik nazwiskiem osoby.
- Brak wpisu w indeksie lub skorowidzu nie oznacza braku aktu - przed wpisaniem `LUKA_W_KSIEDZE` sprawdź właściwy rocznik (np. trybem `--bisekcja` w `pobierz_skanoteka.py`).
- Odróżniaj nazwisko panieńskie (`z d.`) od nazwiska po pierwszym mężu (`1v.`). Akt zgonu bez rodziców i małżonka przy popularnym nazwisku traktuj najwyżej jako P1.
- Teczki wojskowe i IPN przypisuj tylko przy zgodności imienia ojca, roku urodzenia i powiatu lub miejscowości.
- Gdy linia prosta staje w miejscu, poszerzaj kwerendę na krąg boczny: chrzestnych, świadków ślubu, rodzeństwo, sąsiadów oraz sąsiednią parafię (to najczęściej przełamuje martwy punkt).
- Higiena prywatności WWW/eksportów: nigdy nie umieszczaj numerów identyfikacyjnych z aktów (PESEL, numery spraw), a dla osób żyjących na udostępnianych stronach pokazuj wyłącznie imiona bez dat urodzenia.
- W sprawach z XX w. zamawianych w USC przez gov.pl zawsze rekomenduj odpis zupełny (33 zł) zamiast skróconego (22 zł), bo tylko zupełny zawiera pełną treść aktu ze wzmiankami dodatkowymi.
- Ślepy drugi czytelnik (`Blind Second Reader`): przy trudnych rękopisach (cyrylica XIX w., nieczytelna łacina) wykonaj drugi niezależny odczyt bez podpowiadania oczekiwanego nazwiska ani daty i wymuszaj znacznik `[nieczytelne]` zamiast zgadywania.
- Zasada sąsiednich stron i rewersu: przy każdym znalezionym akcie sprawdź stronę poprzednią, następną oraz rewers karty (wyłapuje bliźniaków, korekty, rodzeństwo z tego samego tygodnia i przypiski marginesowe).
- Zakaz generatywnej rekonstrukcji twarzy: na starych zdjęciach rodzinnych dopuszczalne jest wyłącznie kadrowanie i korekta kontrastu, nigdy AI-koloryzacja ani generatywne "domyślanie" rysów twarzy przodków.
- Kontrola świeżego czytelnika (`Fresh-Reader QA`): przed przekazaniem rodzinie nowej wersji strony WWW lub księgi historii wykonaj kontrolę zrozumiałości i prywatności bez zakładania znajomości żargonu genealogicznego.
- Zamiast ładować duże pliki CSV lub wielkie obrazy w całości do kontekstu, używaj skryptów `00_kontrola/podglad.py`, `00_kontrola/indeks_skanow.py`, `00_kontrola/przygotuj_skan_do_odczytu.py` oraz `00_kontrola/narzedzia_mit/table_index.py`.

## Zasady użycia serwerów MCP
- Przed każdym wyszukaniem w Genetece wywołaj `geneteka_coverage` dla danej parafii. Pusty wynik dla rocznika spoza listy oznaczaj jako `CZESCIOWO` (niezindeksowane), nie `PUSTO`.
- W `familysearch` podawaj nazwy miejsc z polskimi znakami.
- W narzędziu `feast_date` (`genealogy`) zawsze podawaj `church="catholic"` dla parafii rzymskokatolickich (domyślnie liczy święta prawosławne). W `where_are_records` podawaj rosyjską nazwę guberni dla zaboru rosyjskiego.
- Serwery MCP nigdy nie zapisują bezpośrednio do `04_baza_zweryfikowana/baza_osob_start.csv` ani do eksportów `.ged`. Każde znalezisko z MCP trafia najpierw do `poczekalnia_poszlak.csv` jako P1 do czasu odczytu skanu.
- Indeks z MCP to pomoc w szukaniu, nie dowód. W źródłach cytuj sygnaturę archiwum z karty jednostki.
- Nigdy nie omijaj zabezpieczeń antybotowych (CAPTCHA / bot-check) w Szukaj w Archiwach ani innych serwisach - w razie blokady poproś człowieka o otwarcie strony w przeglądarce.

## Najważniejsze komendy CLI
- Podgląd stanu i szybkie szukanie: `python 00_kontrola/podglad.py --stan` oraz `--szukaj "Nazwisko"`, `--poczekalnia OCZEKUJE`, `--luki`, `--dziennik`.
- Rejestr skanów: `python 00_kontrola/indeks_skanow.py --sync`, `--szukaj "Nazwisko"`, `--dopisz "<plik.jpg>" --osoby "Imię Nazwisko (rok)" --opis "Streszczenie"`.
- Przygotowanie dużych skanów (>1,5 MB): `python 00_kontrola/przygotuj_skan_do_odczytu.py "03_skany_do_tlumaczenia/<plik.jpg>" --polowa lewa` (lub `prawa`).
- Skanoteka PTG: `python 00_kontrola/pobierz_skanoteka.py --id <ID> --sy <SY> --skorowidz` (lub `--bisekcja`).
- Audyt i walidacja: `python 00_kontrola/audyt_i_walidacja.py` (oraz `--zatwierdz-poszlaki` po ręcznym zatwierdzeniu wierszy w poczekalni).
- Eksport GEDCOM: `python 00_kontrola/eksport_gedcom.py --ukryj-zyjacych` i sprawdzenie `python 00_kontrola/narzedzia_mit/gedcom_check.py 04_baza_zweryfikowana/drzewo_rodzinne.ged`.
- Rozszerzenie źródeł polskich: `python 00_kontrola/polskie_zrodla_ext.py lubgens --nazwisko "Kowalski"`, `genealogyindexer --term "Kowalski"` oraz `diecezje --szukaj "Kraków"` (katalog w `00_kontrola/archiwa_diecezjalne_katalog.csv`).
- Lokalny skaner PDF prasy i druków (PyMuPDF + `htr_search.py`): `python 00_kontrola/prasa_pdf_skaner.py --input "<plik_lub_folder>" --szukaj "Kowalski|Nowak"`.
- Dodatkowe narzędzia MIT w `00_kontrola/narzedzia_mit/`: `table_index.py` (filtrowanie dużych CSV), `scan_montage.py` (audyt numeracji i arkusze kontaktowe), `htr_search.py` (rozmyte szukanie OCR/HTR PL + cyrylica), `gwar.py` (I WŚ gminami `volost` i jeńcy `--kind pows`), `evidence_crop.py` (wycinanie fragmentów aktów), `coverage_checklist.py` (kontrola pokrycia źródeł), `evidence_audit.py` (audyt dowodów), a także zestawy `evals/` (testy jakości agenta) i `references/` (poradniki m.in. Galicja, I WŚ, IIIF).

## Kryteria weryfikacji na koniec każdej sesji
- `python 00_kontrola/audyt_i_walidacja.py` kończy się kodem 0 bez nieuzasadnionych duplikatów i anomalii wieku rodzic-dziecko (17-55 lat).
- Każdy nowo odczytany skan ma dopisane streszczenie w `00_kontrola/transkrypcje_skanow.csv`.
- Każda sprawdzona luka (pozytywna lub pusta) jest odnotowana w `dziennik_poszukiwan_osob.csv` i `matryca_zrodel.csv`.
- Przed eksportem lub udostępnieniem pliku `.ged` przejrzyj sekcję osób potencjalnie żyjących w `RAPORT_KONTROLNY.md`.
