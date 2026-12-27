#!/usr/bin/env python3
"""Verify the BAIFAI code library. Test harness only: every program is built by
the self-hosted guest compiler and run by the BAIFAI VM; this script only calls
the toolchain and records what it says.

  verify.py                 check every program and write verified.json
  verify.py FILE.bfc ...    check only these files (for pull requests); no manifest
  verify.py --self-test     check that each rule refuses its planted fault in tools/fixtures
  verify.py --generated     check the programs in generated/ and write generated/verified.json

A program is verified when all of these hold:
  layout    <category>/<name>.bfc, lowercase names, at most 32 KiB
  header    first line `!bf2 NAME`, second line a `;` comment that describes the program
  license   no SPDX line, or `SPDX-License-Identifier: MIT`
  secrets   no private keys or access tokens in the text
  style     no arithmetic that returns its own argument, such as (smul $0 1) or (sadd x 0)
  unique    no other program has the same name or the same code
  guest     `baifai assemble` succeeds through the guest compiler with the cross-check
  effects   the compiled module asks for no effect except io.out
  tests     at least one test, and `baifai run` passes every one
A verified program that also passes `baifai build-total` (Zero-Crash Proof-Carrying
Total Gate) is marked proven.

The BAIFAI toolchain comes from a checkout of tommac/baifai: BAIFAI_ROOT, by default
../baifai next to this repository, built with `make toolchain` here (toolchain.json pins the
revision that continuous integration uses). Every attempt, passing or failing, is kept in
target/results.jsonl.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIB = Path(__file__).resolve().parents[1]
FIXTURES = LIB / "tools/fixtures"
ROOT = Path(os.environ.get("BAIFAI_ROOT", LIB.parent / "baifai")).resolve()
BAIFAI = Path(os.environ.get("BAIFAI", ROOT / "target/release/baifai"))
# The compiler that rebuilt itself from the current source (`make rebuild` in BAIFAI_ROOT).
COMPILER = Path(os.environ.setdefault("BAIFAI_COMPILER", str(ROOT / "target/baifai/rebuilt.bf")))
WORK = LIB / "target"
MANIFEST = LIB / "verified.json"
# generated/ holds programs that a generator wrote. They are checked by the same rules, apart from the others.
GENERATED = "generated"
NOT_CATEGORIES = {"build", "validation", "tools", "target", GENERATED}
# The folder whose category folders hold the programs being checked: LIB, or LIB / GENERATED.
PROGRAMS = LIB
NAME = re.compile(r"^[a-z][a-z0-9_]*$")
CATEGORY = re.compile(r"^[0-9a-z_]+$")
ALLOWED_EFFECTS = {"io.out"}
MAX_BYTES = 32 * 1024
TIMEOUT = 120
SECRETS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("API secret key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
]


def programs(root=None):
    for cat in sorted(p for p in (root or PROGRAMS).iterdir() if p.is_dir()):
        if cat.name in NOT_CATEGORIES or cat.name.startswith("."):
            continue
        yield from sorted(cat.glob("*.bfc"))


def slug_of(path):
    return re.sub(r"^\d+_", "", path.stem)


def normalized(text):
    """Code without the header, comments and spacing, to find copies."""
    lines = [l.strip() for l in text.splitlines()[1:]]
    return " ".join(l for l in lines if l and not l.startswith(";")).replace(" ", "")


TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+')
IDENTITY = {"sadd": "0", "add": "0", "smul": "1", "mul": "1"}
RIGHT_IDENTITY = {"ssub": "0", "sub": "0", "sdiv_or": "1", "div": "1"}


def no_ops(text):
    """Arithmetic in compact source that returns its own argument, such as (smul $0 1)."""
    code = "\n".join(l for l in text.splitlines()[1:] if not l.lstrip().startswith(";"))
    found, stack = [], [[]]
    for tok in TOKEN.findall(code):
        if tok == "(":
            stack.append([])
        elif tok == ")" and len(stack) > 1:
            node = stack.pop()
            head, args = (node[0], node[1:]) if node and isinstance(node[0], str) else ("", [])
            if (head in IDENTITY and len(args) == 2 and IDENTITY[head] in args) or \
               (head in RIGHT_IDENTITY and len(args) >= 2 and args[1] == RIGHT_IDENTITY[head]):
                found.append("(" + " ".join(a if isinstance(a, str) else "(…)" for a in node) + ")")
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    return found


def toolchain(*args):
    try:
        done = subprocess.run([str(BAIFAI), *map(str, args), "--json"], capture_output=True,
                              text=True, timeout=TIMEOUT, cwd=ROOT)
    except subprocess.TimeoutExpired:
        return None, {"code": "E_TIMEOUT", "message": f"took longer than {TIMEOUT} s"}
    try:
        return json.loads(done.stdout), None
    except json.JSONDecodeError:
        return None, {"code": "E_NO_REPLY", "message": f"exit {done.returncode}: {(done.stderr or done.stdout)[:300]}"}


def first_diagnostic(reply, fallback):
    for d in (reply or {}).get("diagnostics") or []:
        return {"code": d.get("code", fallback), "message": d.get("message", "")[:300]}
    return {"code": fallback, "message": ""}


def read_static(path):
    """Checks that need only the text. Returns (record, problem)."""
    rel = path.relative_to(LIB).as_posix()
    rec = {"path": rel, "category": path.parent.name, "name": slug_of(path)}
    raw = path.read_bytes()
    rec["source_sha256"] = hashlib.sha256(raw).hexdigest()
    rec["source_bytes"] = len(raw)
    if not CATEGORY.match(path.parent.name) or not NAME.match(rec["name"]) or path.stem != path.stem.lower():
        return rec, ("layout", "E_LIB_NAME", "use lowercase letters, digits and underscores in the category and file name")
    if len(raw) > MAX_BYTES:
        return rec, ("layout", "E_LIB_SIZE", f"{len(raw)} bytes; the limit is {MAX_BYTES}")
    try:
        text = raw.decode("utf8")
    except UnicodeDecodeError:
        return rec, ("layout", "E_LIB_UTF8", "the file is not UTF-8")
    lines = text.splitlines()
    head = lines[0] if lines else ""
    if not head.startswith("!bf2 "):
        return rec, ("header", "E_LIB_HEADER", "the first line must be `!bf2 NAME`; the library holds compact BAIFAI only")
    rec["format"] = "bf2"
    mark = ";"
    notes = []
    for line in lines[1:]:
        if not line.startswith(mark):
            break
        notes.append(line[len(mark):].strip())
    spdx = [n for n in notes if n.startswith("SPDX-License-Identifier:")]
    notes = [n for n in notes if n and not n.startswith("SPDX-License-Identifier:")]
    if not notes:
        return rec, ("header", "E_LIB_DESCRIPTION", "the second line must be a `;` comment that says what the program does")
    rec["description"] = notes[0]
    rec["notes"] = notes[1:]
    rec["license"] = "MIT"
    rec["spdx_line"] = bool(spdx)
    if spdx and spdx[0].split(":", 1)[1].strip() != "MIT":
        return rec, ("license", "E_LIB_LICENSE", "the library accepts MIT-licensed programs only")
    for label, pattern in SECRETS:
        if pattern.search(text):
            return rec, ("secrets", "E_LIB_SECRET", f"the text looks like it holds a {label}")
    if noop := no_ops(text):
        return rec, ("style", "E_LIB_NOOP", f"{noop[0]} does nothing; write its argument instead")
    rec["_code"] = hashlib.sha256(normalized(text).encode()).hexdigest()
    return rec, None


def build_and_test(rec):
    """Guest build, effect policy, tests and the total gate. Returns a problem or None."""
    src = LIB / rec["path"]
    out = WORK / "build" / rec["path"].replace(".bfc", ".bf")
    out.parent.mkdir(parents=True, exist_ok=True)
    reply, err = toolchain("assemble", src, out, "--no-cache")
    if err:
        return ("guest", err["code"], err["message"])
    guest = reply.get("guest") or {}
    if not (reply.get("success") and guest.get("success") and guest.get("cross_checked")):
        d = first_diagnostic(reply, "E_GUEST_BUILD")
        return ("guest", d["code"], d["message"] or "the guest compiler did not build the program with the cross-check")
    rec["compiler_sha256"] = guest.get("compiler_sha256")
    rec["program_id"] = guest.get("program_id") or reply.get("program_id")
    rec["bf_bytes"] = guest.get("bf_bytes")

    module, err = toolchain("inspect", out)
    if err:
        return ("effects", err["code"], err["message"])
    decls = module.get("declarations") or []
    effects = sorted({e for d in decls for e in d.get("eff") or []})
    rec["effects"] = effects
    rec["functions"] = sum(1 for d in decls if d.get("k") != "test")
    extra = [e for e in effects if e not in ALLOWED_EFFECTS]
    if extra:
        return ("effects", "E_LIB_EFFECT", f"asks for {', '.join(extra)}; library programs may only print (io.out)")

    args = ["run", out, "--no-cache"] + (["--allow-io"] if "io.out" in effects else [])
    reply, err = toolchain(*args)
    if err:
        return ("tests", err["code"], err["message"])
    tests = reply.get("tests") or []
    rec["tests"] = [t.get("name") for t in tests]
    if not tests:
        return ("tests", "E_LIB_NO_TESTS", "the program has no test")
    failed = [t for t in tests if t.get("status") != "passed"]
    if failed or not reply.get("success") or reply.get("status") != "complete":
        t = failed[0] if failed else {}
        d = t.get("diagnostic") or first_diagnostic(reply, "E_TEST_FAILED")
        return ("tests", d.get("code", "E_TEST_FAILED"), f"test {t.get('name', '?')}: {d.get('message', '')[:300]}")

    total = WORK / "total" / rec["path"].replace(".bfc", ".bf")
    total.parent.mkdir(parents=True, exist_ok=True)
    reply, err = toolchain("build-total", src, total, "--no-cache")
    if err:
        rec["tier"], rec["total_gate"] = "tested", err["code"]
    elif reply.get("success"):
        rec["tier"], rec["total_gate"] = "proven", "passed"
    else:
        rec["tier"], rec["total_gate"] = "tested", first_diagnostic(reply, "E_TOTAL_GATE")["code"]
    return None


def check(paths):
    mine = list(programs())
    # A generated program may not copy the name or the code of one in the library, which owns them.
    everything = mine + (list(programs(LIB)) if PROGRAMS != LIB else [])
    targets = [Path(p).resolve() for p in paths] if paths else mine
    for t in targets:
        if t.parent.parent != PROGRAMS or t.parent.name in NOT_CATEGORIES or t.suffix != ".bfc" or not t.is_file():
            sys.exit(f"not a library program: {t}")
    static = {p: read_static(p) for p in sorted(set(everything) | set(targets))}

    # Programs already in the library keep their name and code; after them, the first
    # file in path order does. Later copies are refused.
    new = set(targets) if paths else set()
    owner_name, owner_code, problems = {}, {}, {}
    for p in sorted(static, key=lambda p: (p in new, PROGRAMS != LIB and p.is_relative_to(PROGRAMS), p)):
        rec, problem = static[p]
        if problem:
            problems[p] = problem
            continue
        first = owner_name.setdefault(rec["name"], p)
        if first != p:
            problems[p] = ("unique", "E_LIB_DUPLICATE_NAME", f"{first.relative_to(LIB)} already uses the name {rec['name']}")
            continue
        first = owner_code.setdefault(rec["_code"], p)
        if first != p:
            problems[p] = ("unique", "E_LIB_DUPLICATE_CODE", f"same code as {first.relative_to(LIB)}")

    def one(p):
        rec, _ = static[p]
        problem = problems.get(p) or build_and_test(rec)
        rec.pop("_code", None)
        if problem:
            stage, code, message = problem
            rec.update(stage=stage, code=code, message=message, verified=False)
        else:
            rec["verified"] = True
        return rec

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        results = list(pool.map(one, targets))
    return results


def toolchain_revision():
    """The commit of BAIFAI_ROOT, and whether tracked files differ from it."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None
    return {"repository": "https://github.com/tommac/baifai", "revision": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


def outcome(r):
    return (r.get("tier") == "proven" and "proven") or (r["verified"] and "verified") or r["code"]


def self_test():
    """Run the rules on a copy of tools/fixtures and compare with expected.json."""
    global LIB, WORK, PROGRAMS
    expected = json.loads((FIXTURES / "expected.json").read_text())
    WORK = LIB / "target/self-test"
    LIB = PROGRAMS = WORK / "lib"
    if LIB.exists():
        shutil.rmtree(LIB)
    shutil.copytree(FIXTURES, LIB, ignore=shutil.ignore_patterns("expected.json"))
    # Planted at run time so that the repository holds nothing a secret scanner flags.
    key = "AKIA" + "QZ7RT2WXY4MN8PLK"
    (LIB / "basics/leaked_key.bfc").write_text(
        f'!bf2 leaked_key\n; A program with an access key in it.\nfn key()->S:"{key}"\n'
        f'test check:(assert (== (@key) "{key}"))\n')
    (LIB / "basics/Upper_Case.bfc").write_text("!bf2 upper\n; A file name with capitals.\nfn one()->I:1\n"
                                                "test check:(assert (== (@one) 1))\n")
    wrong = []
    got = {r["path"]: outcome(r) for r in check([])}
    shutil.copyfile(LIB / "basics/good_double.bfc", LIB / "basics/aaa_double_again.bfc")
    pr = {r["path"]: outcome(r) for r in check([LIB / p for p in expected["pull_request"]])}
    for mode, results in (("full", got), ("pull_request", pr)):
        for path, want in expected[mode].items():
            if results.get(path) != want:
                wrong.append(f"{mode} {path}: expected {want}, got {results.get(path)}")
        for path in set(results) - set(expected[mode]):
            wrong.append(f"{mode} {path}: not in expected.json")
    for line in wrong:
        print("SELF-TEST", line)
    print(f"self-test: {len(expected['full']) + len(expected['pull_request']) - len(wrong)} of "
          f"{len(expected['full']) + len(expected['pull_request'])} cases as expected")
    sys.exit(1 if wrong else 0)


def main():
    if not BAIFAI.is_file():
        sys.exit(f"no BAIFAI command at {BAIFAI}; run `make toolchain` or set BAIFAI_ROOT")
    if not COMPILER.is_file():
        sys.exit(f"no guest compiler at {COMPILER}; run `make toolchain` or set BAIFAI_ROOT")
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    files = sys.argv[1:]
    if files[:1] == ["--generated"]:
        global PROGRAMS, MANIFEST, WORK
        PROGRAMS, MANIFEST, WORK, files = LIB / GENERATED, LIB / GENERATED / "verified.json", LIB / "target" / GENERATED, files[1:]
    results = check(files)
    WORK.mkdir(parents=True, exist_ok=True)
    with open(WORK / "results.jsonl", "w") as log:
        for r in results:
            log.write(json.dumps(r, sort_keys=True) + "\n")
    passed = [r for r in results if r["verified"]]
    failed = [r for r in results if not r["verified"]]
    proven = sum(1 for r in passed if r.get("tier") == "proven")
    compilers = sorted({r["compiler_sha256"] for r in passed if r.get("compiler_sha256")})
    for r in failed:
        print(f"REJECTED {r['path']}: {r['stage']} {r['code']}: {r['message']}")
    missing_spdx = sum(1 for r in passed if not r.get("spdx_line"))
    print(f"{len(passed)} of {len(results)} verified ({proven} proven total), {len(failed)} rejected"
          + (f"; {missing_spdx} verified files have no SPDX line" if missing_spdx else ""))
    if len(compilers) > 1:
        sys.exit(f"programs were built by {len(compilers)} different guest compilers; rebuild and run again")
    if not files:
        keep = ("path", "category", "name", "format", "description", "notes", "source_sha256", "source_bytes",
                "program_id", "bf_bytes", "functions", "tests", "effects", "tier", "total_gate", "license")
        manifest = {
            "library": "BAIFAI code library" + (", generated programs" if PROGRAMS != LIB else ""),
            "license": "MIT",
            "compiler_sha256": compilers[0] if compilers else None,
            # The host runs the tests and the total gate, so a new host can change a label.
            "host_sha256": hashlib.sha256(BAIFAI.read_bytes()).hexdigest(),
            "toolchain": toolchain_revision(),
            "counts": {"checked": len(results), "verified": len(passed), "proven": proven, "rejected": len(failed)},
            "rules": "CONTRIBUTING.md",
            "programs": [{k: r[k] for k in keep if k in r} for r in passed],
            "rejected": [{k: r.get(k) for k in ("path", "source_sha256", "stage", "code", "message")} for r in failed],
        }
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
        print(f"wrote {MANIFEST.relative_to(LIB)}")
    elif failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
