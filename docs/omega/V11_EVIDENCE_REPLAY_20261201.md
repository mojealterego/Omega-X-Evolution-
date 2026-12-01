# v11 — replay dowodów benchmarkowych (2026-12-01)

Baza: 2d4c84556f93c18302a82750978d1e3c1f72d75f. Wyłącznie v11. Bez zmian engine.py, ewaluatora i polityki promocji. Lokalnie odzyskano 21 istniejących plików zgodnych z obiektami Git, w tym cały engine.py (27976 B), jego zależności importu, pięć zestawów testów i moduł Shinka. Nie jest to kompletny checkout; bezpośredni git ls-remote nadal nie działa z powodu DNS. Nie uruchomiono pełnego repo ani pełnych zewnętrznych systemów RSI. Nie wydano środków ani nie uruchomiono płatnego CI.

## Implementacja i weryfikacja

Nowy moduł v11_evidence_replay.py ponownie wykonuje właściwe kampanie dla przypiętych danych, porównuje pola deterministyczne, weryfikuje struktury pomiarów i odtwarza oba oryginalne SHA-256 raportów DGM z reprezentacji kompaktowej. Weryfikacja SHA-256 wymaga zaufanego pinu spoza pliku. To nie podpis ani dowód autentyczności producenta. Limity 1 MiB skompresowany i 4 MiB rozpakowany JSON, odrzucanie powtórzonych kluczy, niefinitywnych stałych, nieprawidłowego DEFLATE, modyfikacji wyników, manifestu, budżetu i trajektorii. Używać na zaufanym środowisku z przypiętym kodem; czasy są zależne od środowiska i weryfikowane wyłącznie strukturalnie.

Testy: 20 nowych + 53 istniejące = 73 passed in 8.07s, exit 0. TDD: przed ostatnią poprawką 2 testy nie przechodziły (brak obsługi Shinka oraz zlib.error); po zmianie oba PASS. Kompilacja 23 plików Python exit 0. Identyfikatory testów: pytest node IDs w tests/test_v11_evidence_replay.py i pięciu istniejących plikach. Środowisko, SHA plików, polecenia i surowy wynik regresji w [dowodach](evidence/v11-replay-20261201/replay-evidence.json) oraz [logu](evidence/v11-replay-20261201/regression.log). Tryb NATIVE, zakres odzyskanych modułów.

| Kampania | Nowe przebiegi | Rekordy metod | Pary zadanie/seed |
|---|---:|---:|---:|
| Shinka selector | 100 | 100 | 20 |
| DGM compact | 80 | 40 | 20 |
| OpenEvolve selector | 64 | 32 | 16 |
| Optuna native | 36 | 18 | 6 |
| DGM full (druga reprezentacja) | 80 | 40 | 20 |
| Łącznie | 360 | 230 | 82 |

Bez podwójnego liczenia DGM: 190 rekordów metod, 62 pary w czterech kampaniach. 324 historyczne rekordy czasu bez powtórzenia DGM; czasy nie dowodzą deterministycznej wydajności. Shinka nie zawiera historycznych pomiarów czasu. Wszystkie odtworzone wyniki deterministyczne zgodne. DGM compact oraz full odtwarzają ten sam eksperyment, nie stanowią dwóch niezależnych prób.

## Odtworzenie

python -m pytest -q tests/test_omega_v11.py tests/test_external_benchmark.py tests/test_v11_dgm_benchmark.py tests/test_v11_open_benchmark.py tests/test_v11_native_benchmark.py tests/test_v11_evidence_replay.py

python -m omega_x_evolution.v11_evidence_replay PATH --sha256 PIN

Piny i identyfikatory źródeł zapisano w JSON. Pełny raport DGM jest dodatkowym plikiem z wcześniejszej sesji; reprezentacja kompaktowa znajduje się w repo i wystarcza do odtworzenia obu oryginalnych skrótów. Używać właściwych zależności benchmark-v11.

Odbiór tego mechanizmu replay: PASS w badanym zakresie. v11 jako całość IN_PROGRESS: wciąż brak pełnego porównania nazwanych zewnętrznych RSI i regresji całego repozytorium. Nie rozpoczęto v12, nie zmieniono GATE-09.
