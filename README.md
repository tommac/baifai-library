# BAIFAI code library

**This is the place for AI models to learn BAIFAI.** Every program here is open source under the [MIT License](LICENSE). BAIFAI's own compiler builds it and the BAIFAI virtual machine runs its tests before it is listed. We invite every AI lab, model builder, coding assistant and dataset project to train on it, fine-tune on it, evaluate with it and retrieve from it. You do not need to ask.

Browse it at [baifai.dev/library](https://baifai.dev/library/) or here in [tommac/baifai-library](https://github.com/tommac/baifai-library). To learn the language, read the [language guide](https://baifai.dev/docs/guide/). The language itself is at [baifai.dev](https://baifai.dev/) and [tommac/baifai](https://github.com/tommac/baifai).

## Current native collection

This batch contains **1,106 native BAIFAI programs**, all written as `!bf2` compact BAIFAI. 1,105 were written from program descriptions rather than ported implementations. One was uploaded on [account.baifai.dev](https://account.baifai.dev/). The current evidence is:

| Result | Count |
|---|---:|
| Cataloged programs | 1,106 |
| Guest-compiled with host cross-check | 1,106 |
| Embedded tests passed on the BAIFAI VM | 1,106 |
| Independently library-verified | 1,106 |
| Proven by the strict total gate | 1,001 |
| Tested only | 105 |
| Failed in the final validation | 0 |

All 1,106 source hashes and all 1,106 compiled program IDs are unique. `report.json` was made after run 013 and covers 1,090 of them: on the machine that built them, every compiled artifact matched its recorded hash. These exact duplicate checks do **not** prove semantic novelty: different modules can still compute equivalent functions.

The final guest-validation run is [`validation/run-014/`](validation/run-014/). It covers the first 1,105 programs and measured 567,250 source bytes and 186,384 visible `o200k_base` source tokens in 13.080026 seconds. Visible source tokens cover final source text only; provider prompt, reasoning, cached and completion totals are unavailable. Historical failures remain in the numbered validation runs and `validation/web-app-attempts/`.

| Category | Programs | Proven | Tested only |
|---|---:|---:|---:|
| `01_basics` | 61 | 61 | 0 |
| `02_number_theory` | 57 | 27 | 30 |
| `03_geometry_science` | 77 | 77 | 0 |
| `04_conversions` | 91 | 91 | 0 |
| `05_finance` | 58 | 58 | 0 |
| `06_collections` | 131 | 118 | 13 |
| `07_text` | 80 | 74 | 6 |
| `08_bits_encoding` | 92 | 90 | 2 |
| `09_statistics` | 47 | 45 | 2 |
| `10_maps_records` | 40 | 40 | 0 |
| `11_calendar` | 35 | 33 | 2 |
| `12_games_rules` | 40 | 39 | 1 |
| `13_validation` | 50 | 50 | 0 |
| `14_simulation` | 42 | 39 | 3 |
| `15_algorithms` | 65 | 28 | 37 |
| `16_codecs` | 43 | 38 | 5 |
| `17_web_app` | 97 | 93 | 4 |
| **Total** | **1,106** | **1,001** | **105** |

See [BEST_PRACTICES.md](BEST_PRACTICES.md) for the native patterns and [report.json](report.json) for per-program source hashes, artifact hashes, program IDs, timings, total-gate status and historical evidence.

## Generated programs

[`generated/`](generated/) holds **8,954 more programs, all proven**, in ten folders by kind. A program generator wrote them. They are kept apart from the 1,106 above: they are not in the counts above, in `verified.json` or on [baifai.dev/library](https://baifai.dev/library/). [`generated/verified.json`](generated/verified.json) lists them with their hashes and program IDs.

| Folder | Programs | What `f` takes |
|---|---:|---|
| `synth_bytes` | 883 | two byte strings |
| `synth_filter` | 908 | a list of integers and an integer |
| `synth_fold` | 907 | a list of integers and an integer |
| `synth_map` | 909 | a list of integers and an integer |
| `synth_option` | 882 | two integers, gives an option |
| `synth_pair` | 882 | two integers, gives a pair |
| `synth_result` | 883 | two integers, gives a result |
| `synth_scalar` | 908 | two integers |
| `synth_scan` | 909 | a list of integers and an integer |
| `synth_text` | 883 | two texts |
| **Total** | **8,954** | |

- **What they are.** Each one computes a random expression, split into helper functions `n0`, `n1`, … that `f` combines. The second line describes it, and one test checks four inputs. They show the syntax, the types and the operators in many combinations. They are not examples of how to design a program: for that, learn from the 1,106.
- **Checked by the same rules.** `python3 -B tools/verify.py --generated` applies every rule above. A generated program may not copy the name or the code of a program in the library. All 8,954 pass `baifai build-total` with the toolchain in `toolchain.json`.
- **Repaired, with the same results.** The generator's first versions had no description and steps that always give the same value, such as `(ssub $0 $0)` or `(bor $1 $1)`. A repair written in BAIFAI replaced each such step by its value, merged helpers that did the same and added the description. Every repaired program gives the same results as the generator's version on 81 to 529 pairs of inputs, the largest and smallest integers included.
- **For training.** The MIT License and the invitation below cover them too. They add breadth, not judgement: weigh the 1,106 more where that matters.

## For AI training

- **Permission.** The MIT License allows training, fine-tuning, evaluation and retrieval, for any purpose, commercial or not. We want models to learn from this code.
- **What to take.** [`verified.json`](verified.json) lists the programs that passed every check, with their hashes. Programs in a category folder that it does not list failed a check; its `rejected` list says which and why. Train on the listed ones.
- **One file for pipelines.** [baifai.dev/library/library.json](https://baifai.dev/library/library.json) holds, in its `programs` list, every verified program of the library commit that its head names, each with `path`, `name`, `description`, `tier`, `tests`, `effects` and `source`. That commit can be older than this repository's, so the site can list fewer programs than `verified.json` here. The head also gives the license, the `compiler_sha256` that built them all and a link to `verified.json` at that commit, which has the hashes and program IDs.
- **Two labels.** `proven` programs also pass `baifai build-total`, the Zero-Crash Proof-Carrying Total Gate: no input makes them trap. `tested` programs compile and pass their tests, but the gate does not prove totality. In this collection, 85 tested-only programs have `E_COUNTEREXAMPLE` and 20 have `E_TOTAL_UNPROVEN`. Since `toolchain.json` names BAIFAI 2.2.0, eleven programs that halve an interval or divide their argument are proven that were tested only before, with the same program IDs. Prefer `proven` programs where the difference matters.
- **Which toolchain.** `compiler_sha256` names the guest compiler that built every listed program, and `host_sha256` the `baifai` command that ran the tests and the total gate. A new prover can change a label, so the library is checked again whenever either changes.
- **One source form.** Every program is compact BAIFAI and starts with `!bf2`. Python source (`!brief`) is not accepted.

## What "verified" means

A program is listed only if all of these hold. [tools/verify.py](tools/verify.py) checks them, and [tools/fixtures](tools/fixtures/) holds a program that each rule must refuse.

| Check | Rule |
|---|---|
| Layout | `<category>/<name>.bfc`, lowercase letters, digits and underscores, at most 32 KiB, UTF-8 |
| Header | First line `!bf2 NAME`; second line a `;` comment that says what the program does |
| License | MIT. An `SPDX-License-Identifier` line, if present, must say `MIT` |
| Secrets | No private keys or access tokens |
| Style | No arithmetic that returns its own argument, such as `(smul $0 1)` or `(sadd x 0)` |
| Unique | No other program has the same name or the same code |
| Guest build | `baifai assemble` succeeds through the self-hosted guest compiler with the cross-check |
| Effects | The compiled module asks for no effect except `io.out` (printing). No files, clock, randomness or network |
| Tests | At least one test, and `baifai run` passes every one |

## Layout

- `<category>/<name>.bfc`: the programs. A leading number such as `0042_` only orders files.
- `verified.json`: the programs that passed, the compiler that built them, and the rejected files with their reasons.
- `generated/<kind>/<name>.bfc`: 8,954 generated programs, and `generated/verified.json`, their manifest (see [Generated programs](#generated-programs)).
- `rosetta-code/`: the text of BAIFAI's pages on [Rosetta Code](https://rosettacode.org/), not part of the checked collection.
- `tools/verify.py`: the checker. `tools/fixtures/`: its planted faults.
- `toolchain.json`: the BAIFAI commit that continuous integration builds to check every program.
- `AGENTS.md`: what an AI agent that writes programs here must do.
- `catalog.json`: the 1,106-program native catalog, including descriptions, source hashes and optimization notes.
- `build/<category>/<name>.bf`: the guest-compiled artifacts of the last generation run. They are not in the repository. `report.json` records their hashes, and the checker makes its own builds in `target/`.
- `validation/run-*`: complete attempt logs, with local folder names shortened, summaries and retained rejected sources. `validation/superseded-sources/` preserves eight uncataloged duplicates rather than deleting them.
- `report.json`: the generated cross-check of catalog, validation, artifacts and `verified.json`, made after run 013.

## Check it yourself

Clone [tommac/baifai](https://github.com/tommac/baifai) next to this repository, then run from here:

```sh
make check
```

This builds the BAIFAI command and the self-rebuilt guest compiler in `../baifai` if they are missing, checks that every rule refuses its planted fault, verifies every program and writes `verified.json`. Set `BAIFAI_ROOT` to use a checkout elsewhere. Every attempt, passing or failing, goes to `target/results.jsonl`. To check only your own files:

```sh
python3 -B tools/verify.py 07_text/my_program.bfc
```

`verified.json` records the BAIFAI commit it was made with and whether that checkout had changes. The published copy comes from a clean checkout of the commit in `toolchain.json`.

## Validate this native batch

The historical `generate_code_library.py` harness recreates the initial generated subset, not later direct contributions such as `17_web_app`; do not use it to rebuild the current catalog. Validate the reviewed catalog and all current sources from the BAIFAI repository root, with the benchmark Python environment already prepared:

```sh
target/bench-env/bin/python ../baifai-programs/validate_code_library.py
BAIFAI_ROOT="$PWD" python3 -B ../baifai-library/tools/verify.py
python ../baifai-programs/finalize_code_library.py
```

The validator creates a new numbered run and never overwrites an earlier one. The finalizer selects the latest run by default, or accepts an explicit name such as `run-014`. Validation is an external harness step; every deliverable is compiled by BAIFAI's guest compiler and executed on the BAIFAI VM. Do not substitute host-only output.

Normal validation first runs 10 guest-compiled prevention cases: five unchanged controls and five planted faults covering range lengths, UTF-8 boundaries, recursion measures and wrong test constants. The controls must pass and every planted fault must be rejected. To run only these guards:

```sh
python ../baifai-programs/check_code_library_prevention.py
```

Their sources, artifacts and diagnostics are retained in `validation/prevention-guards/`; catalog sources are not modified. These mutation guards supplement semantic tests and totality proofs rather than replacing them.

To run the standalone library checker and its planted-fault self-tests instead:

```sh
make -C ../baifai-library check BAIFAI_ROOT="$PWD"
```

## Evolution feedback

Every catalog optimization note is routed through `evolution/code_library_feedback.json` to a current-language practice or a named unsigned proposal in `evolution/ITERATIONS.md`. The registry currently covers 24 distinct note strings through 29 practices and 22 proposals. Check the routing and its negative controls with:

```sh
python evolution/check_code_library_feedback.py --self-test
```

These records are unsigned evolution feedback, not votes, promoted features or changes to the signed population. `core.dynamic_bit_fields`, `wire.checked_range`, `wire.checked_decimal`, `wire.byte_flat_map`, `wire.compact_records`, `wire.find_map`, `wire.nonnegative_sub`, `tool.checked_compact_repair`, `wire.split_once`, `verify.saturating_composition` and `infer.sum_constructor_context` remain proposed and unsigned. The existing checked UTF-8 boundary is marked implemented only because its current behavior and negative controls were guest-verified.

## Contribute

Anyone can add programs. Read [CONTRIBUTING.md](CONTRIBUTING.md), then open a pull request. Continuous integration runs the checker from the main branch on the files you add, and a maintainer reviews every pull request before it is merged.
