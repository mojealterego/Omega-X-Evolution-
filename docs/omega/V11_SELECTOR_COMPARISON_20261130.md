# v11 — porównanie komponentu selekcji ShinkaEvolve (2026-11-30)

Base main: b24ff19a1d5e980f9b7d65fb5e2575e97fc0b588. Wznowienie najwcześniejszej zidentyfikowanej zaległości porównawczej w CLOSURE_REGISTER i EVOLUTION_V10_V12. Zakres: rzeczywisty bundlowany kod ShinkaEvolve 0.0.7 island_sampler (equal, weighted), a nie uruchomienie pełnego ShinkaEvolve, AlphaEvolve lub DGM. OMEGA-X zachowuje niezmienione discovery, Expression, gramatykę, mutacje i scoring. Cztery logiczne wyspy w SQLite; pierwsze 54 próby wspólnej gramatyki rozmieszczone round-robin, kolejne wybierane przez rzeczywisty selektor Shinka. Fitness mapowany do 1/(1+RMSE), top-12 per wyspa, to decyzja eksperymentalna adaptera, nie oryginalna polityka pełnego Shinka. Wszystkie duplikaty i odrzucone wyrażenia liczą się do budżetu prób, nie do liczby poprawnych kandydatów. Holdout oceniany jednokrotnie po selekcji. Każda kampania w osobnym rzeczywistym procesie, timeout 180 s, reseed globalnych RNG Pythona/NumPy w workerze, bez płatnych wywołań, bez modyfikacji ewaluatora lub promocji.

## Weryfikacja

CPython 3.13.5, NumPy 2.3.5, pytest 9.0.2, Linux x86_64. git ls-remote public repo exit 128: Could not resolve host github.com; raw download niedostępny. Lokalnie odtworzono dokładne pełne pliki discovery.py (Git d02b8cbdd17932e5d14c6e7265f0a7c8c0f339e9), shinka/database/island_sampler.py (5f28f6b6ae9fb02c9ef0e30a9db7f86507e14430), shinka/env.py (998c43e6b478f7c4e376de2c88dfe95347f91328), shinka/__init__.py (867be01665120408562d6335c5def27bf664f9b2), shinka/database/__init__.py (79c87747db74479466cbe99a631e1b38bb9354d1), omega_x_evolution/__init__.py (2912b656166f79fe631e6ab48f167429cad6ccea). Wszystkie zgodne z git hash-object. Z engine.py (2263289332d78e835c85689daec8b1299c7027c9) odtworzono wyłącznie rzeczywisty wycinek BIN, FUN, Expression z importami ast/math/operator (2670 bajtów, Git ecfd862dc9f05ab6bc5a2af2ca4fe7ec5fbf02ad, SHA256 df2325bb20e27d3fee6f2c6074949b7fc7b452c95dfe72c649a33a144575eb03); SHA wycinka potwierdzony niezależnie na tekście źródła API. Nie odtworzono pełnego engine.py ani repo; brak deklaracji pełnej regresji lub pełnej integracji.

Nowy kod: Git a89511582a1d1989ea9d54f5dea30de087bcb2de, SHA256 6aa24aabcf5a9c7a753859a03d4bb9924204e478e25009fb3b35a56c7bdfbaa4. Testy: Git 9e62816104ddca7f4f713f6a9cfb147cf53e459d, SHA256 d8abb4faddf0ad2b11e49cd9427fffaf7950af18dded92fe2b0b90355e95d908.

- python -m pytest -q tests/test_external_benchmark.py: 9 passed in 3.18s, exit 0. Test IDs: pytest node IDs. [Log](evidence/v11-selector-20261130/green.log), SHA256 4b43b0869f581d64bbc940651f43ae07242f546e3a2f2e0551aae3f7a4d6abf0.
- python -m compileall -q omega_x_evolution shinka tests: exit 0 dla wycinka.
- python -m omega_x_evolution.external_benchmark --budget 128: 5 zadań × 4 seedy (81–84) × 5 metod = 100 przebiegów; 12800 prób, 2960 wywołań rzeczywistego selektora. Drugi identyczny przebieg i cmp: exit 0. [Surowy raport](evidence/v11-selector-20261130/report.json.gz), gzip 3497 B SHA256 39f18f2436dfd3b8330852483a124767b1bea36376e33bb7591f6b3a06b376af; rozpakowany JSON 44979 B SHA256 cbcf2056eb1c88d64f1789563f76d784e93a3fc1377f6ff104a1235caefa42a3.

| Strategia | Dokładne dopasowania empiryczne / 20 | Średni RMSE holdout |
|---|---:|---:|
| enumeration | 16 | 0.04917212464145425 |
| random | 8 | 0.1620134097427911 |
| evolution | 16 | 0.03720371373204982 |
| shinka-equal | 16 | 0.038457642018996055 |
| shinka-weighted | 16 | 0.038457642018996055 |

W obu porównaniach komponentu Shinka: evolution 1 wygrana, 19 remisów, 0 przegranych, 0 braków, średnia redukcja RMSE 0.001253928286946232. Wynik opisowy na istniejących syntetycznych zadaniach, brak dowodu przewagi, równych FLOPs/czasu lub niezależnego holdoutu badawczego. Żadnego porównania pełnych zewnętrznych systemów (external_systems_compared=[]). Nie udawać natywnej integracji całego repo. Nie przechodzić dalej: v11 IN_PROGRESS; następnie w tym samym punkcie kwalifikacja rzeczywistych zewnętrznych implementacji, wspólnych niezależnych workloadów i budżetu obliczeń, oraz regresja na kompletnej kopii kodu. Wszystkie pozostałe pierwotne wymagania i historyczne wyniki pozostają zachowane.
