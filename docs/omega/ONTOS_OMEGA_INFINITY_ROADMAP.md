# OMEGA-X ONTOS Ω∞ — nadrzędna Roadmapa L7–L12 i post-Ω∞

> **Obowiązująca dyspozycja użytkownika (2026-11-29): [sekwencyjny odbiór bez przeskakiwania](ONTOS_OMEGA_INFINITY_ROADMAP.md#1a-obowiązująca-kolejka-wykonawcza--bez-przeskakiwania).** W danym momencie tylko najwcześniejszy nieodebrany obowiązkowy punkt. Jedynym końcowym stanem odbioru obowiązkowego punktu jest PASS, uzasadniony kompletem dowodów. FAIL, BLOCKED, PARTIAL i niezweryfikowane kryteria są wyłącznie diagnostyką trwającej pracy, uruchamiają usuwanie przyczyny, naprawę i ponowną weryfikację tego samego punktu; nigdy nie stanowią odbioru ani podstawy przejścia dalej. W kolejce wykonawczej obowiązują wyłącznie WAIT, IN_PROGRESS i PASS. Dopuszczalne są wyłącznie czynności konieczne do odbioru aktywnego punktu. Wcześniejsze wyniki w udokumentowanym zakresie pozostają ważne; późniejszy kod i dowody zostają zachowane, lecz nie uprawniają do kontynuacji późniejszego etapu.

**Wydanie Roadmapy:** 2026-11-20 / R2. **Status:** REGISTERED / OPEN (nowe etapy). **Baza:** main d699dc2bde2afb0426c326e0799ca1473079f355. **Źródło S2:** Argon, Dokument bez nazwy.PDF, „OMEGA-X ONTOS (Generacje L8–L12 / Ω∞)”, 91 stron, 14 tomów, 1 112 162 bajty, SHA-256 95c2794d9a3b5e237781b296b2aa6da0b6cdb174d6a73e5f754f48e7264edc36. Źródło S1: [L7](ONTOS_L7_ROADMAP.md). Oryginalne binaria nie są publikowane w publicznym repozytorium. Raport zawiera 33 listingi; nie są to jeszcze 33 odtworzone i skompilowane pliki.

**Cel:** jeden spójny system badań i weryfikacji, rozwijany ponad L12 przez poprawę jakości dowodów, reprodukowalności, stabilności numerycznej, odporności na błędy i efektywności zasobów.

**Architektura:** istniejący silnik pozostaje podstawą. ONTOS jest odseparowaną, skończoną domeną eksperymentalną; działa na danych, modelach i symulowanych akcjach, bez uprawnień do hosta, sieci, repozytorium, poświadczeń lub samodzielnych wdrożeń. Interfejs do istniejącego silnika to walidowane dane i certyfikaty czystych, ograniczonych obliczeń. Evaluator, korzeń zaufania, bramki, limity i uprawnienia pozostają poza zasięgiem eksperymentów.

**Stack:** istniejący Python/NumPy/SciPy, SQLite, pytest, ograniczona IR, Lean/Isabelle i SMT; zewnętrzne formaty Rust/Zenoh, WIT/WASI, MLIR/CIRCT, egglog, RTL jako osobne zakresy kompatybilności i symulacji. Wersje i licencje wymagają sprawdzenia przy implementacji; numer w raporcie nie dowodzi dostępności.

## 1. Nadrzędność, granice i statusy

Niniejsza Roadmapa porządkuje wszystkie kolejne etapy. Zachowuje [v1–v36 i wcześniejsze przyrosty](MAINTAINER_ROADMAP.md), [v37–v48](ONTOS_L7_ROADMAP.md) oraz [rejestr odbiorowy](CLOSURE_REGISTER.md). Nie zmienia istniejących wymagań w PASS, nie usuwa długu technicznego i nie powtarza potwierdzonych już własności bez dowodu regresji. [GATE-09](GATE09_MAINTAINER_ACCEPTANCE.md) jest zachowany dla dotychczasowego ograniczonego zakresu wydania, nie stanowi certyfikacji ONTOS L7–L12.

Kolejność: istniejące niezależne reszty v22, v24–v28, v31–v34; bazowe v37–v48 według zależności; następnie integracja Phase0 v49–v54, L8 v55–v58, L9 v59–v62, L10 v63–v67, L11 v68–v71, L12 v72–v75, post-Ω∞ v76–v80. Równoległe rozwijanie kolejnych punktów jest zakazane, również gdy są niezależne technicznie. Obowiązuje jeden aktywny najwcześniejszy nieodebrany punkt według §1a; czynności na zależnościach są dopuszczalne wyłącznie w zakresie niezbędnym do jego odbioru. Numery v49–v80 są decyzją projektową niniejszej rewizji, nie numeracją Argona. Status każdego nowego etapu OPEN.

Zakres operacyjny nie rozszerza zgody operatora. Nie zmieniamy harmonogramu, mechanizmów autoryzacji, zabezpieczeń ani produkcyjnego ewaluatora. Eksperymenty nie otrzymują poświadczeń, nie tworzą procesów samomodyfikujących się, nie wykonują generowanego kodu hosta, nie mogą modyfikować weryfikatora, nie rozszerzają praw. Brak dowodu oznacza brak dopuszczenia; nieznany wynik nie jest PASS. Testy deterministyczne mogą zastąpić niedostępne podłoże w zakresie wiernie modelowanego kontraktu; nie zastępują matematycznego dowodu, którego wymaga kryterium, ani nie są dowodem wdrożenia. Żadnych płatnych zleceń, rzeczywistego QPU/FPGA DFX ani zewnętrznych wdrożeń w tej zgodzie.

## 1a. Obowiązująca kolejka wykonawcza — bez przeskakiwania

**Dyspozycja użytkownika z 2026-11-29; baza aktualizacji:** `7828202a08f0380e441d0a7e24e009cc34d21f9e`. Ta sekcja ma pierwszeństwo przed historycznymi zaleceniami „Next”, zgodami na niezależne zadania i równoległą implementację oraz dawną zgodą na kontynuację pomimo technicznych reszt. Nie zmienia istniejącego zakresu ograniczonego GATE-09 ani wyników testów. Nie ustanawia nowej Roadmapy ani nowych wersji.

**Bieżący punkt: v11 — porównawcze benchmarki (IN_PROGRESS).** Przegląd README, CLOSURE_REGISTER, EVOLUTION_V7_V9, EVOLUTION_V10_V12, EVOLUTION_V13_V15, EVOLUTION_V19_V20 i SIMULATION_ACCEPTANCE_V361 ujawnił wcześniejsze jawnie nierozliczone porównanie zewnętrzne v11. v7/v13 szersza nieograniczona równoważność nie jest utożsamiana z już odebranym ograniczonym IR; v9 ma zapisany odbiór checkpointu w ograniczonym zakresie. Nie przypisywać pełnego PASS całemu v1–v10 bez dowodów. W razie ujawnienia wcześniejszego obowiązkowego braku rozliczyć go przed v11. [Wykonanie v11](V11_SELECTOR_COMPARISON_20261130.md): rzeczywisty kod selektora Shinka, 9 testów, 100 przebiegów × 128 prób, dwa identyczne raporty. Pełne zewnętrzne systemy i pełna regresja nadal wymagają realizacji. v22 i wszystkie późniejsze punkty WAIT. Nie przeskakiwać.

Uzupełnienie 2026-12-01: [v11 DGM selector AB/BA](V11_DGM_ABBA_20261201.md), 16 testów, 160 rzeczywistych przebiegów w dwóch kampaniach, potwierdzona zgodność oryginalnej reguły DGM i zamrożonego holdoutu. Dostarczona Master Spec 0.2 zarejestrowana jako źródło wymagań, bez nowej Roadmapy i bez przedwczesnej konwergencji. Zakres v11 nadal IN_PROGRESS.

Uzupełnienie 2026-12-01: [v11 OpenEvolve weighting i budżet AST](V11_OPEN_NODE_BUDGET_20261201.md), 11 testów, 128 przebiegów, 15480 propozycji, identyczny limit pracy interpretera, nowe syntetyczne zadania i pełne surowe pomiary. Ablacja komponentu; pełne zewnętrzne systemy i regresja nadal wymagają realizacji. v11 pozostaje IN_PROGRESS.

Uzupełnienie 2026-12-01: [v11 pełny optymalizator Optuna na danych pomiarowych i dokładnie równy budżet ewaluatora](V11_NATIVE_OPTUNA_20261201.md). 15 nowych testów, 36 rzeczywistych przebiegów, 713664 wywołania train, 4995648 wizyt AST. Niezależne źródła Iris/Diabetes, pełne TPE/Random, ograniczony adapter elitarny OMEGA. Nie zastępuje pełnych porównań z nazwanymi systemami RSI. v11 nadal IN_PROGRESS; pozostałe punkty WAIT.

Uzupełnienie 2026-12-01: [v11 weryfikator i replay dowodów](V11_EVIDENCE_REPLAY_20261201.md). Odzyskano pełny engine.py i 20 pozostałych istniejących plików z weryfikacją Git blob. 73/73 testy zakresu v11 PASS, w tym 20 nowych; 360 ponownych przebiegów, obejmujących 4 kampanie i dodatkowe odtworzenie pełnej reprezentacji DGM (nie niezależna kampania). Historyczne czasy walidowane strukturalnie, nie odtwarzane jako identyczne pomiary. Pełny checkout i pełne porównania z nazwanymi systemami RSI nadal niewykonane. v11 IN_PROGRESS; wszystkie późniejsze punkty WAIT.

Uzupełnienie 2026-12-01: [v11 rzeczywista pętla DGM w SIL](V11_DGM_OUTER_SIL_20261201.md). Pełny upstream DGM_outer.py i rzeczywista kwalifikacja potomków; symulowane granice LLM/Docker, rzeczywisty interpreter, 24 przebiegi, 1699908 wizyt AST, 84/84 testy odzyskanego zakresu (11 nowych). Odrzucenie niekompletnego wyniku przez oryginalny filtr. Odbiór SIL w badanym zakresie PASS; nie oznacza pełnej reprodukcji DGM/AlphaEvolve ani regresji całego repo. v11 nadal IN_PROGRESS, późniejsze punkty WAIT.

Uzupełnienie 2026-12-01: [v11 oficjalny minimalny AlphaEvolve w SIL](V11_ALPHAEVOLVE_SIL_20261201.md). Siedem oryginalnych plików DeepMind zgodnych bajtowo, pełne async_run, obie bazy, prompt/parser/logger; symulowane granice Gemini/Docker. 13 nowych testów PASS, 36 przebiegów, 2549862 wizyt AST; wariant wyspowy AlphaEvolve 4 wygrane i 2 remisy względem adaptera OMEGA. Zachowano negatywne wyniki. Nie jest to reprodukcja pełnego systemu produkcyjnego ani pełna regresja. v11 IN_PROGRESS; wszystkie późniejsze punkty WAIT.

Uzupełnienie 2026-12-02: [v11 odzyskiwanie i integralność pełnego drzewa źródeł](V11_CHECKOUT_RECOVERY_20261202.md). 15 nowych testów PASS na rzeczywistych archiwach Git, naprawiono 2 wykryte niezgodności bezpieczeństwa. Manifest rzeczywistej bazy main: 1108 plików, 103 obiekty drzewa zweryfikowane kryptograficznie według Git, 17823947 bajtów, 270 plików testowych Python. Nie odzyskano wszystkich treści źródeł; pobranie pełnego archiwum zakończone błędem DNS. Pełna regresja nadal niewykonana. v11 IN_PROGRESS; późniejsze punkty WAIT.

Uzupełnienie 2026-12-02: [niezależny audyt zwycięzców v11](V11_MEASURED_AUDIT_20261202.md). 19/19 nowych testów PASS; 48 zwycięskich genomów ponownie obliczonych na oryginalnych splitach Iris/Diabetes, 13248 obserwacji, identyczne RMSE i dokładność DGM. Zweryfikowano arytmetykę budżetów 96 historycznych przebiegów, nie odtworzono ich trajektorii ani czasów. Pełny checkout nadal nieodzyskany, pełna regresja i pozostałe pełne porównania RSI nadal niewykonane. v11 IN_PROGRESS; późniejsze punkty WAIT.

Uzupełnienie 2026-12-02: [naprawa kwalifikacji rodziców Shinka](V11_SHINKA_PARENT_INTEGRITY_20261202.md). Odzyskano cały produkcyjny parents.py zgodny z Git. RED: 12 niezaliczonych testów i 6 zaliczonych; GREEN: 18/18 PASS. Naprawiono selekcję błędnych i obcych rodziców, walidację metadanych beam oraz deterministyczny fallback. Natywne testy selektora na SQLite; nie pełny Shinka ani regresja całego repozytorium. v11 IN_PROGRESS; późniejsze punkty WAIT.

Uzupełnienie 2026-12-09: [Shinka selector, integralność ID, kontekst inspiracji i caller integration](V11_SHINKA_SCALE_20261209.md). Power-law sampling ograniczono do materializacji wybranego kandydata, z kontrolą migawki i ponowną walidacją bieżącego wiersza SQLite. Każda strategia wiąże załadowany obiekt z ID rekordu wybranego z SQLite; odrzucono podstawienie innego poprawnego Programu z tej samej wyspy, także w FIX mode. Naprawiono również ścieżki inspiracji archiwalnych i Top-K: callbacki są weryfikowane pod kątem ID, correctness, wyspy, generacji, combined_score i public_metrics względem SQLite; uszkodzone JSON metryk powoduje odrzucenie kandydata. Dodano 500 deterministycznych scenariuszy adversarialnych (5 strategii × 100 seedów), testy skali/race, 6 testów oczekiwanej tożsamości, 6 testów kontraktu `ProgramDatabase.sample`/`sample_with_fix_mode` oraz 8 lokalnych replay dokładnych fragmentów tych metod. Dodatkowo 9 testów lokalnego source-replay obejmuje kontekst inspiracji i async sampling, a 2 testy replay dokładnej metody `_program_from_row` weryfikują dekodowanie rank fields i odrzucanie błędnych metryk. Łączny lokalny wycinek: **572/572 PASS**, compileall PASS; 1 oczekiwane ostrzeżenie ZIP. Jedenaście testów bezpośrednio importujących `CombinedContextSelector`, `AsyncProgramDatabase` i `ProgramDatabase._program_from_row` dodano do repo, ale wymagają pełnego checkoutu i nie zostały uruchomione lokalnie. Dziewięć lokalnych testów kontekstu to source-derived replay (nie kopia bajt-w-bajt); dwa testy dekodera wykonują dokładny body metody z minimalnym adapterem `Program.from_dict`. To nie jest pełny cykl życia ProgramDatabase ani AsyncRunner i nie jest to pełna regresja repo. Sparowane A/B na czterech wyspach (90% poprawnych programów, 50% archiwum) zachowało identyczny wybór Program ID dla każdego ziarna; przy 100 000 rekordów średnia spadła ze 101,013 ms do 27,143 ms (73,1%), a szczyt alokacji Pythona z 9 825,4 KiB do 2 917,6 KiB (70,3%). Wyniki dotyczą lokalnej deterministycznej symulacji SQLite, nie produkcyjnego throughput. Analiza indeksu złożonego wykazała 14–28% narzutu zapisu i 35–36% miejsca, więc nie dodano migracji schematu. Skrypty i dane: [benchmark A/B](../../scripts/benchmark_v11_shinka_parent_selection.py), [trade-off indeksu](../../scripts/benchmark_v11_shinka_index_tradeoff.py), [wyniki JSON](evidence/v11-shinka-scale-20261209/scale-benchmark.json), [integracja ProgramDatabase](evidence/v11-shinka-scale-20261209/programdb-contract.json), [kontekst i async](evidence/v11-shinka-scale-20261209/context-async.json). Źródłowe bloki selektorów i inspiracji sprawdzono względem Git blobów; pełny checkout repo, pełny AsyncRunner i pełna regresja nie zostały odzyskane/uruchomione. v11 pozostaje IN_PROGRESS; pełna regresja repo i pełne porównania wymaganych systemów RSI nadal otwarte.

Uzupełnienie 2026-12-09: [ProgramDatabase — poprawka migracji i testy cyklu życia](V11_PROGRAMDATABASE_CONSTRUCTOR_METHOD_AUDIT_20261209.md). Wykryto i naprawiono kolejność tworzenia indeksu `idx_programs_system_prompt_id`: migracja kolumny `system_prompt_id` musi nastąpić przed utworzeniem indeksu zależnego od tej kolumny (commit `7065cac0cca222f322e99789e38b8f6d0d63a63a`). Dodano siedem testów obejmujących migrację starszego schematu, rollback transakcji po duplikacie, read-only, zamknięcie oraz rzeczywiste sync/async sampling na trwałej bazie (commity `7637d133826f69c9533469ae02ec93dde3a89f5b`, `741b87f9c362c237ec4c00a1b91e753cc976b59a`). Dwie wąskie symulacje operacji SQLite — kolejność migracji i rollback — PASS. Nowe testy pytest nie zostały uruchomione na pełnym checkoutcie: bieżące środowisko nie ma odzyskanego drzewa źródeł i nie może połączyć się z GitHub; nie ma aktywnego lokalnego wykonawcy. Poprawka jest zapisana, lecz jej integracyjna akceptacja pozostaje OPEN do uruchomienia testów na pełnym `main`. v11 IN_PROGRESS; bez przejścia do v12.

Uzupełnienie 2026-12-09: [audyt rekordu bazowego benchmarku v11](V11_BASELINE_RECORD_AUDIT_20261209.md). Zrekonstruowano z zapisanego JSON: 60/60 unikalnych rekordów w macierzy 5 zadań × 4 seedy × 3 strategie, budżet 256 prób na przebieg, pojedyncza ewaluacja holdoutu, zgodne digesty datasetu w obrębie par; przeliczono 16/20, 9/20 i 16/20 dopasowań oraz sparowane wyniki 8–12–0 i 0–18–2. Dodano trzy testy kontraktu raportu. Jest to PASS kontroli struktury i arytmetyki istniejącego JSON, nie świeża kampania; `external_systems_compared=[]` nadal potwierdza brak pełnego porównania nazwanych zewnętrznych systemów w tym artefakcie. Testy źródłowe nowego pliku nie zostały jeszcze uruchomione. v11 IN_PROGRESS.

Uzupełnienie 2026-12-09: [bezpieczne odzyskiwanie Shinka SQLite](V11_PROGRAMDATABASE_CONSTRUCTOR_METHOD_AUDIT_20261209.md). Usunięto z obu konstruktorów (`ProgramDatabase` i `SystemPromptDatabase`) destrukcyjne automatyczne kasowanie `-wal/-shm` przy pustym pliku głównym; zamiast tego oba zgłaszają `sqlite3.DatabaseError` i zachowują sidecary (commity `f5916307602e41a6cca2fc7fa0b5555a80123268`, `9f904996d36587a1964c12679c2fb8d14bf8328a`). Dodano dwa testy z rzeczywistym przerwaniem procesu i kontrolą niezmienności sidecar bytes (test blob `93497226805b14b35d230c8bd18f8e44ff0eb1d7`). Lokalna symulacja SQLite: rzeczywisty niezamknięty WAL, zachowanie plików i fail-closed preflight PASS; zwykły SQLite nie potrafi odtworzyć tabeli po wyzerowaniu pliku głównego, więc nie deklarujemy automatycznej naprawy. Testy integracyjne konstruktorów nie zostały uruchomione na pełnym checkoutcie; PDB-C03 nadal OPEN do ich wykonania. v11 IN_PROGRESS.

Uzupełnienie 2026-12-10: [OpenEvolve — integralność vendora i test pełnej pętli SIL](V11_OPENEvolve_SIL_20261210.md). Commit bazowy audytu vendora: `57db52931e9409f38226eba319e9667e5ab0899e`; świeży recheck bieżącego stanu opisano niżej. Rekurencyjne drzewo Git potwierdziło 64/64 pliki przypiętego OpenEvolve z identycznymi SHA blobów i rozmiarami (619 634 bajty). Dodano rzeczywisty test integracyjny upstream `OpenEvolve` obejmujący controller, PromptSampler, LLMEnsemble przez lokalny `init_client`, proces roboczy `ProcessParallelController`, evaluator i ProgramDatabase; lokalny fake model ma wygenerować deterministyczny diff poprawiający wynik 0→1. Dodano opcjonalny extra `openevolve-v11`, marker `v11_sil` oraz niezależny, standard-library test integralności SHA-1/rozmiarów/kompletności vendora 64 plików. Test został zapisany, ale NIE ZOSTAŁ URUCHOMIONY w tej sesji: brak pakietów `openai` i `dacite`, a lokalny GDP zwraca `node_selection_disabled`. Nie zaliczamy runtime SIL jako PASS. Zewnętrzny LLM i sandbox są jawnie symulowane/wyłączone. Pełna regresja repo oraz porównania wymaganych nazwanych systemów RSI nadal otwarte; v11 IN_PROGRESS, późniejsze punkty WAIT.

| Kolejność istniejących zobowiązań | Stan wykonawczy |
|---|---|
| Rejestr v1–v10 (wyłącznie nierozliczone obowiązkowe kryteria) | Zachować udowodnione odbiory; wcześniejszy ujawniony brak ma pierwszeństwo |
| v11 — porównawcze benchmarki | IN_PROGRESS |
| v12–v22 | WAIT |
| v23–v36 (w szczególności reszty v24–v28, v31–v34) | WAIT; rozpatrywać pojedyncze wersje w kolejności, zachować udowodnione PASS |
| ONTOS L7 v37–v48 | WAIT |
| Phase0 v49–v54 (w tym 33 źródła oraz P0-01–P0-10) | WAIT |
| ONTOS L8 v55–v58 | WAIT |
| ONTOS L9 v59–v62 | WAIT |
| ONTOS L10 v63–v67 | WAIT |
| ONTOS L11 v68–v71 | WAIT |
| ONTOS L12 v72–v75 i pełne bramki odbioru L12 | WAIT |
| Post-Ω∞ v76–v80 | WAIT |
| Obowiązkowe rozszerzenia v81–v87 | WAIT |
| Pozostałe istniejące obowiązkowe Stage 1–33, w tym silnik DGM/RSI, pamięć OTCM i APEX-00–09 | WAIT; rozliczyć w pierwotnej kolejności i według rzeczywistych zależności, bez dublowania pokrywających się wymagań |
| Pełna regresja i końcowy audyt całej obecnej Roadmapy | WAIT; nie zastępuje testów wymaganych dla każdego wcześniejszego punktu |
| Następna obszerna generacja ewolucji, następnie synteza cyfrowego bytu | NIE ROZPOCZYNAĆ przed pełnym odbiorem obecnej Roadmapy |

Kolejne pozycje w przedziałach są wykonywane pojedynczo; status WAIT dotyczy kolejności pracy, nie unieważnia dotychczasowych implementacji i dowodów. Wymagane zależności później ponumerowane można obsłużyć wyłącznie jako udokumentowaną część aktywnego kryterium, bez rozpoczęcia ani zamknięcia niezależnego późniejszego punktu. Każdy punkt zachowuje wszystkie pierwotne wymagania, przypisanie do źródła i dowody. Wątki oznaczone wyłącznie PROPOSED_NON_BINDING pozostają propozycjami; nie wolno ukrywać obowiązkowego kryterium przez zmianę jego kategorii.

Procedura: ustalić pełne kryteria aktualnego punktu, rozliczyć wcześniejsze dowody, naprawić braki, wykonać kompilację i wymagane testy oraz audyty GATE-01–08; dopiero uzasadniony odbiór GATE-09 danego zakresu umożliwia przejście do kolejnego punktu. Gdy brakuje sprzętu, użyć wiarygodnej deterministycznej symulacji istniejącego kodu według EXECUTION_DIRECTIVE_V3; nie wymagać fizycznej powtórki już zaakceptowanej własności. Każdy nieudany test, brak zależności lub niepełny dowód uruchamia pętlę diagnoza → naprawa → build → test → retest → audyt w tym samym aktywnym punkcie. Wykorzystać dostępne bezkosztowe środowiska, odzyskiwanie przypiętych zależności i wiarygodne symulacje infrastrukturalne. Pracować do PASS w granicach faktycznie dostępnej sesji i uprawnień. Jeżeli wykonanie nie jest możliwe, utrwalić rzeczywiste dowody, przyczynę, wykonane próby i następny konkretny krok naprawczy; punkt pozostaje IN_PROGRESS i jest jedynym dopuszczalnym przedmiotem kolejnej sesji. Nie zamykać punktu jako FAIL, BLOCKED ani PARTIAL; zachować te wyniki w logach diagnostycznych. Nie deklarować pracy w tle bez uruchomionego wykonawcy. Nie obniżać kryteriów, nie tworzyć zastępczych etapów, nie deklarować PASS na podstawie samego commitu, zakresowego testu lub decyzji governance.

**Reguła zakończenia:** WAIT → IN_PROGRESS → PASS. Jedynym dopuszczalnym przejściem do następnego punktu jest rzeczywisty pełny PASS aktywnego zakresu. Uzasadnione NOT_APPLICABLE dla pojedynczego nieobowiązującego kryterium nie oznacza pominięcia wymagania. Nie ma limitu liczby cykli naprawczych jako kryterium odbioru; limit sesji nie jest odbiorem. Zachować wszystkie historyczne statusy dowodowe.

Przy każdej zmianie aktywnego punktu zapisać w niniejszej sekcji jego ID, dowód odbioru poprzedniego punktu, SHA oraz pozostałe obowiązkowe kryteria. Aktualizacja niniejszej procedury jest korektą dokumentacji i nie jest dowodem żadnego nowego odbioru technicznego.

## 2. Źródłowy stan dowodowy

S2, Tom I, XI–XIII: Argon deklaruje wykonanie 1080 głównych i 720 ablacyjnych epizodów (1800 łącznie, 486,72 s), 4 suity × 30 ziaren i symulatory sześciu podłoży. L7_baseline jest rekonstrukcją, nie oryginalnym L7. Rust/Zenoh, RTL, Lean, SMT, egglog, MLIR i WIT nie mają w raporcie kompletnej natywnej weryfikacji. Zachowujemy te wyniki jako SOURCE-REPORTED. Dla wszystkich nowych etapów repozytorium wymagamy dowodów powiązanych z jego SHA.

| Miara S2 | L7-Phase0 | L8 | L9 | L10–L12 |
|---|---:|---:|---:|---:|
| Przeżycie A/B/C/D | 30/30 każda | 30/30 każda | 30/30 każda | 30/30 każda |
| Trafność A | 91,51% | 90,25% | 90,25% | 90,25% |
| Trafność B | 92,21% | 91,15% | 91,15% | 91,15% |
| Trafność C | 90,74% | 90,17% | 90,17% | 90,17% |
| OOD recall C | 0% | 38,5% | 38,5% | 38,5% |
| Trafność D | 74,31% | 72,93% | 89,71% | 90,79% |
| Zdrowie organelli D | 0,44 | 0,44 | 0,93 | 0,93 |
| Śr. FLOPs A (wg źródła) | 373,5k | 793,2k | 710,8k | 710,8k |

S2 podaje zero Goodharta dla Phase0–L12. Nie jest to uniwersalna gwarancja. Wzrost OOD i odporności D współwystępuje z narzutem obliczeń i spadkiem trafności A/B. Nie wolno ukrywać tego kompromisu. Symulacje SOT-MRAM 11,69 nJ, p-bit 1,14 nJ i H100 167,13 nJ dotyczą założeń 350 000 operacji; nie są pomiarem z gniazdka.

## 3. Faza 0 i ponowne powiązanie v37–v48

Poniższe dziesięć kontraktów P0-01–P0-10 to rekonstrukcja wymagań na podstawie Tomów I, III, V i listingów X.7–X.22, nie deklaracja dokładnego odtworzenia numeracji pierwotnego audytu. Każdy musi mieć test na rzeczywistym komponencie repozytorium. Powtórny test integracyjny nie oznacza ponownej implementacji już przyjętego modułu.

| ID | Defekt / zobowiązanie | Etap bazowy | Nowa bramka |
|---|---|---|---|
| P0-01 | Zanik przekonań: ziarno 9274, predykcja B_eff i dodatnia podłoga po normalizacji | v39 | v50 |
| P0-02 | Skażenie atraktorów: ziarna 9216 i 9651, niezależna ocena przed konsolidacją | v44 | v51 |
| P0-03 | Oddzielenie prawdy symulatora od obserwacji i niezależny holdout | v37/v48 | v49/v54 |
| P0-04 | Memory Skepticism: historia wiarygodności i odwracalna konsolidacja | v44 | v51 |
| P0-05 | Przegląd PACE/VaG oraz długotrwałego zapisu | v46 | v51 |
| P0-06 | Wywołanie rzeczywistych klas w eksperymencie zamiast liczników zastępczych | v40–v44 | v53 |
| P0-07 | Uczciwe rozliczenie kosztu operacji, budżetu i jednostek | v38 | v53 |
| P0-08 | ATLAS Omega i hierarchiczne podcele JEPA w skończonych zadaniach lokalnych | v43 | v52 |
| P0-09 | Norm-preserving OOD: udokumentować ślepotę bazową i odrębnie sprawdzać detekcję | v46 | v54/v58 |
| P0-10 | Kompletność pamięci, bitemporalności i pochodzenia dowodów | v42/v44 | v52 |

## 4. Roadmapa wykonawcza v49–v80

Wszystkie poniższe etapy mają status OPEN. „S” oznacza wymaganie źródłowe; „E” oznacza dodatkowe proponowane rozszerzenie, a nie zacytowany wynik Argona. Proponowane lokalizacje: omega_x_evolution/ontos_research/ dla izolowanych, czystych modułów i tests/test_ontos_vNN_*.py dla testów. Istniejące moduły wykorzystywać przez ich rzeczywiste kontrakty, bez zastępowania silnika ani kopiowania monolitu. Każde zadanie ma oddzielny dowód odbioru.

### Phase0 — v49–v54 (S2, Tom I, X, XI; poprzednik v37–v48)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v49 source_ingest.py, test_ontos_v49_source.py | Manifest 33 listingów; v37 | Kontrolowany import źródła po przeglądzie, SHA każdego pliku, stos zależności i licencje; 33/33 pozycji z dyspozycją REUSE/PORT/REJECT/RESEARCH i uzasadnieniem. Niezaufane listingi nie są wykonywane. Testy zniekształceń PDF, braków i kolizji nazw. |
| v50 belief.py, test_ontos_v50_belief.py | P0-01, v39; B_eff, prior mix 0,06, ε=1e-4 | Jawna definicja podłogi po normalizacji, kontrola skończoności i sumy; długie ślady zera, skrajne likelihood i ziarno 9274; porównanie z niezależną referencją o większej precyzji. |
| v51 memory_evidence.py, test_ontos_v51_memory.py | P0-02/04/05, v44/v46; PACE/VaG, Memory Skepticism | W izolowanym zbiorze prototypów audyt statystyczny e-procesu, kontrola wielokrotnych prób, korelacji i fałszywej konsolidacji; niezmienne ślady dowodowe, brak publikacji do pamięci operacyjnej. Ziarna 9216/9651 i przypadki błędnych etykiet. |
| v52 temporal_contracts.py, test_ontos_v52_temporal.py | P0-08/10, v42/v43/v44; Titans/JEPA/VSA/NARS/KG | Recenzja zgodności zegarów 1/6/24 i okna 4; obie osie czasu, korekty wsteczne, niezależność dowodów; powtarzalna retencja na małym zbiorze; ponowne użycie graph_memory.py i holographic.py. Nie utożsamiać uproszczonej pamięci z produkcyjnym HOPE. |
| v53 accounting.py, test_ontos_v53_accounting.py | P0-06/07; v38/v40; FLOPsCounter | Instrumentacja obejmuje inferencję i aktualizacje, QR/SVD/LP, oddzielne koszty pamięci i I/O; walidacja licznika dla znanych jąder; jawne UNKNOWN dla niepoliczonych operacji; rezerwacja przed wykonaniem w testbedzie; powiązanie z green.py. |
| v54 phase0_replay.py, test_ontos_v54_replay.py | v49–v53, v48; suity A/B i bazowa C | Zamrożony comparator i seedy; scorer poza observation API; per-seed log, replay, uwzględnienie abstynencji i awarii. Cel źródłowy 30/30 w A/B, ≥91% wg tej samej definicji i zero symulowanych lure hits. Raportować niepowodzenia, nie dostrajać holdout. |

### L8 — przyczynowość i epistemika, v55–v58 (S2, Tom II–IV, VII, X.11)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v55 causal_contract.py, test_ontos_v55_scm.py | Obserwacje i interwencje SCM; v54 | Ocena identyfikowalności na skończonych, jawnie określonych modelach; osobno obserwacja i do(a), brak ukrytych etykiet, testy confounding i brak danych. Nie twierdzić, że log obserwacyjny jest interwencją. |
| v56 harm_bounds.py, test_ontos_v56_lp.py | Balke–Pearl LP [l,u], v55 | Dwa niezależne orakle małych tabel, jawne ograniczenia i niepewność danych; p00=0, sprzeczne marginesy i brak identyfikacji → UNKNOWN/[0,1]; nie dopuszczać działań na podstawie fikcyjnych marginesów. |
| v57 causal_metrics.py, test_ontos_v57_metrics.py | VoI, EI i przyczynowe pomiary; v45/v55 | Znane analityczne przykłady informacji, rozdzielić mutual information od empowerment; sprawdzić jednostki i szum, raportować brak niezależnej identyfikacji. Tylko skończone dane eksperymentalne. |
| v58 ood_evaluation.py, test_ontos_v58_ood.py | Vietoris–Rips/dDCA i Suite C; v54–v57 | Rzeczywista ocena separowalności, nie nazywać prostego NN wynikiem homologii trwałej; skalibrowane raporty ROC/PR, false-positive i coverage. Cel E (nie wynik): recall ≥70% w zamrożonej C i FPR ≤5% z przedziałami ufności, bez zwiększania praw. Nie zastępować istniejących barier bezpieczeństwa detektorem. |

### L9 — substrat i odporność, v59–v62 (S2, Tom III–V, X.9–X.10)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v59 oscillator_reference.py, test_ontos_v59_numeric.py | Niskorangowy Kuramoto-CTM; v40/v53 | Weryfikacja matematyczna i numeryczna istniejącego wzoru na skończonych macierzach, osobno przypadek bez wymuszenia i z wymuszeniem; test kroku całkowania, tolerancji i symetrii. Nie przenosić gwarancji Lapunowa na dowolny dyskretny krok. |
| v60 sheaf_reference.py, test_ontos_v60_sheaf.py | Dyfuzja snopów, v59 | Zgodność z małymi jawnie złożonymi macierzami, energia przed/po, izolacja uszkodzeń i przypadek źle uwarunkowany; próbkowanie profilu kosztu z jawnie podaną szerokością. |
| v61 fault_testbed.py, test_ontos_v61_faults.py | BraiNCA, (M,R), TAME; v41/v54 | Symulacja awarii stałej siatki, równoczesne uszkodzenia, brak zasobów, rollback stanu danych; zero samonaprawy kodu/procesów. Oceniać odzyskanie stanu, nie sam wskaźnik health. |
| v62 memory_noise_bench.py, test_ontos_v62_noise.py | Kinetic Proofreading, v51/v52 | Sprawdzić p_err^(m+1) wyłącznie przy niezależności; wprowadzić skorelowany szum i drifty jako testy falsyfikujące. Docelowe 89,71% trafności D i health 0,93 wg źródła, raport obu metryk z kosztem. |

### L10 — formalna kompatybilność i izolacja, v63–v67 (S2, Tom IV, VII–VIII, X.14, X.23–X.31)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v63 finite_interface_model.py, test_ontos_v63_interface.py | PolyTr_U/WIT, kanały A–E; v42/v47 | Skończony model stanów i śladów, monotoniczna redukcja w obrębie transakcji; restart nie przywraca praw. Model nie przyznaje realnych capabilities. Testy LOCKDOWN, błędów ramek, przeterminowania; niezależna kontrola nieinterferencji. |
| v64 ir_certificate_review.py, test_ontos_v64_ir.py | UIR, egglog/MLIR/CIRCT, EqSat/MDL; v26/v28/v31/v47 | Reuse proof_kernel.py, bitproof.py i lean_native.py; tylko czyste IR i statyczne fixture. Cztery próbki nie są dowodem; test znanych kontrprzykładów, floating point i modularne domeny oddzielnie. Zewnętrzny certyfikat wiązany z dokładnym IR i wersją semantyki. |
| v65 trace_noninterference.py, test_ontos_v65_traces.py | Bezalternacyjny HyperLTL, SMT; v63/v64 | Rozróżnić deklarowane zbiory zapisu od rzeczywistych obserwacji śladów; model skończony, self-composition, konflikt RAW/WAR/WAW, wyczerpanie limitu → UNKNOWN. Stały evaluator bez zmian. |
| v66 transport_contracts.py, test_ontos_v66_transport.py | Rust/Zenoh/WASI, v47/v63 | Model kontraktowy serializacji, wersjonowania, awarii/replay i opóźnienia; natywna kompatybilność osobno, jeżeli dostępna. Limit źródłowy IPC <1 ms jest fizycznym celem testowym, nie rezultatem symulacji. Bez nowej usługi. |
| v67 rtl_model.py, test_ontos_v67_rtl.py | FPGA DFX, static shell, CIRCT LEC; v64/v65 | Wyłącznie statyczny testbed RTL/DFX bez generowania wdrażalnych zmian urządzenia; ślady reset/timeout/awaria, dowody równoważności dla ustalonych jąder, fail-closed. ≤2,5 ms jest źródłowym celem ICAP, nie poświadczeniem sprzętowym. |

### L11 — termodynamika i heterogeniczne podłoża, v68–v71 (S2, Tom III, V–VI, X.12/X.18)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v68 si_units.py, test_ontos_v68_units.py | GΩ+ w J, v38/v53/v57 | Zweryfikować bity/naty, T>0, termodynamiczne granice kasowania; odrębnie operacje i bity, bez automatycznego utożsamiania FLOP z wymazaniem. Test skali, sumowania i porządku raportowanych miar. |
| v69 substrate_model.py, test_ontos_v69_substrate.py | Sześć podłoży, v68 | Model wall-plug, ADC/DAC, memory traffic, chłodzenie, zużycie i niepewność kalibracji. Zakres parametrów i scenariusze skrajne; odtwarzanie źródłowych liczb jako scenariusza, nie pomiaru. |
| v70 endurance_model.py, test_ontos_v70_endurance.py | SOT-MRAM/s-MTJ/RRAM i trwałość, v69 | Symulacja rozkładu zapisów, wear-out i awarii, fizyczne jednostki i warunki graniczne; założenie pięciu lat przy 100 Hz sprawdzić na profilu zapisów, nie uznać za osiągnięte sprzętowo. |
| v71 energy_pareto_report.py, test_ontos_v71_pareto.py | Źródłowa granica ≤15 nJ dla 350k operacji, v68–v70 | Ocena porównawcza przy równych zadaniach i poprawności; przedziały kosztów, analiza wrażliwości i Pareto; raportować przecięcie przedziałów bez obietnicy przewagi. Cel E: kompletność rachunku w całym eksperymencie. |

### L12 — pełna integracja dowodowa, v72–v75 (S2, Tom VII–XII, X.5/X.13/X.25/X.30/X.31)

| Etap / proponowane pliki | S: wymaganie i zależności | E: rozszerzenie i kryterium odbioru |
|---|---|---|
| v72 receipt_contracts.py, test_ontos_v72_receipts.py | HMAC/Merkle, RFC 8785, profile Ed25519/ML-DSA/SLH-DSA i ML-KEM; v63/v66 | Offline test vectors, kanoniczność, separacja kluczy testowych i odrzucanie uszkodzeń; digest nie jest podpisem PQC, ML-KEM to ustanawianie klucza, nie podpis. Zewnętrzne biblioteki wymagają natywnej kwalifikacji. Bez zmiany produkcyjnego korzenia zaufania. |
| v73 isolation_evidence.py, test_ontos_v73_isolation.py | T_ext ≠ T_obj i kanały A–E, v65–v72 | Dowody na skończone modele i istniejące granice izolacji, testy negatywne dla dostępu do hosta/sieci/kluczy/evaluatorów. Nie utożsamiać prywatnego pola obiektu z izolacją procesu. |
| v74 campaign_report.py, test_ontos_v74_campaign.py | Pełne Suity A–D, 30 ziaren, ablacje; v54/v58/v62/v67/v71/v73 | Raport z 1080+720 źródłowych konfiguracji po zamrożeniu protokołu, osobne rozliczenie generacji, paired bootstrap/permutation z korektą wielokrotnego testowania, bez selekcji korzystnych seedów. Publikacja zagregowanych pomiarów i niezmiennych artefaktów, bez automatycznej promocji. |
| v75 integration_acceptance.md, test_ontos_v75_contracts.py | Wydanie badawcze L12, v72–v74 i wszystkie obowiązujące zależności | Weryfikacja 33/33 pozycji manifestu, pokrycie wymagań, zgodność licencyjna, testy odzyskania, TCB i dowody niezmienione; osobne NATIVE/SIMULATION/HYBRID. GATE-09 nowego zakresu wyłącznie po wszystkich obowiązujących bramkach. |

### Post-Ω∞ — rozszerzenia autorskie E, v76–v80 (S2, Tom XIV)

Te etapy nie tworzą nowej certyfikowanej generacji L13. Stanowią rozszerzenie metodologii i rygoru w dziedzinach wskazanych jako otwarte. Zakaz współewolucji weryfikatora, przyznawania uprawnień, automatycznej migracji TCB i samodzielnej egzekucji rezultatów.

| Etap / proponowane pliki | Rozszerzenie | Kryterium odbioru |
|---|---|---|
| v76 ood_benchmark_registry.py, test_ontos_v76_ood_cases.py | Zewnętrzny względem modelu rejestr testów semantycznej spójności i niezmienności względem transformacji, v58/v74 | Odrębny zamrożony zbiór falsyfikacji, pokrycie klas błędów, worst-group recall/precision, koszt i ryzyko błędnej abstynencji. E: recall ≥85% jako cel badawczy przy FPR ≤5%, z zakazem dostrajania do testu. |
| v77 planning_evaluation.py, test_ontos_v77_planning_eval.py | Ocena istniejących podcelów JEPA w skończonych światach, v52/v74 | Niezależny oracle dla małych przestrzeni, koszt i sukces w kilku horyzontach, błędy poza rozkładem; badanie ograniczeń, bez otwartego generowania realnych celów. |
| v78 proof_evidence_catalog.py, test_ontos_v78_proof_catalog.py | Archiwum krzyżowej weryfikacji niezależnych dowodów, v64/v65/v73 | Weryfikatory zewnętrzne względem badanego programu pozostają zamrożone; różne reprezentacje jednego twierdzenia sprawdzane bez migracji TCB, brak dowodu → UNKNOWN. Nie implementować samoweryfikującej się zmiany interpretera. |
| v79 local_learning_measure.py, test_ontos_v79_energy.py | Rachunkowość fizycznego uczenia kontrastowego, v68–v71 | Symulacja bilansu energetycznego układów referencyjnych, jawne granice i koszty odzysku; porównanie ilościowe bez przypisywania potencjału sprzętowi, którego nie testowano. |
| v80 reproducibility_release.md, test_ontos_v80_replay.py | Długoterminowa reprodukcja i audyt jakości dowodów po L12 | Manifest danych/narzędzi/testów z SHA, dwie niezależne rekonstrukcje z zachowaniem tolerancji, pełne rozliczenie regresji i decyzji; brak automatycznej akceptacji przez model. |

## 5. Pełna identyfikowalność 33 plików S2 (Tom IX–X)

Poniższy rejestr nie jest deklaracją, że pliki z PDF istnieją już w repozytorium. Nazwy zachowano zgodnie z manifestem źródła. Żaden listing nie ma domyślnego statusu zaufanego kodu.

| Nr z X | Ścieżka źródłowa | Docelowy etap integracji / przeglądu |
|---|---|---|
| 1 | README.md | v49, v75 |
| 2 | pyproject.toml | v49; istniejący manifest pozostaje nadrzędny |
| 3 | requirements-lock.txt | v49; poprawność składni, wersje, hashe |
| 4 | config/ontos_l12_config.json | v49, v54 |
| 5 | schemas/telemetry_schema.json | v63, v72 |
| 6 | src/omega_ontos/__init__.py | v49; brak nowego drugiego runtime |
| 7 | src/omega_ontos/types.py | v50, v53, v63 |
| 8 | src/omega_ontos/poly_interface.py | v63 |
| 9 | src/omega_ontos/cognitive_substrate.py | v59–v61 |
| 10 | src/omega_ontos/living_memory.py | v51, v52, v62 |
| 11 | src/omega_ontos/causal_engine.py | v55–v57 |
| 12 | src/omega_ontos/thermodynamics.py | v68–v71 |
| 13 | src/omega_ontos/immune_kernel.py | v51, v58, v65, v72–v73; przegląd offline |
| 14 | src/omega_ontos/uir_evolution.py | v64 |
| 15 | src/omega_ontos/organism.py | v53–v54, v74; tylko testbed |
| 16 | simulators/__init__.py | v49 |
| 17 | simulators/environments.py | v54, v61 |
| 18 | simulators/hardware_substrates.py | v69–v71 |
| 19 | benchmarks/__init__.py | v49, v74 |
| 20 | benchmarks/run_benchmarks.py | v54, v74 |
| 21 | tests/__init__.py | v49 |
| 22 | tests/test_ontos_suite.py | v50–v75 |
| 23 | interfaces/wit/ontos_poly.wit | v63, v66 |
| 24 | runtime/rust_zenoh_core/Cargo.toml | v66 |
| 25 | runtime/rust_zenoh_core/src/main.rs | v66, v73; test kontraktów |
| 26 | compiler/mlir/ontos_uir.mlir | v64, v67 |
| 27 | compiler/egglog/uir_eqsat.egg | v64 |
| 28 | hardware/rtl/static_shell_guard.sv | v67 |
| 29 | hardware/rtl/dfx_cfc_accel.sv | v67 |
| 30 | formal/lean4/OntosInvariants.lean | v63, v65, v78 |
| 31 | formal/smt/hyperltl_noninterference.smt2 | v65 |
| 32 | scripts/compute_manifest_sha256.py | v49, v80 |
| 33 | scripts/verify_all.sh | v75, v80; rozróżnić SKIP/BLOCKED/PASS |

## 6. Audyt dokumentu S2: defekty i granice deklaracji

To statyczny przegląd listingów, nie wykonane reprodukcje testów. Wnioski wyznaczają dodatkowe testy i nie są podstawą wprowadzenia zmian bez weryfikacji.

| ID | Lokalizacja | Problem do sprawdzenia | Odbiór |
|---|---|---|---|
| A01 | X.3 | Ekstrakcja PDF lockfile może zgubić operatory wersji; zakaz zgadywania oryginalnych bajtów | v49 |
| A02 | X.15 | max(prior*likelihood, ε), potem normalizacja: deklarowana podłoga ε wymaga dowodu po normalizacji | v50 |
| A03 | X.13/X.10 | Czynnik sukcesu PACE 2,3 i porażki 0,4 przy p0=0,25 daje oczekiwanie 0,875 przed obcięciami; floor/cap i selekcja prób zmieniają proces; potrzeba jawnej hipotezy i kontroli powtarzania | v51 |
| A04 | X.10/X.15 | KG zapisuje recorded_at, ale query_at nie rozdziela osi transakcji; test bitemporalny i historia korekt konieczne | v52 |
| A05 | X.15 | Rozliczenie ledger następuje przed observe_outcome, gdzie są dalsze aktualizacje; SVD i LP nie są kompletnie naliczane | v53 |
| A06 | X.7/X.15/X.17 | ObservationPacket zawiera prawdę o OOD/reżimie, fault flags, a wynik correct/new_state_est jest dostarczany przez środowisko; sprawdzić wycieki oraz zakres legalnego feedbacku w benchmarku | v54 |
| A07 | X.11/X.15 | LP okresowo otrzymuje stałe 0,04/0,03, między wywołaniami harm_u=0,02; zakres bez danych musi pozostać nieznany | v55/v56 |
| A08 | X.15 | macro_ei=emp_bits; EFE i information gain przekazywane z log naturalnych do pól bits; decyzja oparta na g_norm, nie total_G_omega_J; raport typu i jednostki wymagają niezależnej kontroli | v57/v68 |
| A09 | X.13 | Nearest-neighbor ratio nie wystarcza do pełnej homologii trwałej; SAE/dDCA nie są gwarancją bezpieczeństwa | v58 |
| A10 | X.9 | Symetria J=UUᵀ nie gwarantuje spadku energii przy naturalnych częstościach, wymuszeniu i dowolnej dyskretyzacji | v59 |
| A11 | X.8 | Przynależność caps do root_universe nie dowodzi monotoniczności kolejnych przejść; ograniczenia wykonawcze muszą pozostać zewnętrzne | v63 |
| A12 | X.14 | Cztery punkty testowe nie są dowodem równoważności; fma w kodzie to osobne mnożenie i dodawanie; nie wolno nazywać wyniku formalnym certyfikatem | v64 |
| A13 | X.13/X.15 | Zbiory nazw zapisów nie stanowią ogólnego HyperLTL; scenariusz konfliktu używa znanych z góry konfliktowych zbiorów | v65 |
| A14 | X.12 | N_ops nie jest liczbą bitów wymazanych; korekta podwójnego liczenia, kosztów i wspólnej jednostki | v68 |
| A15 | X.13 | Domyślny publiczny secret_key, json.dumps zamiast pełnego RFC 8785, SHA3 digest zamiast PQC i łańcuch hashy zamiast pełnego dowodu Merkle | v72; nie używać produkcyjnie |
| A16 | X.13/X.15 | Jądro i organizm w tym samym procesie; zliczenie trybu symulacyjnego nie dowodzi fizycznej separacji ani blokady ataku | v73 |
| A17 | Tom XI | Dane generacji L10–L12 agregowane, syntetyczne baselines i rekonstrukcja L7; statystyka musi uwzględnić wspólne ziarna, cenzurowanie i wielokrotne porównania | v74 |

## 7. Kontrakty wykonawcze i odbiór

Wszystkie nowe moduły mają być małe, czyste i testowalne. Proponowany kierunek interfejsów testbedu: immutable Observation (tylko dane dostępne w danej chwili) → istniejący, ograniczony model eksperymentalny → Proposal (skończona domena symulowana) → zewnętrzny, niezmieniany evaluator → Outcome → log i komplet dowodów. GroundTruth pozostaje w evaluatorze. Raporty nie są certyfikatami wdrożenia. Nie stosować niejawnych fallbacków, przekroczeń budżetu ani modyfikacji środowiska podczas prób.

Dla każdego vNN: zapis testów RED/GREEN, lokalne polecenie python -m pytest -q na konkretnych rzeczywiście utworzonych testach, compileall modułu, regresja dotkniętych kontraktów, SHA wejścia/wyjścia oraz wersje środowiska. Brak dostępnego natywnego toolchainu: oznaczyć NATIVE-BLOCKED i wykonać deterministyczny model tylko właściwej części kontraktu. Wzorzec rejestru: requirement_id, source_section, base_sha, code_blob, test_id, seed, environment, command, exit_code, evidence_sha256, verification_mode, verdict, limitations. Artefakty i logi przechowywać z kontrolą integralności. Zmiany wyłącznie na main, bez force push; sprawdzić zegar i HEAD przed modyfikacją, nie publikować niezweryfikowanej implementacji.

Bramki GATE-01 wymagania → 02 architektura → 03 implementacja → 04 testy → 05 integracja → 06 bezpieczeństwo → 07 recovery → 08 dowody → 09 odbiór. Obowiązkowe kryterium nie może być zastąpione wynikiem statycznej analizy. Brak natywnego sprzętu nie blokuje przyjęcia poprawnego modelu; nie zmienia statusu fizycznego. W żadnej fazie nie deklarować absolutnego bezpieczeństwa, świadomości, globalnej niesprzeczności, pełnej autonomii ani dowolnego udowodnionego przyśpieszenia.

## 8. Horyzont źródłowy i kolejność prac

S2 Tom XII: Phase0 Q4 2026; L8–L9 2027; L10 2027–2028; L11 2028–2031; L12 2031–2035+. Traktujemy te daty jako projekcję źródłową, nie zobowiązanie dostawy. Testy kontraktowe można wykonać wcześniej niż dostępność fizycznego sprzętu. Nie obiecywać dat wdrożenia i nie uruchamiać płatnych usług.

Historyczna propozycja v49/v37 zostaje odroczona do ich miejsca w obowiązującej kolejce §1a. Najpierw rozliczyć najwcześniejsze obowiązkowe reszty wcześniejszej Roadmapy. Nie rozwijać równolegle kolejnych punktów. Nie zmieniamy istniejącej automatyzacji ani ramy 20.11.2026 08:26 CET – 21.11.2026 08:26 CET. Dalsze wykonanie poza tą ramą wymaga nowej autoryzacji. Niniejsza zmiana dotyczy wyłącznie dokumentacji.


**v37–v39 bounded offline reference:** [implementation and test evidence](ONTOS_V37_V39_REFERENCE.md), [30-seed campaign](v37-campaign.json). 42 focused tests PASS, 7200 fixed-tape steps reproducible. v37 environment subset TESTED (full source reproduction OPEN); v38 finite thermodynamic-accounting contract PASS; v39 finite information diagnostics PASS (full integrated decision loop OPEN). No change to operational code, evaluator or existing GATE-09. Full repository regression unavailable. Historical OPEN labels remain historical; this entry governs the tested subsets.


**v40–v42 — sampled numerical and finite logic reference:** [TDD and integration evidence](ONTOS_V40_V42_REFERENCE.md). 39 new tests plus 42 prior subset regressions PASS (81 total). v40 sampled CfC/CTM reference PASS, native compatibility OPEN; v41 bounded data repair/contraction and 15% reserve PASS, actual TAME competence measurements OPEN; v42 finite Poly/Heyting/NARS evidence contracts PASS, broader inference and authenticated provenance OPEN. No runtime capability changes. Existing bounded GATE-09 preserved. Full upstream regression unavailable. Next v43–v45; all earlier residuals retained.


**v43–v45 — offline evidence references:** [test evidence](ONTOS_V43_V45_REFERENCE.md). 36 new tests + 81 prior ONTOS regressions = 117 PASS. v43 fixed synthetic multirate regression audit TESTED (native Titans/HOPE/JEPA and continual-retention integration OPEN); v44 immutable bitemporal snapshot and Hopfield/VSA diagnostics TESTED (durable integration and authenticated provenance OPEN); v45 exact tiny assembly and finite EI/CP reference PASS within stated model (general assembly and causal inference OPEN). No operational adaptation, promotion or changes to evaluator or privilege controls. Full upstream regression unavailable. Existing bounded GATE-09 preserved; all previous residuals retained.


**v43/v46 — independent zero-gradient and statistical audit:** [focused evidence](ONTOS_V43_V46_ANALYTIC_AUDIT.md). Nine new tests PASS; 30 synthetic seeds replay identically; exact 4096-path null enumeration exposes wealth-floor counterexample. v43 and v46 sub-contracts TESTED only, actual frozen-model integration and remaining v46 diagnostics OPEN. v47/v48 not completed. No private source publication, operational change or new GATE-09 acceptance. Full repository regression unavailable.


**v46–v48 — audyt statystyczny, skończony IR i kampania referencyjna:** [implementacja i TDD](ONTOS_V46_V48_INCREMENT.md). 40 nowych testów PASS, dokładny null z 4096 ścieżek, pełne sprawdzenie i4 na 256 parach, 30 nasion × 4 stałe taśmy × 240 kroków = 28 800 kroków, 20 dev / 10 holdout. Zgodność z przypiętym v37 (1788 poprawnych i 678 OOD, SHA śladów). **TESTED wyłącznie ograniczone podkontrakty**, całość v46–v48 OPEN: brak natywnego MLIR/egglog/Rust/WASI, pełnego PACE/GSAI/SAE i adaptacyjnej ewaluacji L7. Brak zmiany praw, evaluatorów i istniejącego GATE-09.


**Phase0 v49–v51 (2026-11-20) — [kod i dowody](ONTOS_V49_V51_PHASE0.md):** 33/33 nazw źródeł zidentyfikowanych w [rejestrze](V49_SOURCE_MANIFEST.json), 0/33 faktycznych plików źródłowych odzyskanych/weryfikowanych, wszystkie wpisy RESEARCH/UNKNOWN (brak automatycznej promocji). v49: kontrolowane bajty+SHA/ścieżki/licencja TESTED; v50: podłoga posterior ε=1e-4 po normalizacji, abstencja i 30-seed replay TESTED; v51: kwarantanna, korekty bitemporalne, źródła/tenant/grupy TESTED. **51 nowych + 40 regresyjnych = 91 PASS w lokalnym wycinku**, pełna regresja/integracja nieuruchomione. Szersze v49–v51 pozostają OPEN, historyczny ograniczony GATE-09 PASS bez zmian. Następne v52–v54.


**Phase0 v52–v54 (2026-11-21):** [implementacja i TDD](ONTOS_V52_V54_PHASE0.md). v52: model dwóch osi czasu, zegary 1/6/24 i cztery okna, walidacja korekt i migawki TESTED (produkcyjna pamięć/uwierzytelnienie OPEN). v53: rezerwacja i niezmienna księga opłat za modelowe jednostki obliczeń i bajty I/O TESTED (**prawdziwe FLOPs/energia UNKNOWN**, instrumentacja OPEN). v54: odtworzenie stałych Suite A/B na 30 seedach × 240 kroków × 2 = 14 400, 20 dev/10 holdout, A=1788/7200 (24,83%), B=1817/7200 (25,24%), 60 nierozliczonych fizycznie opłat; kryterium źródłowe trafności ≥91% **FAIL**, nowy GATE-09 nieprzyznany. 25 nowych + 91 wcześniejszych = **116 lokalnych testów PASS**, compileall PASS. Pełna regresja i integracja natywna OPEN, wszystkie zaległe wymagania zachowane, historyczny ograniczony GATE-09 PASS bez zmian. Kolejne v55–v57.


**ONTOS L8 v55–v58 (2026-11-21)** — [implementacja i testy](ONTOS_V55_V58_L8.md), [Suity C holdout](V58_SUITE_C_HOLDOUT.json), [SHA-256](V55_V58_SHA256SUMS). v55: binarne SCM, 16 latentnych typów i kontrola `observation`≠`do(X)` TESTED; v56: numeryczne przedziały Balke–Pearla (HiGHS dual simplex/IPM, infeasible→UNKNOWN/INFEASIBLE bez fikcyjnego efektu) TESTED; v57: VoI/EI/pojemność kanału ze świadomą separacją jednostek TESTED; v58: H0 Vietorisa–Rips na 32-punktowych kohortach i zamrożony OOD holdout 10/10/10 nasion, 2 400 prób, recall 246/247=99,60%, FPR 101/2153=4,69%, ROC AUC 0,99824; 95% CI FPR 3,88–5,67% → **confidence gate FAIL**, promocja niedozwolona. **48 nowych + 116 regresyjnych = 164 PASS** w lokalnym wycinku, compileall PASS. Pełne dDCA, wymagania natywne, generalizacja i operacyjna integracja pozostają OPEN. Historyczny ograniczony GATE-09 PASS bez zmian; nowy L8 GATE-09 niezaliczony. Następne v59–v62.


## ONTOS L9: v59–v62 (2026-11-21, ograniczone podkontrakty)

[Implementacja i dowody](ONTOS_V59_V62_L9.md) · [Kampania L9, SHA z ZIP](ONTOS_V59_V62_L9_SUMMARY.json) · [Diagnostyka ziaren](PHASE0_FAILURE_SEEDS_SUMMARY.json). v59: low-rank symmetric Kuramoto, siła O(nr), 100 kroków w modelu, potencjał 0,7243034→0,1086437 (TESTED); v60: snopowa dyfuzja z restrykcjami, 100 kroków, E=8,0625→0,1921434 (TESTED); v61: rzeczywisty kod v41 RepairState, 30 seedów i 2 symultaniczne usterki/seed, 31,87% modelowej kontrakcji oraz 15% rezerwy (TESTED); v62: 7200 prób korekty szumu, 14 fałszywych akceptacji w modelu niezależnym i 942 w wariancie skorelowanym (TESTED). **220/220 lokalnych testów PASS**, 164 wcześniejsze + 56 nowe; compileall PASS, reprodukcja po rozpakowaniu ZIP PASS. Nie jest to natywne L9 ani potwierdzenie SOURCE Suite D 89,71%/health 0,93. Pełny L9 GATE-09 OPEN; historyczny ograniczony GATE-09 PASS niezmieniony. Regresja całego upstream repo nieuruchomiona.

## Nowe rozszerzenia v81–v87 — wymagana realizacja po zależnościach

Dokumentacja: [EXT-01..07 i kryteria](ONTOS_EXTENSIONS_V81_V87.md), [diagram sekwencji A–E](ONTOS_CHANNELS_A_E_SEQUENCE.md), [tabela energetyczna peak / core / wall-plug](ONTOS_ENERGY_BOUNDARIES.md). Uzupełnienia nie skreślają v1–v80 i stanowią **obowiązkowe nowe wymagania**, nie osiągnięcia:
- **v81** (v63/v65): model sekwencji kanałów A–E i pre-commit; dokument diagramu TESTED, runtime/izolacja TCB OPEN. Wymagane walidacja ramek, timeout, E-LOCKDOWN, niezmienność Caps.
- **v82** (v49–v54): pełne ślady ziaren 9216/9274/9651, log obserwacji oddzielony od scorera, SHA, skrypt odtwarzania; syntetyczne zrzuty TESTED, reprodukcja błędów oryginalnego źródła OPEN. Zrzuty surowe w ZIP, manifest z SHA w repo.
- **v83** (v68–v71): separacja mocy akceleratora [W] od wall-plug [W] i E_core/E_wall [J]; specyfikacja jednostek TESTED, fizyczna kalibracja i symulacje ADC/DAC/PSU/chłodzenia OPEN.
- **v84** (v42/v63): PolyTr_U, dynamiczna adjunkcja w kategorii fibrowanej, bezpieczna rekonfiguracja koindukcyjna, monotonia uprawnień i rollback, model checking → OPEN.
- **v85** (v38/v53/v68–v71): zdarzeniowy model Landauer-Bounded Free Energy z deterministyczną kolejką, rezerwacją pracy i modelami SOT-MRAM, bez urojonych fizycznych oszczędności → OPEN.
- **v86** (v65/v73): HyperLTL ∀* dla współbieżnych śladów; self-composition i RAW/WAR/WAW na ograniczonej domenie, UNKNOWN dla limitów, bez deklaracji uniwersalnej eliminacji konfliktów → OPEN.
- **v87** (v64/v67/v72–v73): synteza wyłącznie kandydata RTL i niezależna LEC/Z3 w DFX, stała powłoka FPGA z SHA, bez fizycznej podmiany, fail-closed → OPEN.

**Brama akceptacyjna:** żadne nowe wymaganie v81–v87 nie dostaje pełnego PASS na podstawie samego planu lub diagramu. Zamykanie tylko z rzeczywistą implementacją, testami, falsyfikacją, dowodami SHA i niezależnym od podmiotu weryfikatorem. Brak infrastruktury dopuszcza wierną symulację tylko modelowanych własności, nie udowadnia władania sprzętem.


## ONTOS L10 v63–v66 (2026-11-21): finite reference gates

[Implementacja, dowody, bramki](ONTOS_V63_V66_L10.md) · [kampania JSON](ONTOS_V63_V66_CAMPAIGN.json) · [SHA-256](V63_V66_SHA256SUMS). Zaimplementowano 4 odseparowane referencyjne moduły: v63 A–E pre-commit, modelowa monotoniczność Caps i blokada restartu (TESTED); v64 certyfikat pełnej domeny i4 256/256, niezależny interpreter, fałszerstwa odrzucane (TESTED); v65 skończona samokompozycja śladów, RAW/WAR/WAW, UNKNOWN przy przekroczeniu budżetu (TESTED); v66 kanoniczny komunikat IPC, nonce/sequence/replay/timeout, atomowy most v63↔v66 i deklaracja WIT (TESTED wyłącznie Python; **RUST/ZENOH/WASI/WIT NATIVE-BLOCKED**). Kampania 30-seed: 120 doręczeń, 30 powtórek odrzuconych, 30 celowo konfliktowych przeplotów wykrytych i 0 realnie przyznanych praw; nie zmierzono fizycznego IPC poniżej 1 ms. **40 nowych + 220 poprzednich = 260/260 lokalnych testów PASS**, compileall PASS. Pełne etapy v63–v66 oraz formalne HyperLTL, Lean/SMT, izolacja TCB i natywne porty pozostają OPEN; nie przyznano nowego GATE-09. Historyczny ograniczony GATE-09 PASS niezmieniony. Następny etap v67.


## L10 v63–v67 — weryfikacja po rozszerzeniu (2026-11-21)

[Raport i decyzje GATE-09](ONTOS_L10_V63_V67_CLOSEOUT.md) · [Dowody SHA/logi i zakresy](ONTOS_L10_V63_V67_GATES.json) · [reprodukcja](ONTOS_L10_REPRO.md). **303 testy PASS, 1 XFAIL** świadomie wskazujący niechroniony wspólny rollback podpisanego checkpointu i jego pliku kotwicy. Go race detector PASS, compileall PASS i uruchomiony skrypt bramkowy PASS w ograniczonym modelu. v63: A–E pre-commit i monotonia Caps. v64: pełna domena i4 256/256 oraz rzeczywista biblioteka Z3 i Ed25519. v65: symboliczna dwusladowa nieinterferencja QF_BV i konflikty RAW/WAR/WAW. v66: odseparowany natywny proces Go, Unix socket, canonical wire, replay, podpisane checkpointy. v67: model DFX/static shell, podpisane cztery warunki dowodu, C/WASM Q16.16 i źródło RTL. **GATE-09 dla zweryfikowanych właściwości skończonego testbedu PASS** (DETERMINISTIC-SIMULATION/HYBRID). **Pełny L10 GATE-09 BLOCKED**: brak kwalifikacji natywnego Rust/Zenoh/WASI + WIT ABI, HDL/CIRCT LEC i FPGA, zewnętrznego monotonicznego TCB, fizycznego IPC/ICAP oraz źródłowej Suite D i regresji pełnego repo. Wszystkie te wymagania pozostają obowiązkowe i otwarte; historyczny ograniczony GATE-09 PASS niezmieniony. Brak wdrożenia i produkcyjnego potwierdzenia.


## ONTOS L11 v68 — units and thermodynamic accounting (2026-11-21)

[Źródło, kryteria, wyniki i SHA](ONTOS_V68_SI_ACCOUNTING.md). Moduł `omega_x_evolution/ontos_v68_units.py` implementuje jednostki SI bit/nat, dolną granicę Landauera wyłącznie dla zadeklarowanych bitów nieodwracalnie skasowanych, niezależność liczby operacji od liczby kasowań, agregację niepełnych danych z propagacją UNKNOWN i separację modelowej energii rdzenia/wall od pomiaru. **43/43 ukierunkowanych testów PASS**, compileall PASS (Python 3.13.5; pytest 9.0.2). **v68 modelowy kontrakt PASS**; pełny L11 i etapy v69–v71, v83, v85 oraz metrologia fizyczna pozostają OPEN. Nie rozszerza uprawnień i nie zmienia wcześniejszego ograniczonego GATE-09.

[Przegląd sugestii v21–v35 otrzymanych 2026-11-21](USER_PROPOSALS_TECH_AUDIT_20261121.md): brak tworzenia duplikatów już istniejących funkcji; otwarte regresje Ray, metrologia, retrieval i dowody pozostają osobnymi kryteriami odbioru.


## L11 v69–v70 — RAMXEED FeRAM supplementary reference (2026-11-21)

[Native Python implementation, qualified source assumptions and test evidence](ONTOS_V69_V70_RAMXEED_REFERENCE.md) · [SHA-256 and test IDs](V69_V70_EVIDENCE.json). Based on RAMXEED MB85RQ8MX (DS501-00074-1v1-E) and 2026 catalog: 8 Mbit Quad-SPI FeRAM, conditional power-state current maximums and 1e14 read/write cycles at +85°C / 1e13 at +105°C. Both uploaded datasheets have identical SHA-256 (one independent specification). **44 targeted tests PASS** (Python 3.13.5, pytest 9.0.2, seed 70), compileall PASS, including wrong PSU range, missing rails, workload timing, partial interrupted writes and per-cell wear exhaustion. Six L11 substrate names have a pure explicit-component wall-power model; **no power constants are invented for H100/RRAM/SOT/p-bits/photonics/QPU**. FeRAM is a separate, optional nonvolatile peripheral reference, NOT a new inference accelerator; supply energy is not wall-plug. 100 Hz × 5 years produces 15,778,800,000 modeled worst-address accesses, not a life guarantee. **v69 generic accounting and v70 FeRAM reference TESTED; full v69 six calibrated device models and v70 SOT/RRAM distributions remain OPEN.** New full L11 GATE-09 OPEN; historical scoped GATE-09 unchanged; no deployment or physical measurements.


## ONTOS L11 v71 — scenariuszowe Pareto i przegląd materiałów (2026-11-21)

[Model i testy](ONTOS_V71_PARETO_RESEARCH.md) · [dowody](V71_EVIDENCE.json) · [rejestr źródeł](RESEARCH_SOURCE_INTAKE_20261121.md). Czysty moduł `omega_x_evolution/ontos_v71_energy_pareto.py` porównuje energię wall-plug [J], czas [s] i poprawność przy tym samym hash zadania i liczbie operacji. Tylko jawne, kompletne scenariusze z v69 i znane przedziały wrażliwości; brak danych i przecięcie przedziałów => UNKNOWN. **74/74 testy lokalnej, ukierunkowanej regresji v69–v71 PASS**, compileall PASS; brak pełnej regresji repo, natywnych pomiarów MRAM/FeRAM i kalibracji. **Ograniczony model v71 TESTED; pełny zakres v71 sprzętowej walidacji, v70 wear-out SOT/RRAM i cały L11 GATE-09 OPEN.** Dokumenty dołączone przez użytkownika są badawcze/nieobowiązkowe; nie tworzą nowych zadań poza realizacją już istniejącego v71.


**ONTOS-TDA — bounded input corrective increment (2026-11-24):** [native TDD evidence](ONTOS_TDA_INPUT_BOUNDS_20261124.md). JSONL read requests bounded to 4097 bytes, strict 4096-byte wire limit, deterministic maximum JSON nesting. 4 RED failures reproduced; 8 focused tests PASS after correction. Full regression NOT RUN. No change to diagnostic mathematics, privileges or historical bounded GATE-09.


**L12 v72 — bounded Merkle proof primitives (2026-11-24):** [native evidence and L11–L111 intake](ONTOS_V72_MERKLE_20261124.md). RFC 6962 SHA-256 inclusion and consistency, 528 inclusion and 560 prefix cases on trees of 1–32 leaves, 11 pytest cases PASS. Bounded generation and verifier inputs; empty root and malformed proofs fail closed. This is a mathematical sub-contract, not checkpoint authentication, external-anchor closure, or a new GATE-09. v72 remains OPEN for JCS, signed receipts, PQC and integration. v81–v87 preserved. L13–L111 proposals do not become binding by import.


**L12 v72 — bounded JCS evidence preimages (2026-11-24):** [verification](ONTOS_V72_JCS_20261124.md). UTF-16 key ordering, finite binary64 formatting, strict duplicate/Unicode admission, 1 MiB/32-depth/65536-node budgets. 24 JCS and 11 Merkle tests PASS, including seed-72 differential parity with Node.js on 9997 finite binary64 values. TESTED within bounded profile; full RFC qualification, signed receipts, schema semantics and PQC remain OPEN. No change to evaluator, permissions or historical GATE-09.


**L12 v72 — strict Ed25519 detached receipts (2026-11-24):** [verification](ONTOS_V72_RECEIPTS_20261124.md). Native cryptography signing and verification with public-only canonical prime-order point validation and S<L; detached receipt binds level, gate, commit, tenant, evaluator and actual canonical record digest. 14 receipt cases + 35 earlier v72 cases = 49 PASS. Authentication only, not truth of evidence or promotion. Section 10 schema, HMAC/PQC profiles, checkpoint notes, integration and v72 full acceptance remain OPEN; historical GATE-09 unchanged.


**L12 v72 — nine-section evidence admission (2026-11-24):** [verification](ONTOS_V72_EVIDENCE_20261124.md). Strict Section 10 field/semantic validation and binding to externally supplied source/log/provenance/replay bytes, pinned scope and Ed25519 receipt; 39 new cases + 49 prior v72 cases = 88 PASS. A valid record authenticates the bytes and stated outcome only; never authorizes promotion. HMAC/PQC, C2SP checkpoint note interoperability, runtime integration and complete v72 acceptance remain OPEN. Historical GATE-09 unchanged.


**L12–L111 planning registry (2026-11-24):** [implementation and verification](ULTRA_EVOLUTION_MAP_20261124.md). Registers all 100 level IDs/titles, 400 phase packages, ten epochs, eight tracks and sixteen cross contracts. Cycle checking includes cross edges and package phases; readiness uses transitive prerequisites and is not release authority. Ten map tests + 88 v72 cases = 98 PASS in isolated subset. Only L12 is binding in this new registry; 396 L13–L111 packages remain PROPOSED_NON_BINDING. Prior mandatory v81–v87 and L11 obligations are unchanged; no level promotion or new GATE-09.


**L12 v72 — HMAC and native PQ profiles (2026-11-24):** [verification](ONTOS_V72_CRYPTO_PROFILES_20261124.md). Native HMAC-SHA256 domain separation, bounded ML-DSA-65 and SLH-DSA-SHA2-128s public signature verification via OpenSSL 3.5.5, ML-KEM-768 public/ciphertext shape and actual native test roundtrip (not a signature). Eight focused tests PASS, zero skipped locally. Scope: profile interoperability and negative cases, not official PQ KATs, key custody, production KEM adapter or evaluator integration. C2SP and complete v72 acceptance remain OPEN; no changes to historical GATE-09.


**L12 v72 — signed checkpoint note (2026-11-24):** [verification](ONTOS_V72_CHECKPOINT_NOTE_20261124.md). Implements bounded C2SP v1.0.0 three-line single Ed25519 log signature profile with pinned origin/name/public key, strict canonical Base64, size and empty-root checks. 23 new tests plus eight crypto-profile regressions = 31 PASS in current isolated subset. Does not imply external monotonic anchoring, witness cosignatures, or integrated acceptance. Official PQ KATs, production key custody/KEM, integrated v72 evidence and v73–v75 remain OPEN. Historical GATE-09 unchanged.


**L12 v72 — authenticated checkpoint transitions (2026-11-24):** [evidence](ONTOS_V72_CHECKPOINT_CHAIN_20261124.md). Reuses actual signed-note and Merkle verification code, serializes competing appends and rejects rollback, equivocation and divergent proofs against an operator-pinned starting root. 6 new integration tests; 37/37 PASS including 31 prior checkpoint/PQ profile tests in local subset. Process-local only; simultaneous rollback of state and pin, cross-process persistence and external anchoring are not solved. v72 overall OPEN; v73–v75 and existing obligations unchanged. Historical GATE-09 unchanged.


**L12 v73 — authenticated finite A–E isolation boundary (2026-11-24):** [evidence](ONTOS_V73_ISOLATION_20261124.md). Existing v63/v66 transition and receiver integrated with v72 strict Ed25519; distinct pinned T_obj/T_ext authorities, tenant/session/history binding including trusted delivery tick, atomic commit, rejection of role confusion and forbidden model operations. 14 new cases + 37 earlier local cases = 51 PASS. HYBRID (native cryptography + finite deterministic model); no OS isolation, holdout broker, key custody or real capabilities claimed. v73/v81/v86 remain OPEN for remaining obligations; v72 and historical GATE-09 unchanged.


**L12 v73 — one-shot blind holdout contract (2026-11-24):** [verification](ONTOS_V73_HOLDOUT_20261124.md). Frozen protocol/feature/artifact digest manifest, salted label commitment, distinct Ed25519 keys, one signed batch per candidate, no scores before external seal, missing and abstained rows remain in denominator. 12 new tests, local subset 63/63 PASS. HYBRID finite protocol with native cryptography; no claim of OS isolation, durable uniqueness, artifact execution provenance, multi-campaign privacy or actual full Suite A-D run. v73/v74 remain OPEN. Historical GATE-09 unchanged.


**L12 v74 — preregistration and paired report engine (2026-11-24):** [verification](ONTOS_V74_CAMPAIGN_20261124.md). Enforces a pinned 30-seed, 36 primary/24 ablation configuration plan over A-D; explicit missing/failed accounting, generation separation, paired integer contrasts, seeded percentile bootstrap, exact/Monte Carlo sign flip and Holm adjustment. 12 new tests; 75/75 local subset PASS. Tested on 1800 synthetic fixture records, not actual source episodes. Source configuration identity/provenance, broker integration and full executed campaign remain OPEN; no new GATE-09.


**L12 v74 — reference A-D preregistration:** [frozen plan](ONTOS_V74_REFERENCE_PREREG_20261124.md). Integrates real v73 broker (C) and v74 report with v37 replay (A/B) and v62 noise (D). 3 focused tests PASS; reference plan pinned before complete execution. Original source configurations and full L12 acceptance remain OPEN.


**L12 v74 — executed reference A-D campaign and authenticated report:** [results](ONTOS_V74_REFERENCE_EXECUTION_20261124.md), [signed attestation](ONTOS_V74_REFERENCE_ATTESTATION.json). 1800/1800 real reference runs (432000 trials), 30 holdout brokers, no missing runs. Report and 1800 record leaves bound to pinned plan in 1802-leaf signed history. 3 focused attestation tests PASS; actual attestation verified. Original source suite reproduction and target attainment OPEN; A/B reference results below source target. No automatic promotion or new GATE-09.


**L12 v75 — gate admission and actual review:** [evidence](ONTOS_V75_ACCEPTANCE_20261124.md), [machine-readable gates](ONTOS_V75_L12_GATES.json). 33/33 registry identity verification PASS; 0/33 original source bytes, licenses unreviewed, full L12 01–09 BLOCKED. Actual reference run reproduced byte-identically (1800/1800); attestation verified again. 13/13 focused local integration tests, compileall PASS. v75 gate verifier implemented and tested, full-scope acceptance OPEN. Historical GATE-09 unchanged.


**L12 v72 — durable monotonic witness / key provisioning (2026-11-24):** [evidence](ONTOS_V72_WITNESS_20261124.md). Real SQLite durable CAS, C2SP log validation, signed fresh challenge, separated key roles, encrypted PKCS8 provisioning, and retained client pin consistency including restored-witness fork detection. 11/11 focused tests, two process crash points, real 1802-leaf reference checkpoint admitted in temporary simulation store. HYBRID; external witness hosting and operational TCB provisioning are NOT performed, joint rollback of all trust domains remains out of scope. Full clone DNS failure and archive transfer unavailable; full regression still OPEN. Historical GATE-09 unchanged.


**v72 witness regression follow-up:** pinned main `94ecb3752669cfbf7272522d94aab2e2fe29dda5`, 89/89 PASS in exact-blob isolated subset (11 witness + 78 existing Merkle/JCS/receipt/checkpoint-note/checkpoint-chain tests), no skips, `python -m pytest -q tests` exit 0 in 4.43 s. Full repository regression not run; external archive still unavailable. See [witness evidence](ONTOS_V72_WITNESS_20261124.md).


**L12 v75 — mandatory fresh monotonic witness tip (2026-11-24):** [evidence](ONTOS_V75_WITNESS_GATE_20261124.md). Eight authenticated gate receipts, scope, evaluator pins, manifest and campaign digests committed to exact last leaf of independently pinned witness history. Missing anchor blocks final PASS; invalid anchor fails. Six new tests and modified regression, 102/102 PASS in isolated dependency slice, compileall PASS. Operational authority protocol exercised with test keys, no live TCB provisioning or complete repo regression. Historical GATE-09 unchanged; full L12 still BLOCKED.


**L12 v72 — authenticated routine witness key rotation (2026-11-24):** [evidence](ONTOS_V72_ROTATION_20261124.md). Offline pinned authority signs exact old/new policy and receipt handoff, same Merkle root/size, monotonic epoch, retired-key exclusion, no environment escalation; eight new native-crypto/SQLite tests including v75 anchor compatibility. Local focused dependency regression 24/24 PASS; compileall PASS. Durable client epoch CAS, coordinated quiescence/recovery, emergency root rotation and independent operational deployment remain OPEN. Full repository regression still BLOCKED by archive/DNS access. Historical GATE-09 unchanged.


**L12 v72 — durable client epoch journal (2026-11-24):** [evidence](ONTOS_V72_EPOCH_STORE_20261124.md). Replays canonical authenticated transitions from externally pinned bootstrap; atomic SQLite CAS, hash-linked cursor, durable rotation/retirement state, fail-closed recovery relative to retained external floor. Eight new tests include process crashes before/after commit, concurrent CAS, replay recovery, snapshot restoration and old-policy rejection. Focused dependency regression 32/32 PASS, compileall PASS. Bounded 256-event journal, independently retained cursor and operational separation still require external provisioning. No simultaneous all-domain rollback claim, no deployed TCB, full repository regression remains blocked. Historical GATE-09 unchanged.


**L12 v72 — fixed 3-of-4 monotonic witness quorum:** [evidence](ONTOS_V72_QUORUM_20261124.md). Native SQLite and Ed25519, roster/epoch-bound challenge, strict distinct signatures and pinned Merkle continuity. Ten focused tests PASS, one Byzantine key or one database rollback, 2+2 partition fail-closed, late recovery; divergent 2+2 fork can remain blocked. Review-leaf verifier implemented; gate reducer wiring, quorum reconfiguration, external custody and full repo regression remain OPEN. Not a consensus or production deployment. Historical GATE-09 unchanged.


**L12 v75 — operator-pinned quorum anchor integration:** [evidence](ONTOS_V75_QUORUM_ANCHOR_20261124.md). Existing audit_l12 now accepts explicit QuorumAnchorTrust and QuorumAnchorEvidence; trusted policy determines verification path, no downgrade from quorum to single-witness evidence. Actual eight-gate reducer tested with complete synthetic fixture, including 1800 campaign records; 17/17 focused regression PASS. Historical GATE-09 unchanged; actual full L12 acceptance, independent operational provisioning, membership reconfiguration and full repo regression remain OPEN.


**L12 source acquisition — pinned ZIP admission (2026-11-24):** [evidence](ONTOS_V49_SOURCE_ARCHIVE_20261124.md). Native bounded read-only ZIP input feeds v49 inventory and v75 payload contract. 13/13 targeted tests PASS, compileall PASS. Actual original source bytes remain 0/33; source license and provenance review, full source campaign and full repository regression remain OPEN. Historical GATE-09 unchanged.


**L12 v75 — typed ZIP manifest admission (2026-11-25):** [evidence](ONTOS_V75_MANIFEST_ARCHIVE_20261125.md). Shared production verifier supports both legacy byte dictionary and independently pinned SourceArchive, wired into audit_l12. 10 new + 13 prior tests = 23/23 PASS in isolated native subset, compileall PASS. Full-reducer integration test added but NOT RUN; full regression, original 33 source payloads, source campaign and operational TCB remain OPEN. Historical GATE-09 unchanged.


**L12 v72 — planned single-member quorum handoff (2026-11-25):** [evidence](ONTOS_V72_QUORUM_ROTATION_20261125.md). Two native 3-of-4 certificates, newcomer vote, offline authority, next epoch and retired-key exclusion, old Merkle floor consistency; 14 new cases and 23 earlier archive/manifest cases = 37 PASS, compileall PASS. Existing SQLite witnesses reopened and post-rotation append verified. Durable client quorum pin CAS, authority approval serialization, old-epoch quiescence and v75 wiring remain OPEN; no autonomous consensus or deployment claim. Full regression still blocked by DNS. Historical GATE-09 unchanged. [Hardware source intake](ONTOS_HARDWARE_INTAKE_20261125.md) records 6 ZIP and 4 PDF hashes and qualification mapping, not original v49 suite acquisition.


**L12 v72/v75 — authenticated quorum epoch journal (2026-11-25):** [evidence](ONTOS_V72_QUORUM_JOURNAL_20261125.md). Native SQLite append-only replay, bounded 256 events / 32768 bytes per event, externally retained cursor, authenticated handoff and nonce history, transactional CAS review commit before GATE-09 PASS in operator-selected journal mode. 24/24 isolated tests PASS (15 core, 5 quorum, 4 full reducer), compileall PASS. Synthetic 33-file ZIP and 1800-record campaign exercise the real reducer, not actual original source reproduction. Full repository regression unavailable (DNS); independent cursor retention, old service quiescence/revocation, authority serialization, compaction and production provisioning remain OPEN. Historical bounded GATE-09 unchanged; actual full L12 remains BLOCKED.


**L12 — managed journal foundation (2026-11-26):** [evidence](ONTOS_MANAGED_JOURNAL_20261126.md). Generation/cursor fencing, separate durable SQLite intent/floor, non-destructive segment rollover; 17/17 isolated native tests PASS. Generic layer implemented/tested; quorum codec, managed v75 integration, remote revocation, independent production custody and full regression remain OPEN. Full L12 BLOCKED.

**Managed journal follow-up:** orphan successor now fences old writes until rollover activation; regression reproduced RED and fixed, 18/18 isolated tests PASS. Quorum integration remains OPEN.

**L12 — quorum state structural codec (2026-11-26):** [evidence](ONTOS_QUORUM_STATE_CODEC_20261126.md). OQS v1 bounded canonical binary record preserves all retired keys and ordered nonce history within explicit capacity; 26/26 isolated native tests PASS. Typed journal adapter, actual quorum replay across rollover, managed v75 integration and full L12 remain OPEN/BLOCKED.

**L12 — managed quorum integration (2026-11-26):** [evidence](ONTOS_MANAGED_QUORUM_20261126.md). Existing typed quorum state, joint rotation, replay and review now use the fenced segmented gateway with OQS v1; 6/6 cases passed across two native invocations, 26/26 codec regression. v75 audit reducer integration, legacy migration, remote revocation, full regression and full L12 remain OPEN/BLOCKED. No production deployment or latency acceptance claimed.

**L7+ v2 monograph intake (2026-11-26):** [source mapping and exact gate audit](ONTOS_V2_MONOGRAPH_INTAKE_20261126.md). Exact 240-step binary gate first-passage diagnostic, rational conditional-null contract, wealth-floor counterexample and candidate-family error budget; 35/35 isolated native tests PASS. Source-reported 17-file experiment remains unreplicated; existing bounded TCB and all L12 residuals retained. No new GATE-09 or operational promotion.

**L7+ v51 — authenticated sequential memory review (2026-11-27):** [evidence](ONTOS_V51_SEQUENTIAL_MEMORY_20261127.md). Existing MemoryEvent, v46 exact alpha budget and v72 strict Ed25519 integrated; fixed family, no wealth floor/reset, signed sequential replay and exact retained-head check. 27 new + 35 v46 regression tests PASS. Review only; empirical null, preregistration chronology, durable custody, live memory integration and full L12 remain OPEN/BLOCKED.

**L7+ Phase0 — observation-only Bayesian reference (2026-11-27):** [evidence](ONTOS_OBSERVATION_POLICY_20261127.md). Shared actual v37 simulator; 28800 prior fixed-tape steps remain hash-identical; 7200 policy steps give 6277 correct, 793 abstentions, 130 wrong (87.18% unconditional, 97.97% conditional). Known generative priors, no live learning or survival model. 25 new + 62 regression tests PASS in native slice. Source 91% unconditional target FAIL; full L12 still BLOCKED.

**L7+/L10 — authenticated A-E model and hard alarm (2026-11-27):** [evidence](ONTOS_AUTHENTICATED_BOUNDARY_20261127.md). Six existing phase failures reproduced and fixed; valid B:alarm locks every phase. New strict Ed25519 replay with independently pinned object/auditor keys, plan/session/tenant binding and monotonic model caps; 28 new + 87 prior isolated tests PASS. No native grant, persistence, production custody or full regression; L12 remains BLOCKED.

**L7+ — bounded living-memory diagnostic (2026-11-27):** [evidence](ONTOS_LIVING_MEMORY_20261127.md). Three-scale adaptive linear memory, Hopfield softmax, bipolar VSA and signed candidate/evidence/session binding; gated diagnostic blocked by IMMUNE_LOCKDOWN. 14 new + 115 prior isolated tests PASS. Synthetic 32-seed recall only; trained Titans/HOPE/ATLAS/JEPA, persistent custody and full L12 remain OPEN/BLOCKED.

**L7+ — native living-memory timing (2026-11-27):** [evidence](ONTOS_LIVING_PROFILE_20261127.md). Actual wall/process/thread CPU observations for offline and full authenticated paths; 96 measured calls, 7 new + 129 prior isolated tests PASS. Hardware FLOPs, physical energy, allocator peak, persistent custody and full L12 remain unverified.

**L7+ — durable living-memory journal (2026-11-27):** [evidence](ONTOS_LIVING_JOURNAL_20261127.md). ManagedJournal SQLite with fixed authenticated genesis, retained exact Fence, signed A-E extensions, CAS, rollback rejection, recovery and rollover preserving lockdown. Fail-closed at message exhaustion. 8 new + 136 prior focused tests PASS; broader quorum run timed out. Physical independent custody and full L12 remain unverified.

**L7+ — paired simulator intervention (2026-11-27):** [evidence](ONTOS_PAIRED_INTERVENTIONS_20261127.md). Common exogenous draws, recurrent vs reset belief, 30 paired seeds and 14,400 total steps; +28.36 percentage points unconditional accuracy within model, legacy 28,800-step regression unchanged. 17 new + 144 prior focused tests PASS. Source 91% target FAIL; external causality, managed v75 and full L12 remain OPEN/BLOCKED.

**L12/v75 — managed quorum acceptance (2026-11-27):** [evidence](ONTOS_V75_MANAGED_GATE_20261127.md). Actual audit_l12 now atomically admits signed review through managed quorum CAS, returns complete retained fence only after COMMITTED. Five new + four legacy integration tests and 187 additional focused regression tests PASS (196 distinct). Synthetic source fixture and test keys only; genuine full-source acceptance remains BLOCKED.

**L12/v75 supplemental evidence:** all six native managed-quorum tests now completed in two complementary runs; total 202 distinct focused tests PASS. Raw log blobs retained with the evidence record. Full project acceptance unchanged.

**L7+ — paired ablation and calibration (2026-11-27):** [evidence](ONTOS_ABLATION_20261127.md). Six arms, two nine-arm grids, 840 episodes per complete campaign. 18 new tests, 220 distinct focused regression tests PASS. Guarded validation accuracy 89.33% (99.66% conditional), 22 wrong vs 117 baseline, both veto thresholds retained. Unconstrained 96.78% requires disabling vetoes and is not promoted. Default policy unchanged. Guarded 91% target FAIL; source reproduction and full L12 BLOCKED.

**L7+ — selective feasibility audit (2026-11-27):** [evidence](ONTOS_SELECTIVE_FEASIBILITY_20261127.md). 16 new tests, 236 focused tests PASS, 60 trace hashes matched previous validation; 28,800 steps including exact repeat. At observed 746 OOD abstentions of 7200 steps, perfect non-abstaining accuracy is bounded by 89.64%; 91% target remains FAIL with that recall. No criteria relaxed or policy change. Original L12 33-file manifest still lacks recovered source bytes (0/33); full acceptance BLOCKED.

**L7+ — native process boundary (2026-11-27):** [evidence](ONTOS_PROCESS_BOUNDARY_20261127.md). Fresh spawned observation-only IPC worker, strict bounded frames, timeout/cleanup, no evaluator truth passed. 23 new tests, 259 distinct focused tests in session; 7200 isolated steps exactly match reference. Same-user process separation only; privilege sandbox and original L12 source remain OPEN/BLOCKED.

**L7+ — native Linux confinement (2026-11-27):** [evidence](ONTOS_NATIVE_SANDBOX_20261127.md). Default-deny seccomp TSYNC, root drop, zero active/permitted/inheritable/ambient capabilities, bounded resources and atomic packet IPC. 13 new tests; all 272 distinct focused tests PASS. 10800 sandboxed steps with exact reference equality (root and non-root parent). Linux x86_64 only, trusted bootstrap; independent tenant identity and secret isolation remain OPEN. Full L12 remains BLOCKED.

**L7+ — hermetic exec and tenant identities (2026-11-27):** [evidence](ONTOS_EXEC_BOUNDARY_20261127.md). Dedicated numeric UID/GID before exec, fixed environment, explicit FD allowlist, native seccomp. 13 new tests, 285 distinct focused tests PASS. 7200 exact reference steps. Root trusted supervisor and immutable deployment required; no client authentication or full tenant storage isolation claim.

**OTCM RCC intake (2026-11-27):** [evidence](OTCM_RCC_INTAKE_20261127.md). 22 separate reference tests PASS, 60 exact R1 downdates, 100 lineage graphs. Code verified in isolation, authenticated production memory integration OPEN. Original L12 source reproduction and full GATE-09 remain BLOCKED.

**RCC-01/02/03/05/06/07 — bounded signed R0/R1 integration (2026-11-27):** [evidence](ONTOS_RCC_INTEGRATION_20261127.md). Pinned tenant/encoder/epoch, Ed25519 writer/revoker, native managed fenced journal, bitemporal observed view, nonobserved lineage quarantine, exact R1 downdates, cascaded logical revocation and reserved revoke capacity. 13 new tests, 298 distinct focused tests PASS; 18 additional reference tests v1.8/v1.9 PASS. Scope partial: full Capsule IR, OTCE, authenticated read service, cross-epoch migration, physical erasure and ONTOS evolutionary integration OPEN. Full L12 BLOCKED.

**RCC-02/04 — eight-axis signed OTCE and bounded replay (2026-11-27):** [evidence](ONTOS_OTCE_REPLAY_20261127.md). Separate versioned R0/R1 capsule journal, eight temporal/causal coordinates, signed exact-Fence reads, key rotation, current revocation/expiry overlay, bounded verification cache. Full 40-event capacity including 16 revocations and 8 rotations passes; 20 OTCE tests, 318 distinct focused tests PASS. No cross-epoch migration, general R2-R4, full IAM, physical deletion, HyperRAG or evolutionary integration claim. Full L12 BLOCKED.

**RCC-04/07 — atomic OTCE evolutionary migration (2026-11-27):** [evidence](ONTOS_OTCE_MIGRATION_20261127.md). Signed same-journal migration with unchanged encoder, monotone evolution and fresh reader epoch, exact retained-Fence CAS, original capsule commitments, retained revocations and expiry. 12 new tests, 330 distinct focused tests PASS. Shared rotation budget, no capacity reset, cross-journal/changed-encoder migration and encrypted erasure remain OPEN. Full L12 BLOCKED.

**RCC-07 / stage 20 — sealed OTCE (2026-11-27):** [evidence](ONTOS_SEALED_OTCE_20261127.md). Native AES-256-GCM per-capsule R0/R1 encryption, separate wrapped-DEK vault, external KEK and transactional rotation, authenticated ciphertext replay and active-vault purge after revoke/expiry. Vault-bound signature domain regression fixed. 17 new tests; 347 distinct focused tests PASS. Current API blocks revoked reads even when an old vault backup is restored; that is not proof of cryptographic erasure of historical copies. Operational KMS, independent KEK epoch, complete key sanitization, prior plaintext migration and R2-R4 remain OPEN. Full L12 BLOCKED.

**RCC-10 / stage 21 — scoped R2/R3/R4 operators (2026-11-27):** [evidence](ONTOS_REVERSIBLE_OPERATORS_20261127.md). R2 exact shard postings reconstruction, R3 deterministic perceptron prefix verification/rebuild, R4 dual-signature local payload release after fenced one-use receipt. 16 new tests; 363 distinct focused tests PASS. No external delivery or general deep-model unlearning, no persistent R2/R3/R4 capsule registry. Stage 21 scoped TESTED; wider operator coverage, HyperRAG and evolutionary integration remain OPEN. Full L12 BLOCKED.

**RCC-09 / stage 22 — sealed HyperRAG (2026-11-27):** [evidence](ONTOS_HYPERRAG_20261127.md). Signed query commitment, actual-view R0 shard selection before decrypt/index, ephemeral FTS5/BM25 and trigram ranking, temporal/graph ties and capsule/source commitments, untrusted text. 20 new tests; 383 distinct focused tests PASS. No document ingestion, model adapter, persistent index, external IAM or full upstream validation. Stage 23 evolutionary integration OPEN; full L12 BLOCKED.

**RCC-08 / stage 23 — memory-guided ONTOS policy evolution (2026-11-27):** [evidence](ONTOS_MEMORY_EVOLUTION_20261127.md). Signed HyperRAG and exact R1 proposals, fixed vetoes, paired development/validation, source-fenced research checkpoints with stale/expiry rollback to reference. 12 new tests; 395 distinct focused tests PASS. 210 episodes per pass, exact paired trace repeat, validation 90.625% vs 87.7917%, wrong 1 vs 99, equal OOD abstentions. No automatic operational promotion; guarded 91% target FAIL. Generic expression engine.py adapter and compatible checkpoint protocol still OPEN, full L12 BLOCKED.

**RCC-08 / stage 24 — deterministic memory adapter for generic engine (2026-11-28):** [evidence](OMEGA_ENGINE_MEMORY_20261128.md). Actual scheduler AST engine integrates signed HyperRAG/R1 numeric proposals, source-guarded checkpoint contract and final report; existing formal/Pareto gates preserved. 13 new tests, 42 existing scheduler tests and 395 ONTOS tests PASS (450 distinct); 3/3 exact split/resume campaign equality. No general performance claim, no operational release. Complete engine checkpoint rollback protection, memory CLI, stage 25 self-modification and full L12 remain OPEN/BLOCKED.

**Stage 25 — bounded DGM/RSI memory-selector evolution (2026-11-28):** [evidence](OMEGA_ENGINE_DGM_20261128.md). Typed selector IR mutation and inherited research state, actual deterministic engine and unchanged formal gates, disjoint round seeds, per-seed strict promotion, independent source and DGM fences, recovery and fail-closed invalidation. 18 new tests, 468 distinct focused tests PASS; 168 engine runs, 6/6 exact repeated round records, two promotions and inherited selectors. Exploratory synthetic fixture, no general RSI or deployment claim. Stage 26 durable experience learning OPEN; full L12 BLOCKED.

**Stage 26 — durable DGM experience learning (2026-11-28):** [evidence](OMEGA_ENGINE_EXPERIENCE_20261128.md). Fenced source-prefix import, signed permanent suffix invalidation, exact R1 downdate, R2 empirical selector ranking, R3 perceptron rebuild, separate-seed actual engine assessment, no automatic promotion. 12 new tests; 480 distinct focused tests PASS. Scoped TESTED; cross-plan feedback, general continual learning, erasure and full L12 remain OPEN/BLOCKED. Stage 27 integrated audit next.

**Stage 27 — scoped Ω-Max integrated audit (2026-11-28):** [evidence and nine-gate matrix](OMEGA_MAX_INTEGRATED_AUDIT_20261128.md). F27-01 run-scoped checkpoint HMAC and independent exact retained pin; F27-02 opt-in dual-fenced actual memory engine entry. 14 new tests; 494 distinct focused tests PASS, 94 baseline blobs verified. Full L12 and upstream acceptance BLOCKED; historical bounded GATE-09 unchanged. Next: durable external checkpoint-pin custody and recovery, mandatory integration without legacy bypass, cross-plan feedback and outstanding source obligations.

**Stage 28 — durable checkpoint floor and recovery (2026-11-28):** [evidence](OMEGA_DURABLE_CHECKPOINT_20261128.md). Independently provisioned authenticated floor, encrypted durable intent, roll-forward CAS recovery including actual process exit, dual-fenced integration. 15 new tests; 509 distinct focused tests PASS; 96 base Python blobs verified. Opt-in local trusted anchor; joint rollback, provisioning failure, mandatory enforcement and full L12 remain OPEN/BLOCKED. Stage29 mandatory integration next.

**APEX-HRL — new NVM–HTP–Loihi 2 research track:** [requirements, arithmetic audit and acceptance register APEX-00–09](APEX_HRL_ROADMAP_20261128.md). User-provided source intake; modeled constraints distinct from measurement claims. No hardware or RL implementation claimed in this intake. Preserve all prior requirements; after stage29 initiate deterministic APEX contracts alongside remaining stages.

**Stage 29 — engine admission and APEX-04 initial model shield (2026-11-28):** [evidence](OMEGA_ENGINE_ADMISSION_APEX_20261128.md). Exact memory adapter requires independent source Fence; persistent engine execution fenced by default, durable CLI, explicit offline-only legacy compatibility, DGM and experience integration. 6 new engine tests and 29 shield tests, 544 distinct focused tests PASS. Stage29 scoped TESTED; full upstream caller migration OPEN. APEX-04 PARTIAL model predicate, no physical calibration or actuation. Stage30 cross-plan feedback and APEX-03 digital twin next; full L12 BLOCKED.

**Stage 30a — APEX stateful twin (2026-11-28):** [evidence](OMEGA_APEX_TWIN_20261128.md). 13 new and 29 shield regression tests PASS; exact baseline and new code blob identities verified. APEX-03/04 PARTIAL, modeled atomic transitions only. Stage30 cross-plan feedback and remaining twin physics OPEN; full L12 BLOCKED.

**Stage 30b / partial 31–32 — APEX physics and robust scheduling (2026-11-28):** [evidence](OMEGA_APEX_PHYSICS_PLANNER_20261128.md). Six model equations, conservative offline table and bounded robust schedule search execute actual Twin. 65 APEX tests PASS (23 new). Stage30c cross-plan feedback and Stage33 OTCM/checkpoint integration OPEN; full L12 BLOCKED.

**Stage 33a — durable APEX campaign (2026-11-28):** [evidence](OMEGA_APEX_CAMPAIGN_20261128.md). Existing native ONTOS journal integrated with actual Twin; 72 APEX tests PASS (7 new). Stage33 PARTIAL, no operational custody or OTCM/DGM integration claim. Stage30c OPEN; full L12 BLOCKED.

**Stage 32b — model MPC (2026-11-28):** [evidence](OMEGA_APEX_MPC_20261128.md). Receding-horizon controller executes real Twin and replans each event. 83 APEX cases PASS. Scope partial; full APEX-HRL, Stage30c DGM and full L12 remain open/blocked.

**Stage 30c.1 — cross-plan feedback reducer (2026-11-29):** [evidence](OMEGA_ENGINE_CROSS_PLAN_20261129.md). 18 native unit tests PASS. Exact equal-weight campaign means, seed/plan/round deduplication, conservative abstention, canonical evidence commitment. Stage30c PARTIAL: real fenced journal ingestion, scope derivation and target-engine assessment remain OPEN; full L12 BLOCKED.

**Stage 30c.2 — fenced cross-plan assessment (2026-11-29):** [evidence](OMEGA_ENGINE_FEEDBACK_ASSESSMENT_20261129.md). Real journal/engine adapter implemented and compiled, 11 new contract tests + 18 prior reducer tests PASS. Four real integration tests implemented but collection BLOCKED by missing full dependency checkout (DNS/archive transfer). Stage30c implementation present; integration acceptance/GATE-05 remain BLOCKED. No automatic promotion, release authorization or L12 acceptance.

## Nadrzędna kolejność dalszego rozwoju (dyspozycja użytkownika, 2026-11-29)

1. Zamknąć wszystkie obowiązujące punkty aktualnej Roadmapy, w tym APEX, z rzeczywistymi dowodami i ponownym audytem całego zakresu. Nie usuwać wymagań ani nie zmieniać statusów bez dowodów.
2. Po odbiorze obecnego zakresu opracować kolejną obszerną generację silnika ewolucji: wymagania, architekturę, plan implementacji, kryteria odbioru i eksperymenty porównawcze. Następnie wykonać pełny cykl implementacji i audytu tej generacji.
3. Dopiero po odbiorze nowej generacji scalić wszystkie zweryfikowane elementy w jeden nowy model badawczy — cyfrowy byt. Model nie jest tożsamy z aplikacją, awatarem ani samym formatem GGUF. Architektura, mechanizmy uczenia/inferencji i kontrakty integracyjne wymagają własnych dowodów. Nie zakładać z góry świadomości, naukowej nowości, niezależności od sprzętu ani możliwości bez treningu bez weryfikacji. Zakres pozostaje badawczy, bez zwiększania autonomicznych uprawnień, bez zmian niezależnych bramek i bez nieautoryzowanego wdrożenia.

Ta dyspozycja ustala kolejność, nie oznacza rozpoczęcia ani odbioru nowej generacji. Wszystkie wcześniejsze kryteria pozostają obowiązujące.



Uzupełnienie 2026-12-11: pełny Shinka AsyncRunner + ProgramDatabase SIL (V11_SHINKA_FULL_RUNNER_SIL_20261211.md). Dodano tests/test_v11_shinka_full_runner_sil.py — test uruchamia produkcyjny ShinkaEvolveRunner, rzeczywisty PromptSampler i full-patch parser, lokalny JobScheduler z odrębnym procesem evaluatora, ProgramDatabase, AsyncProgramDatabase i zapis best-program; po zamknięciu pierwszej instancji otwiera ponownie SQLite w nowym ProgramDatabase i sprawdza odzyskany lineage; asercjami wymusza granicę symulacji: bundled/offline pricing, local scheduler oraz brak embedding/novelty/meta/prompt LLM i dynamicznego selektora. Tylko LLM/catalog/provider granice są zastąpione kontrolowanym adapterem, pricing jest offline, a evaluator działa na kodzie-fixture. Oczekiwany lineage: gen0 score 0 → gen1 score 1, parent_id zachowany, dwa rekordy SQLite, jedno żądanie modelu. Dokładny tekst committowanego testu (blob `d6826bd048ecc615c4c55cfabf5519149552eacf`) przeszedł składniowy `compile()` (PASS wyłącznie składni). Osobny proces evaluator-fixture zakończył się kodem 0 i wytworzył poprawne `correct.json` / `metrics.json` z wynikiem 1.0 (PASS wyłącznie kontraktu evaluator-fixture; bez Shinka runnera). Test pełnego runnera nadal NOT RUN — brak zamontowanego checkoutu oraz modułów `shinka`, `openai`, `dacite`; GDP ma 0 węzłów. Nie jest to PASS. Raport: V11_SHINKA_FULL_RUNNER_SIL_20261211.md. v11 pozostaje IN_PROGRESS; pełna regresja i porównania pełnych systemów RSI nadal otwarte; v12+ WAIT.

Recheck 2026-12-10 (po dodaniu testu pętli OpenEvolve i hardeningu kontroli źródeł): HEAD \`7b5d120ab833c02ccc84400e98c8e55c70f3f849\`, tree \`3ee3bf5404d1f06554139061b0261f4cf3f5611c\`, branch inventory wyłącznie \`main\`. Porównanie z \`57db52931e9409f38226eba319e9667e5ab0899e\`: 7 commitów ahead, 0 behind, 5 zmienionych ścieżek, 0 usuniętych plików. Rekurencyjne drzewo: 1 325 wpisów, 282 pliki testów Python, brak \`.github/workflows/\`. Weryfikacja manifestu vendora na tym drzewie: 64/64 pliki zgodne SHA blobów, rozmiarem, typem \`blob\` i trybem \`100644\`; licencja SHA/tryb zgodne. Inspekcja upstream potwierdza zachowanie \`init_client\` w \`ProcessParallelController._serialize_config\`, odtworzenie \`LLMModelConfig\` w \`_worker_init\` i jego pierwszeństwo w \`LLMEnsemble._create_model\`; jest to weryfikacja źródłowa, nie runtime. Nowy test przywraca również poprzednie handlery SIGINT/SIGTERM. GDP zgłosił 0 dostępnych węzłów i \`routing_enforced=false\`; oba nowe testy oraz pełna regresja nadal NOT RUN. Status v11: IN_PROGRESS; v12+ WAIT.
