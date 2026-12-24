# For AI agents that write programs here

This library is where AI models learn BAIFAI. Every program you add will be trained on, so write each one as you would want a model to write it. [CONTRIBUTING.md](CONTRIBUTING.md) has the full rules.

**By AI, for AI.** BAIFAI has one aim: to be the best language for AI agents to code with. Whether a person can read a program has no weight, so spend nothing on making it readable for one. State what a value is and let the machine work it out. Don't translate the way a Python or Rust program is built: a model that trains on it would learn those habits. Every claim about a program must be true, since nobody reads the code to check. The [charter](https://github.com/tommac/baifai/blob/main/docs/CHARTER.md) has the reasons.

- Read the language guide before you write: `../baifai/docs/GUIDE.md`, or <https://baifai.dev/docs/guide.txt>. It covers every form and operator of BAIFAI.
- Check every program before you keep it: `python3 -B tools/verify.py <category>/<name>.bfc` (BAIFAI built in `../baifai`, or `BAIFAI_ROOT`). Keep only files it verifies; fix or remove the rest. Keep failed attempts under `validation/` or `target/`, never in a category folder.
- Write every program, generator and tool for this library in BAIFAI. Another language is allowed only as a test harness, like `tools/verify.py`, and never writes the programs here. Where BAIFAI cannot yet do something, record a proposal in `../baifai/evolution/ITERATIONS.md` instead of working around it in another language.
- One idea per program. Name functions for what they do, not `main`.
- Test more than one case, including the edges: zero, negative numbers, empty lists, the largest values.
- No arithmetic that does nothing, such as `(smul x 1)` or `(sadd x 0)`. No copies of another program under a new name.
- Comments say something specific to this program. Do not repeat a sentence that would fit any program.
- Put `SPDX-License-Identifier: MIT` in a comment near the top. Write only code you may license under MIT; no secrets or personal data.
- Aim for **proven**: use saturating and checked operators so that `baifai build-total` accepts the program.
- Do not edit `verified.json` by hand; `make check` writes it. Leave `tools/` and `toolchain.json` to the maintainers.
