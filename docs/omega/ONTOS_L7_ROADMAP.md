# OMEGA-X ONTOS L7 — supplemental research roadmap

> **Obowiązująca dyspozycja użytkownika (2026-11-29): [sekwencyjny odbiór bez przeskakiwania](ONTOS_OMEGA_INFINITY_ROADMAP.md#1a-obowiązująca-kolejka-wykonawcza--bez-przeskakiwania).** W danym momencie tylko najwcześniejszy nieodebrany obowiązkowy punkt. Jedynym końcowym stanem odbioru obowiązkowego punktu jest PASS, uzasadniony kompletem dowodów. FAIL, BLOCKED, PARTIAL i niezweryfikowane kryteria są wyłącznie diagnostyką trwającej pracy, uruchamiają usuwanie przyczyny, naprawę i ponowną weryfikację tego samego punktu; nigdy nie stanowią odbioru ani podstawy przejścia dalej. W kolejce wykonawczej obowiązują wyłącznie WAIT, IN_PROGRESS i PASS. Dopuszczalne są wyłącznie czynności konieczne do odbioru aktywnego punktu. Wcześniejsze wyniki w udokumentowanym zakresie pozostają ważne; późniejszy kod i dowody zostają zachowane, lecz nie uprawniają do kontynuacji późniejszego etapu.

Status: REGISTERED / OPEN. Source: user-supplied Dokument bez nazwy(9).PDF, "OMEGA-X ONTOS (Poziom L7 / Ω)", 40 pages, 574030 bytes, SHA-256 4dc81655621585b8c2443983b6362195c8e548448fd263cb1594e31596c46a19. Baseline main: 87aa66d8e9d98599907cdae85991d9313a07a216, 2026-11-20. The operator states that Argon executed source tests. Preserve those source-reported results as provenance, not as fresh integration evidence for this repository. Raw Argon logs and the original executable source were not supplied separately. The PDF is not republished.

## Scope

Reuse existing typed IR, fixed evaluator, mandatory proof gates, authenticated checkpoints and bounded release acceptance. Do not replace the existing engine with the PDF sample. New research is restricted to offline, finite, isolated experiments with fixed budgets and trusted evaluation; no changes to operational authorization, evaluator, security controls, credentials, schedules or deployment. No autonomous process rewriting or real tool execution. Simulated energy and actions create no real permissions or resources. Existing v1–v36 evidence and residual obligations remain unchanged; no automatic L7 certification or new GATE-09 PASS. New numbering v37–v48 is an engineering traceability decision, not numbering from the PDF.

## Stages and acceptance criteria

All stages OPEN. Each receives implementation, tests, evidence, source SHA and scoped GATE-01–09 assessment before acceptance. Dependency references reuse existing accepted properties; they do not reopen completed work.

| ID | Source pages | Bounded requirement | Reuse / dependencies | Acceptance |
|---|---|---|---|---|
| v37 | 14–40 | Nonstationary offline testbed and independent source reproduction | benchmarks.py, experiments.py | Frozen observation-only interface, separate truth and scorer, 4 regimes, explicit seeds, replay and leakage tests, per-seed raw results. |
| v38 | 4–6, 15–16 | Metabolic accounting: Landauer bound, KL mismatch and hardware scenario costs | v37; green.py, v36 | Known examples, validated probabilities/support, dimensional checks, nonnegative mismatch within numerical tolerance, finite externally fixed budget. |
| v39 | 4–5, 29–34 | Experimental Active Inference, VFE/EFE and Blahut–Arimoto empowerment on finite action channels | v37–38 | Known channel capacities, independent small-domain reference, normalized beliefs, action-conditioned scores, abstention and bounded computation. Existing evaluator unchanged. |
| v40 | 10, 17–18 | CfC/CTM-inspired continuous state and synchronization in sampled simulator | v37–39; checkpoint.py | Valid dt and dimensions, finite state, symmetric synchronization, numerical reference, fixed tick cap, replay. Full native architecture compatibility separate. |
| v41 | 6–7, 18–19 | Simulated M,R sensor repair and TAME horizon measurements | v37–40; epigenetics.py for comparison | Fault injection, bounded repair, contraction under stated conditions, no repair credit on exhausted simulated budget; no process self-repair. |
| v42 | 8–10, 20–22 | Finite Poly lenses, Heyting algebra and provenance-aware NARS research | v26, v31, v37 | Exhaustive finite algebra laws, typed composition, duplicate evidence rejection, conflict and abstention cases. Mode transitions are simulated values, not permission changes. |
| v43 | 10–12, 22–25 | Offline multirate memory and latent prediction (Titans/CMS and JEPA-inspired) | v37, v40; existing plasticity.py, llm_plasticity.py as baselines | Bounded actual training, frozen comparator, holdout error and collapse diagnostics, 1/4/16 clocks, replay and retention. No live promotion. |
| v44 | 11, 24–26, 39–40 | Hopfield/VSA recall, bitemporal graph and prototype stability in isolated datasets | v25, v37, v43; graph_memory.py, holographic.py | Both transaction and valid-time axes, correction history, provenance and tenant separation, noisy-prototype quarantine, bounded recall, retention. |
| v45 | 7–9, 18–19, 35–39 | Assembly-complexity and causal emergence measurement | v33, v37; architecture_synthesis.py | Independent finite EI/CP calculation, valid partitions, exact tiny assembly oracle, separate heuristic cost and minimum index, uncertainty. |
| v46 | 8–13, 22, 26, 39 | Offline assessment of source PACE/VaG/Ladder/SAE/GSAI proposals against fixed hypotheses | v26/v31; ImmutableAuditKernel, performance.py | Statistical assumptions, optional-stopping tests, combination-regression cases, isolated audit fixtures, OOD metrics. Supplemental diagnostics only; no mandatory gate replaced. |
| v47 | 9–12, 39–40 | Offline compatibility research for pure IR, E-graphs, MDL and Rust/Zenoh/WIT/WASI/MLIR | v26, v28, v31; proof_kernel.py, lean_native.py | Enumerated pure kernels, independent equivalence checks, pinned toolchain, compatibility evidence or deterministic modeled contract. No generated host code execution or actual capability grants. |
| v48 | 1, 38–40 | Integrated offline L7 experiment and reproduction report | v37–47 | At least 30 preregistered seeds x 240 scheduled steps, matched budgets and paired baselines/ablations, failure counts, holdout and uncertainty. Actual source integrations distinguished from toy proxies; no deployment or auto-promotion. |

## Source evidence and review findings

The PDF reports 234.4/240 survival steps, 92.9% accuracy, 93.0% return-regime recall, 4.5-step adaptation, zero harm events and 3.907 correct steps/nJ for its full L7 simulator. These are Argon/source-reported figures, not newly reproduced repository results. The no-living-memory ablation reports 240.0 survival steps and 71.7% recall; preserve both objectives.

- pp. 27–35: episode uses inline approximations and does not call all defined classes end-to-end. Ground-truth regime enters calibration/empowerment; the displayed empowerment term is constant across proposed actions. Verify observation-only decision paths and action-conditioned quantities.
- pp. 26, 30–34: tamper blocking follows configuration flags; HMAC state in one Python object does not establish process isolation. Do not infer live security guarantees from simulated counters.
- p. 26: flooring e-wealth changes the multiplicative process, so quoted Ville thresholds need an independently valid statistical model under a specified null.
- pp. 25–26: transaction timestamps are stored but query filters only valid time; require true two-axis visibility tests.
- p. 22: do not import general string sympification for untrusted input; existing restricted parser and independent verifier retained.
- pp. 19, 35: greedy pair merging is a heuristic; causal matrices built from aggregate accuracy do not independently demonstrate interventional emergence.
- pp. 29–38: operation/energy costs are modeled, not measured hardware power; accuracy excludes abstentions. Report coverage and both conditional/unconditional accuracy. Baselines are synthetic proxies, not actual DGM/AlphaEvolve/ShinkaEvolve executions. Shared seeds require paired analysis and appropriate multiple-testing handling.

## Integration policy

Use Argon results as reproducibility targets. If the original source, raw results and test logs become available, bind them by SHA-256 and reproduce relevant tests rather than duplicating proven components. The source phases map to v37–42 and v46–47 (runtime and formal study), v43–44 (memory), v45–48 (measurements and evidence). L8 is not specified by this document. Full Godel/Lob self-proof, universal safety, phenomenal consciousness, and the physical Landauer limit on CMOS are not acceptance claims. The current time-limited authorization and existing automation are unchanged.


**Aktualna nadrzędna Roadmapa ONTOS Ω∞:** [L7–L12 / post-Ω∞](ONTOS_OMEGA_INFINITY_ROADMAP.md) — 32 nowe etapy v49–v80, 10 kontraktów Phase0, mapowanie 33 listingów i 17 ustaleń statycznego audytu dokumentu Argona. Zachowuje v1–v48 oraz przyjęty ograniczony GATE-09. Nowe etapy OPEN; wyniki źródłowe nie są świeżym dowodem integracji. Nie zmienia uprawnień, evaluatorów, limitów ani harmonogramu.


**v37–v39 bounded offline reference:** [implementation and test evidence](ONTOS_V37_V39_REFERENCE.md), [30-seed campaign](v37-campaign.json). 42 focused tests PASS, 7200 fixed-tape steps reproducible. v37 environment subset TESTED (full source reproduction OPEN); v38 finite thermodynamic-accounting contract PASS; v39 finite information diagnostics PASS (full integrated decision loop OPEN). No change to operational code, evaluator or existing GATE-09. Full repository regression unavailable. Historical OPEN labels remain historical; this entry governs the tested subsets.


**v40–v42 — sampled numerical and finite logic reference:** [TDD and integration evidence](ONTOS_V40_V42_REFERENCE.md). 39 new tests plus 42 prior subset regressions PASS (81 total). v40 sampled CfC/CTM reference PASS, native compatibility OPEN; v41 bounded data repair/contraction and 15% reserve PASS, actual TAME competence measurements OPEN; v42 finite Poly/Heyting/NARS evidence contracts PASS, broader inference and authenticated provenance OPEN. No runtime capability changes. Existing bounded GATE-09 preserved. Full upstream regression unavailable. Next v43–v45; all earlier residuals retained.


**v43–v45 — offline evidence references:** [test evidence](ONTOS_V43_V45_REFERENCE.md). 36 new tests + 81 prior ONTOS regressions = 117 PASS. v43 fixed synthetic multirate regression audit TESTED (native Titans/HOPE/JEPA and continual-retention integration OPEN); v44 immutable bitemporal snapshot and Hopfield/VSA diagnostics TESTED (durable integration and authenticated provenance OPEN); v45 exact tiny assembly and finite EI/CP reference PASS within stated model (general assembly and causal inference OPEN). No operational adaptation, promotion or changes to evaluator or privilege controls. Full upstream regression unavailable. Existing bounded GATE-09 preserved; all previous residuals retained.


**v43/v46 — independent zero-gradient and statistical audit:** [focused evidence](ONTOS_V43_V46_ANALYTIC_AUDIT.md). Nine new tests PASS; 30 synthetic seeds replay identically; exact 4096-path null enumeration exposes wealth-floor counterexample. v43 and v46 sub-contracts TESTED only, actual frozen-model integration and remaining v46 diagnostics OPEN. v47/v48 not completed. No private source publication, operational change or new GATE-09 acceptance. Full repository regression unavailable.


**v46–v48 — audyt statystyczny, skończony IR i kampania referencyjna:** [implementacja i TDD](ONTOS_V46_V48_INCREMENT.md). 40 nowych testów PASS, dokładny null z 4096 ścieżek, pełne sprawdzenie i4 na 256 parach, 30 nasion × 4 stałe taśmy × 240 kroków = 28 800 kroków, 20 dev / 10 holdout. Zgodność z przypiętym v37 (1788 poprawnych i 678 OOD, SHA śladów). **TESTED wyłącznie ograniczone podkontrakty**, całość v46–v48 OPEN: brak natywnego MLIR/egglog/Rust/WASI, pełnego PACE/GSAI/SAE i adaptacyjnej ewaluacji L7. Brak zmiany praw, evaluatorów i istniejącego GATE-09.
