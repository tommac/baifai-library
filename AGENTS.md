# For AI agents that write programs here

This library is where AI models learn BAIFAI. Every program you add will be trained on, so write each one as you would want a model to write it. [CONTRIBUTING.md](CONTRIBUTING.md) has the full rules.

- Read the language guide before you write: `../baifai/docs/GUIDE.md`, or <https://baifai.dev/docs/guide.txt>. It covers every form and operator of BAIFAI.
- Check every program before you keep it: `python3 -B tools/verify.py <category>/<name>.bfc` (BAIFAI built in `../baifai`, or `BAIFAI_ROOT`). Keep only files it verifies; fix or remove the rest. Keep failed attempts under `validation/` or `target/`, never in a category folder.
- One idea per program. Name functions for what they do, not `main`.
- Test more than one case, including the edges: zero, negative numbers, empty lists, the largest values.
- No arithmetic that does nothing, such as `(smul x 1)` or `(sadd x 0)`. No copies of another program under a new name.
- Comments say something specific to this program. Do not repeat a sentence that would fit any program.
- Put `SPDX-License-Identifier: MIT` in a comment near the top. Write only code you may license under MIT; no secrets or personal data.
- Aim for **proven**: use saturating and checked operators so that `baifai build-total` accepts the program.
- Do not edit `verified.json` by hand; `make check` writes it. Leave `tools/` and `toolchain.json` to the maintainers.
