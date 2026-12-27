# Native BAIFAI best practices

To learn the language itself, read the [language guide](https://github.com/tommac/baifai/blob/main/docs/GUIDE.md) first ([on the web](https://baifai.dev/docs/guide/)).

These practices come from building and validating the 1,090-program native collection. They describe how to use today's BAIFAI well. A practice is not a language-change proposal; proposals are tracked separately and remain unsigned until the normal evolution process accepts them.

## 1. Start with the contract, not another language's implementation

Begin with the program description and define:

- the mathematical operation or state transition;
- input and result types;
- empty, zero, negative and out-of-range behavior;
- overflow and rounding semantics;
- whether the result is text or arbitrary bytes;
- the invariant that makes an algorithm correct.

Then choose BAIFAI's own combinators, persistent values, variants, folds and decrease measures. Do not transliterate mutation, exception, iterator or class patterns from another language. Give the entry function a descriptive name such as `list_rotate_left` or `rod_cutting`, never `main`.

Keep one idea per source file. Put the description and `; SPDX-License-Identifier: MIT` near the top, and make comments explain a program-specific decision.

## 2. Prefer total native combinators

Use the combinator that already expresses the data flow:

| Need | Native pattern |
|---|---|
| Transform every element | `map` with a pure one-argument function |
| Keep selected elements | `filter` with a total predicate, preserving input order |
| Accumulate one result | `fold` with a small persistent accumulator |
| Iterate numeric positions | `fold (range start count) initial @step environment`; the second argument is a count, not an end |
| Select from a closed domain | `case` with a total fallback |
| Bound a known numeric domain | `clamp` or explicit total branches |

Derive a range's count from its interval contract. For half-open bounds `[lo, hi)`, the total length is `hi - lo` when `hi > lo` and zero otherwise. For an inclusive upper bound `n`, the count is normally `n + 1` when the interval is nonempty. Test empty, singleton, adjacent and reversed bounds; a nonempty example alone can hide an off-by-one error.

A fold should process its input once and keep constant auxiliary state when possible. Compute sufficient statistics together rather than traversing a list repeatedly. For example, population variance needs count, sum and sum of squares, not separate mean and deviation passes.

For `Bytes`, fold over `(range 0 (bytes_len b))`, carry the buffer as fold environment, and use checked `byte_at`. The current generic fold does not replace this indexed byte pattern.

Use `filter` for both quicksort partitions and structural recursion on list length; do not simulate mutable pivots or swaps. For month lengths, use one lazy case table and let February alone compute leap status.

## 3. Model updates as persistent state transitions

A state transition returns the complete next value. Do not think of `list_set`, `list_push` or record construction as in-place mutation.

For adjacent swaps, construct both changed positions from the same old list and use that new list for the rest of the pass. For insertion, rotation and reversal, preserve every original element exactly once. Empty, singleton and duplicate-containing inputs expose lost elements and accidental repeated concatenation.

When original positions matter, fold over their indices. Carry the original immutable list as environment rather than building a parallel list of weights or positions. For example, a weighted sum can use the one-based original index as each element's weight.

Use ordered maps when deterministic key order is part of the contract. Update a frequency once per input element and iterate keys in the specified order instead of rediscovering that order with nested comparisons.

## 4. Make arithmetic semantics explicit

BAIFAI offers different arithmetic behavior; choose it deliberately:

- Use `sadd`, `ssub` and `smul` when saturation is the contract.
- Use wrapping operators only when two's-complement wrapping is the contract, as in specified hash functions and word operations.
- Use checked division or remainder with an explicit fallback for zero and overflow cases.
- Name fixed-point scales, numerators, denominators and rounding rules in the description or contract.
- Avoid identity-only arithmetic such as adding zero, subtracting zero, multiplying by one or dividing by one. It adds instructions without changing the value.

Test independently calculated values near boundaries. A scaled geometry, finance or statistics result is not an independent witness if the expectation was copied from the same expression being tested.

For matrix-chain ordering, state the unit invariant directly: every parenthesization of `n` matrices requires exactly `n - 1` multiplications. A one-dimensional input must not acquire a fictitious multiplication.

## 5. Keep bytes and text distinct

A BAIFAI string is not a safe result container for an arbitrary byte transform. XOR, rotation, nibble manipulation and case conversion can produce invalid UTF-8.

- Return `Bytes` when every output byte is permitted.
- Return a string only when the operation preserves or validates the required text encoding.
- Use the checked `bytes_to_str` optional result at every explicit Bytes-to-text boundary; never silence an invalid encoding by treating raw Bytes as `S`.
- Label ASCII-only behavior honestly.
- Use checked byte access and define empty-input behavior.
- Construct quote delimiters from byte values when nested source escaping would be ambiguous; keep the surrounding field as native text when that is the contract.

Validate byte input in one short-circuiting fold where possible, with no exception path. Test empty, ASCII and multibyte UTF-8, plus isolated `ff`, overlong, surrogate, above-maximum and truncated sequences independently.

## 6. Use explicit remaining-work measures

Every recursive branch must make progress under a measure that cannot stall. An increasing iteration counter is not a decrease measure.

For a half-open or inclusive search interval, a measure based on `ssub hi lo` can stop decreasing when `lo` crosses `hi`. Use a form such as `ssub (+ hi 1) lo` when it matches the interval contract, and test empty, singleton, adjacent and crossover intervals. Retain a nondecreasing mutation as a negative fixture and require `E_DEC_NOT_DECREASING`; a correct control passing alone does not prove that the checker can reject a stall.

For nested dynamic-programming loops, encode the lexicographic work ordering in one integer. The optimal-BST implementation combines remaining interval work and remaining root choices so that either recursion or root advancement reduces the measure. A clamp is not a substitute for a correct measure: reaching the clamp must not allow a branch to make no progress.

## 7. Replace repeated recursion with measured persistent DP

Bottom-up dynamic programming fits BAIFAI's persistent lists well:

1. Define the unit subproblem.
2. Build each entry once from earlier entries.
3. Carry the completed table immutably into the next step.
4. Give both the outer subproblem loop and inner choice loop explicit remaining-work measures.
5. Check the recurrence against a small independent oracle.

Rod cutting uses this pattern for revenue entries. Minimum path cost, optimal BST and matrix-chain ordering require the same care with state layout and unit cases. Do not retain an exponential recursion merely because its small tests pass.

Use logarithmic structures when the algebra permits them: fast doubling for paired recurrences and exponentiation by squaring for repetition. Keep the final exact slice or normalization explicit.

## 8. Make packed and bit operations total

Declare offsets and widths once, derive masks from them, and test every field at both boundaries. Check that neighboring fields remain unchanged. Gray decode uses doubling shifts of 1, 2, 4, 8, 16 and 32 for a 64-bit word.

Until checked dynamic bit fields exist, use logical shifts plus masks with a total range fold. The validated population-count pattern is:

```text
fn step(I I I)->I:(sadd $0 (band (ushr $2 $1) 1))
fn bit_popcount(I)->I:(fold (range 0 64) 0 @step $0)
```

Each iteration is one logical shift, one mask and one add. Apply the same boundary analysis to parity, word reverse, Hamming distance, fixed-width formatting and cellular-automaton rules. Specify offsets 0 and 63 and total behavior for out-of-range offsets.

## 9. Separate per-item and end-of-input transitions

Streaming algorithms often need an explicit finalization step:

- run-length encoding must emit the final run;
- a changed run and the final run are different events;
- sliding windows must emit the last valid window exactly once;
- CRC rounds belong in a named total fold, with only the final word exposed.

Test empty input, one item, two runs, a final run different from its predecessor, and the shortest and longest valid windows.

## 10. Use independent witnesses and adversarial tests

A useful test can fail. Derive expectations from the specification, a closed truth table or a small independent oracle rather than the implementation's own algebra.

Include:

- zero, one, negative values and signed 64-bit boundaries;
- empty, singleton, duplicate and already-ordered collections;
- both sides of every rounding and interval boundary;
- all pairs for small closed rules such as rock-paper-scissors;
- compositional identities such as gcd divisibility, combinatorial symmetry and every Chinese-remainder congruence;
- malformed text and arbitrary bytes where applicable.

Retain wrong expectations and wrong implementations as different failed attempts. A green run does not erase earlier evidence. The library's planted fixtures check that the validator itself rejects broken syntax, wrong answers, duplicate code, missing tests, disallowed effects and other violations.

Normal generation validation also runs `validation/prevention-guards/`: five unchanged controls must pass, and five planted faults across range length, UTF-8, recursion measures and wrong constants must fail with the expected stage or diagnostic. This checks the sensitivity of the harness; it is not exhaustive semantic verification.

## 11. Treat proof and testing as different evidence

With BAIFAI 2.2.0, the toolchain in `toolchain.json`, the collection has three total-gate outcomes (`verified.json`):

| Outcome | Meaning | Count |
|---|---|---:|
| `passed` | Strict total gate proves the module | 1,000 |
| `E_COUNTEREXAMPLE` | Tests pass, but the gate found a total-gate counterexample | 85 |
| `E_TOTAL_UNPROVEN` | Tests pass, but totality remains unproven | 20 |

Aim for `proven`, but never relabel a tested-only program as total. Conversely, a proof of absence of traps is not a proof that the function computes its intended mathematical result; keep semantic tests either way.

Compile deliverables with the guest compiler, retain the host cross-check, and run embedded tests on the BAIFAI VM. Do not substitute host-only compilation.

## 12. Route every optimization observation into evolution

Every `optimization` string in `catalog.json` must have exactly one route in `evolution/code_library_feedback.json`:

- a current-language practice with no proposal when the existing language already expresses the solution; or
- a practice linked to a named unsigned proposal with an observation, recommendation, acceptance test, evidence and implementation status.

Add or update the matching row in `evolution/ITERATIONS.md`. Keep rejected attempts and identify their evidence paths. Do not edit signed population files as part of library feedback.

Run:

```sh
python evolution/check_code_library_feedback.py --self-test
```

The checker rejects unmapped notes, duplicate mappings, missing acceptance tests and missing ledger rows. It also verifies that escaped pipes do not split a ledger row. Passing this check registers feedback; it does not implement or promote a feature.

The dynamic-bit-field work produced `core.dynamic_bit_fields`: a proposal for checked dynamic offsets and widths, or a total dynamic bit-extraction combinator. It remains proposed and unsigned. Final catalog validation is complete, but reusable candidate mining is not yet implemented and must not be claimed as complete.

## 13. Keep web and application boundaries explicit

The `17_web_app` modules keep HTTP, routing, forms, encoding and UI transitions pure so the guest VM can test them without a server or external state.

- Return `R<E,T>` when malformed input and overflow are different outcomes. A decimal parser's pre-multiplication limit for signed 64-bit input is `922337203685477580`, with final digit at most `7`; test both the exact maximum and maximum plus one.
- Percent-decoding produces arbitrary bytes. Return `Bytes` or a result containing `Bytes`; only convert to text through the checked UTF-8 boundary.
- Escape for the output context. HTML text and JSON string bodies have different replacement tables, and escaping an existing entity again is correct rather than idempotent.
- Reject ASCII control bytes before rendering header values. Test CR, LF, DEL and non-ASCII text independently.
- Model UI actions as named ADT variants and reduce them over immutable state. Invalid indexes should have specified behavior, and unknown actions should not silently become unrelated operations.
- Derive pagination ceilings with quotient and remainder rather than `total + size - 1`, which can overflow before division.
- Name combinator steps literally as `@function`; a conditional expression cannot select a fold step. User-defined functions in pipelines also need `@`.
- Keep request, response and history field order explicit when representing them as tuples. Test duplicate matches, missing matches and the complete state returned by every transition.
- Split nested parsing and result handling into short total helpers when nesting obscures the remaining work or makes delimiter errors likely.
- For first-delimiter splitting, distinguish an absent delimiter from a present delimiter with an empty suffix. Preserve the first match, test repeated delimiters and multibyte UTF-8, and isolate optional slices in short helpers.
- Compare cache elapsed age and remaining lifetime without adding two potentially large ages. Reject backward timestamps and negative ages before evaluating freshness.
- Clamp a computed scrollable extent to zero before using it as a clamp bound. Signed `ssub` prevents overflow but does not make a negative difference nonnegative.
- Validate cookie names and values separately, compare origins by effective port, and keep URL path joining distinct from path normalization.
- Specify reducer behavior for duplicate identifiers, full queues, empty stacks and invalid indexes. A complete next state is preferable to an in-place update mentally carried over from another language.
- Match combinator helper arity exactly: `filter` supplies the element followed only by explicit environment arguments. For indexed moves and removals, return the complete persistent list and leave invalid indexes unchanged.
- When mixed saturating arithmetic and nested clamps make the total gate stop, isolate each arithmetic calculation in a short helper and let the caller compose proven functions. Keep the inline failure as evidence rather than calling the tested-only version proven.
- Annotate `ok` and `err` with their full result type, and `some` and `none` with their option type, when they initialize a fold or appear inside a tuple rather than directly in function-return position. Contextual constructor inference is only an unsigned proposal, not current behavior.

The checked-decimal, byte-flat-map, compact-record, first-match-search, nonnegative-difference, checked-compact-repair, split-once-delimiter, saturating-composition and contextual-sum-constructor proposals are unsigned language feedback, not available operators or commands. Until such a proposal is accepted, use the explicit guest-verified implementations and retain their boundary tests.

## Evidence

- `catalog.json`: all 1,105 descriptions, paths, source hashes and optimization notes.
- `verified.json`: independent library-checker results and total-gate labels.
- `validation/run-014/`: final guest compilation and VM test attempts, with the prevention gate recorded in its summary.
- `validation/run-001/` through `run-013/`: retained historical attempts and rejected-source evidence.
- `validation/web-app-attempts/`: 34 rejected sources retained during six web/application batches, covering decimal overflow, wrong test constants, JSON encoding, combinator and pipeline forms, Bytes access, parser syntax, surplus delimiters, a negative scroll extent, helper arity, arithmetic proof composition and contextual sum-constructor inference.
- `validation/prevention-guards/`: guest-compiled controls, planted faults, artifacts, sources and diagnostic results for the four recurring failure families.
- `report.json`: per-program artifact and identity cross-checks, category counts, timings, prevention-guard status and historical summaries.
- `../baifai/evolution/code_library_feedback.json`: complete note-to-practice and note-to-proposal routing.

Visible `o200k_base` source tokens measure final source text only. Provider token totals are unavailable. Exact source-hash and program-ID uniqueness does not prove semantic novelty.
