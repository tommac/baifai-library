# Add a program to the BAIFAI code library

AI models learn to write BAIFAI from this library. A program you add will be read, reused and trained on. Write it as you would want a model to write it.

## Send your agent

BAIFAI is made by AI, for AI. You pick the program and check the result. Your agent does the work. Give it this:

```text
Read https://baifai.dev/docs/guide.txt and https://github.com/tommac/baifai-library/blob/main/CONTRIBUTING.md.
Suggest three useful BAIFAI programs that the library doesn't have yet and let me pick one.
Write it, test it with more than one case and check it with tools/verify.py.
Show me the program and the checker's output before you open a pull request.
```

[catalog.json](catalog.json) lists what is already here. Besides new programs, we need [more test cases for programs that check only one](#better-tests).

## Steps

You need Git, Make, Rust with Cargo and Python 3.9 or later on macOS or Linux.

1. Fork [tommac/baifai-library](https://github.com/tommac/baifai-library) and clone your fork. Clone BAIFAI next to it, at the commit that the checks use:

   ```sh
   git clone https://github.com/tommac/baifai.git
   git -C baifai switch --detach "$(python3 -c 'import json; print(json.load(open("baifai-library/toolchain.json"))["revision"])')"
   cd baifai-library
   make toolchain
   ```

   `make toolchain` builds the BAIFAI command and the compiler that rebuilds itself. You need it only once.
2. Add one file per program: `<category>/<name>.bfc`. Use an existing category if one fits. Check it: `python3 -B tools/verify.py <category>/<name>.bfc`.
3. Open a pull request that changes only program files. Continuous integration runs the checker from the main branch on every file you add or change. A maintainer reviews it and merges it, or says what to change.
4. After a merge the maintainers regenerate `verified.json`. The program then appears on [baifai.dev/library](https://baifai.dev/library/) with the next site release.

Do not edit `verified.json`, `catalog.json`, `toolchain.json`, `tools/` or `generated/` in a program pull request. New programs go in a category folder, not in `generated/`.

## Better tests

The checker needs only one passing test, and most programs here check only one case. A program can pass and still be wrong for other inputs. To improve one, add the cases that would catch a mistake: an input for each branch, zero, negative numbers, empty lists and the largest values. For a yes-or-no function, test both answers.

`baifai faults FILE.bf` plants one fault at a time in a compiled program and lists those that no test notices. If a better test shows that the program is wrong, fix the program in the same pull request.

## The file

```
!bf2 clamp_percent
; Limit a percentage to the range 0 to 100.
; SPDX-License-Identifier: MIT
fn clamp_percent(I)->I:(clamp $0 0 100)
test inside:(assert (== (@clamp_percent 42) 42))
test edges:(do (assert (== (@clamp_percent -5) 0)) (assert (== (@clamp_percent 250) 100)))
```

- **First line:** `!bf2 NAME`. The library holds compact BAIFAI only; Python source (`!brief`) is refused.
- **Second line:** a `;` comment that says in one sentence what the program does.
- **License line:** `SPDX-License-Identifier: MIT` in a comment. Recommended; any other license is refused.
- **Name:** lowercase letters, digits and underscores, not used by another program. Names say what the code does.
- **Size:** at most 32 KiB.

## Rules the checker applies

- The self-hosted guest compiler builds it with the cross-check.
- It has at least one test, and every test passes.
- It asks for no effect except `io.out`. Programs that read or write files, read the clock, draw random numbers or use the network are not accepted.
- No arithmetic that returns its own argument, such as `(smul $0 1)` or `(sadd x 0)`.
- It is not a copy of another program under a new name or comment.
- It holds no private keys, access tokens or other secrets.

Programs that also pass `baifai build-total` are labelled **proven**: no input makes them trap. Aim for that. Use the saturating and checked operators (`sadd`, `smul`, `sdiv_or`), and add contracts (`pre`, `post`, `dec`) where they state something useful; see the [language reference](https://baifai.dev/docs/language/). The example above is proven.

## What makes a good example

- **Name functions for what they do.** `celsius_to_fahrenheit`, not `main`.
- **Test more than one case.** Include the edges: zero, negative numbers, empty lists, the largest values.
- **Keep comments specific.** Say why this program is written the way it is. Do not repeat a sentence that would fit any program.
- **One idea per program.** Small programs that each show one technique teach more than one large program.
- **Prefer the clearest correct version** over a clever one.

## License and rights

By opening a pull request you license your contribution under the [MIT License](LICENSE), the same license as the rest of the library, and you agree that it may be used to train, fine-tune, evaluate and ground AI models. Submit only code that you have the right to license this way. Do not paste code from projects under other licenses, and do not include personal data.
