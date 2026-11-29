# APEX-HRL — rejestr wejściowy NVM–HTP–Loihi 2 (2026-11-28)

**Stan kolejki wykonawczej: WAIT.** Nie rozpoczynać kolejnych podpunktów APEX przed odbiorem wcześniejszych obowiązkowych zobowiązań według nadrzędnej Roadmapy. Wszystkie istniejące podkontrakty, wyniki PASS i otwarte kryteria APEX pozostają zachowane.

> **Obowiązująca dyspozycja użytkownika (2026-11-29): [sekwencyjny odbiór bez przeskakiwania](ONTOS_OMEGA_INFINITY_ROADMAP.md#1a-obowiązująca-kolejka-wykonawcza--bez-przeskakiwania).** W danym momencie tylko najwcześniejszy nieodebrany obowiązkowy punkt. FAIL, BLOCKED, PARTIAL i niezweryfikowane kryteria blokują dalsze punkty także wtedy, gdy są niezależne technicznie. Dopuszczalne są wyłącznie czynności konieczne do odbioru aktywnego punktu. Wcześniejsze wyniki w udokumentowanym zakresie pozostają ważne; późniejszy kod i dowody zostają zachowane, lecz nie uprawniają do kontynuacji późniejszego etapu.

Źródło: materiał użytkownika „Architektura heterogeniczna NVM–HTP–Loihi 2 z zamkniętą pętlą RL: audyt luk pomiarowych, metodyka akwizycji i projekt systemu APEX-HRL”. Rejestr zachowuje wymagania i oddziela raportowane wyniki od dowodów OMEGA-X. Nie pobrano nowych surowych zbiorów ani nie potwierdzono w tej sesji aktualności zewnętrznych publikacji, datasheetów, errat i dostępności SDK. Wartości źródłowe są hipotezami/parametrami do kwalifikacji, nie wynikami własnych pomiarów. Nie zastępuje wymagań L12.

## Architektura i pakiety wykonawcze

| ID | Zakres | Kryterium odbioru | Stan |
|---|---|---|---|
| APEX-00 | Pochodzenie i klasyfikacja materiałów | SHA-256, wersje, licencja, model/estymacja/pomiar, identyfikacja SKU, partii i urządzenia | OPEN; intake zapisany |
| APEX-01 | SM8650 HTP v75: OpTrace, Chrome Trace, QHAS i NPY; Hextimate osobno | Walidacja manifestu, zgodność schematu i kontekstu, jednostki, sparowane ślady, termika i pasmo, deterministyczna konwersja raw→NPY | OPEN |
| APEX-02 | Trwałość NVM per-SKU i modele | FeRAM MB85RQ8MX/8MLX/4ML, ReRAM MB85AS8MT/12MT i Weebit, STT-MRAM Everspin EMD4E001G16G2/EM016LX/EM064LX i Avalanche Gen2; osobne IBIS, Verilog i Verilog-A; surowe rozkłady D2D/C2C, retencja, endurance, lot-to-lot | OPEN |
| APEX-03 | Digital twin | Arrhenius–Néel, TDDB, read disturb, ReRAM power-law drift, IR drop, FeRAM row wear, VTCM/spill/fill, współdzielone LPDDR, thermal RC; jawne jednostki, parametry, niepewność, seed, kalibracja | OPEN |
| APEX-04 | Deterministic Safety Shield | Odrzuć brak/nieaktualną telemetrię, przekroczenie V_TDDB,max(T), strefę back-hopping, I_read/I_c0>0.20, FRQAD po POR, tD poza limitem, ReRAM >256B i write podczas WIP, niezgodną alokację VTCM i przekroczenie OEM thermal envelope; bounded fallback/stop | OPEN |
| APEX-05 | Offline Level 1 | GNNPP, CQL/MOPO z karą niepewności, statyczna MPQ W4A8/W8A8/selektywna A16, grafy podziału, constraints; rozłączne zbiory, MPC/CQL baseline i ablations | OPEN |
| APEX-06 | HIL Level 1 | PID-Lagrangian PPO anti-windup, SMM-AC, kalibracja Hextimate→OpTrace; target spillFill=0 i cosine>=0.99 na ustalonym korpusie, z miarami błędu i kosztu | OPEN |
| APEX-07 | Runtime Level 2 | INT8 MLP 32→64→64→8, DVFS przez dozwolone API, statyczna kwantyzacja i kontrola tensorów, FeRAM 4B wear-leveling, ReRAM refresh/remap, ECC i kontroler STT; wszystkie propozycje przez shield | OPEN |
| APEX-08 | Loihi 2 Level 3 | Rzadkie zdarzenia, CLP-SNN, reguła trójczynnikowa, QAT delta encoder, int8/int24, bounded synaptic update; pomiary/estymacje opóźnień, energii, I/O i jakości osobno | OPEN |
| APEX-09 | Integracja OMEGA-X | OTCM pochodzenie doświadczeń, DGM propozycje ograniczone do IR, podpisane kampanie, checkpoint/rollback, veto niezależne od RL, awarie i termika; zero niedozwolonych działań w testowanych scenariuszach | OPEN |

Dane wejściowe do pozyskania według dostarczonego materiału: Zenodo 15050217 (Ag nanowires), 19848392 (MTJ laboratoryjne), 18611690 (2D MoS2 signal folding), JART VCM v1b var/Readvar, PMA-MTJ i Preisach/NLS; modele IBIS/Verilog Everspin/Avalanche/RAMXEED, DS501-00074-1v1-E; QAIRT 2.51.x, schemat kontekstu *_schematic.bin, io_contract, wersje SDK i skel/stub, input list, QHAS/schema, Chrome Trace, OpTrace, Hextimate, telemetry, NPY native/FP32 i hash. SDK flags/API verify against exact installed release, never assume reverse-engineering blog or model bin establishes actual hardware trace. Nie zmieniać zabezpieczeń OEM, nie wymuszać nieautoryzowanych poziomów napięcia/częstotliwości. Impulsy eksperymentalne dla struktur laboratoryjnych nie są komendami do komercyjnych układów zamkniętych. Nie wykraczać poza zatwierdzone warunki testowe producenta. Korpus pomiarowy: 3 partie na SKU, device_id, lot_id, stress history, temperatura, czas, zasilanie, adres/wiersz, wzorzec, licznik cykli, błędy, cenzorowanie i niepewność; 100 NVCE / 100 retencja / 50 reflow / 50 brzegowe to odrębne kohorty.

## Kontrola arytmetyczna (wykonana lokalnie)

Jednostronna granica dla k=0, IID Bernoulli: p_U=1-alpha^(1/n). Przy CL95% n=20: 13.910834%; 100: 2.951305%; 231: 1.288481%; 300: 0.993608%. Przy CL90% n=231: 0.991839%, n=300: 0.764590%. Nie przenosić 300 na każdy punkt końcowy przy podziale kohort; zależność w obrębie partii wymaga osobnego modelu, a cykle jednego układu nie są niezależnymi układami. Nie utożsamiać z formalnym zaliczeniem JEDEC/AEC. Współczynnik 14x oznacza stosunek górnych granic, nie 14x pewność.

Model niezależnych błędów bitowych: P(X>t)=sum_{k=t+1}^n binom(n,k)p^k(1-p)^(n-k). Dla SEC-DED (72,64), t=1, p=1e-4: 2.5441028e-5; BCH (552,512), t=4: 4.0071954e-9; przy p=1e-5: 4.1748943e-14. To ogon dwumianowy i przekroczenie gwarantowanej korekcji, nie rzeczywiste UBER/WER po dekodowaniu ani dowód odporności na skorelowane błędy. Weryfikować generator BCH, skrócenie, miscorrection, burst i rozmiary porównywanych bloków. MLP: 6656 MAC i wag, 136 biasów, 6792 parametrów; 6.633 KiB przy jednym bajcie na parametr bez narzutu, INT32 bias i skale zwiększają rozmiar. 15 us to założenie źródłowe, nie pomiar. Ilustracyjny model TDDB N=1e12*exp(-35*(V-0.60)): N(0.90)=2.753645e7, N(1.00)=8.315287e5; nie kalibracja SKU. Drift 1-(30*86400)^(-0.02)=25.5736% od t0=1 s; nie dowód bitowej precyzji. Raportowane 5.46+33.9=39.36 MB, nie 37.9 MB; spójność definicji ruchu i jednostek wymaga surowych śladów. Nie traktować 8 MB VTCM jako gwarancji 8 MiB dostępnych dla tensorów: odjąć rezerwy i zweryfikować jednostki. Czas życia idealnie równoważonej FeRAM ograniczony także retencją, starzeniem, wzorcem dostępu i warunkami pracy; model tysięcy lat to tylko iloraz budżetu cykli przez przepływ.

## Kolejność i granice dowodu

Fazy źródłowe 0–3 zachowane: korpus, kwalifikacja i bliźniaki, offline/HIL, runtime/neuromorfika. Wobec niedostępności sprzętu realizować rzeczywiste oprogramowanie z deterministycznymi symulatorami, replay, model checking i iniekcją awarii, oddzielnie od pomiarów. Dopuszczalne tryby NATIVE, DETERMINISTIC-SIMULATION, HYBRID; nie przypisywać zysku z publikacji APEX-HRL ani nie mnożyć wyników z różnych benchmarków. Żadnej promocji na podstawie samej nagrody, żadnego mutowania tarczy ani limitów sprzętowych. Niezależna kwalifikacja parametrów fizycznych nie jest zastępowana arbitralnym seedem. Stage28 dostarcza mechanizm odzyskiwania checkpointów przydatny dla kampanii APEX, nie sam kontroler APEX. Bez dodatkowego wydatku, zakupu czy wdrożenia.

**Stage29 update:** APEX-04 PARTIAL / TESTED model predicate in omega_x_evolution/apex_shield.py. 29 deterministic tests; HTP VTCM/no spill, bounded QPI/XIP subset, ReRAM size/poll flag, MTJ configured cap and read bound, stale telemetry denial. [Evidence and limits](OMEGA_ENGINE_ADMISSION_APEX_20261128.md). No physical driver or HIL validation; APEX-03 and stateful shield integration OPEN.

**Stage30a update:** APEX-03/04 PARTIAL / TESTED: stateful virtual-time twin integrates the existing shield, atomic revision and model transitions for VTCM, FeRAM row wear, ReRAM WIP/poll, MTJ counts and thermal prediction. 13 new tests + 29 shield regression PASS. [Evidence and limits](OMEGA_APEX_TWIN_20261128.md). Remaining physical equations, fault model, calibration, fallback and cross-plan feedback OPEN.

**Stage30b / partial 31–32 update:** [evidence](OMEGA_APEX_PHYSICS_PLANNER_20261128.md). Six standalone NVM/bandwidth equations, conservative offline schedule table and robust finite-horizon schedule evaluation on real Twin. 23 new + 42 APEX regression tests PASS. APEX-03/04/05 remain PARTIAL; state-coupled physics, calibrated uncertainties, CQL/MOPO, GNNPP, rolling MPC, hardware and integration remain OPEN.

**Stage33a update:** [evidence](OMEGA_APEX_CAMPAIGN_20261128.md). APEX-09 PARTIAL: native durable ONTOS Journal integration, exact campaign pin and independent cursor, deterministic prefix replay, CAS, rollback/tamper rejection and real spawned-process recovery. 72 APEX tests PASS (7 new). OTCM/DGM ingestion, signatures, independent deployed anchor and runtime integration remain OPEN.

**Stage32b update:** [evidence](OMEGA_APEX_MPC_20261128.md). Bounded receding-horizon model MPC with exact executed-prefix replay, multi-scenario veto, advisory rejection and fallback/STOP. 83 APEX tests PASS (11 new). Adaptive RL, physical telemetry, state-coupled physics, dynamic durable integration and other original requirements remain OPEN.

**APEX-07a:** [native SECDED codec and evidence](OMEGA_APEX_ECC_20261129.md). 17 tests PASS; all single/double bit patterns for five payloads, independent parity oracle. Runtime integration, BCH, wear leveling and remaining requirements OPEN.

**APEX-07b:** [INT8 fixed-shape inference and evidence](OMEGA_APEX_MLP_20261129.md). 15 new + 17 ECC tests PASS. Exact reference inference only; training, features, DVFS, independent shield/runtime integration remain OPEN.

**APEX-07c:** [shielded FeRAM wear model and evidence](OMEGA_APEX_WEAR_20261129.md). 15 new + 32 ECC/MLP tests PASS. In-memory model with actual shield, least-worn copy-on-write, read/write cycle accounting and CAS; physical/persistent controller integration remains OPEN.

**APEX-07d:** [ReRAM refresh/remap z ECC i dowody](OMEGA_APEX_RERAM_20261129.md). 14 testów PASS; rzeczywisty shield/ECC, model WIP, remap, weryfikacja integralności i iniekcja uszkodzeń. APEX-07 pozostaje PARTIAL; trwały i fizyczny kontroler, kalibracja, BCH, DVFS oraz integracja pozostają otwarte.

**APEX-08a:** [integer SNN reference and evidence](OMEGA_APEX_SPIKING_20261129.md). 18 new SNN and 14 ReRAM tests PASS. Signed sparse events, delta encoding, bounded INT8/INT24 state and reward-modulated local updates. CLP-SNN fidelity, QAT, actual Loihi adapter, performance/quality evidence and integration remain OPEN.

**APEX-06a:** [closed-loop thermal PID and evidence](OMEGA_APEX_PID_20261129.md). 16 new + 11 exact MPC regression tests PASS. Per-event bounded anti-windup controller with independent robust replay veto, fallback/STOP. PPO/Lagrangian learning, SMM-AC, calibration and HIL remain OPEN.
