from pathlib import Path
import hashlib
import json
import tiktoken

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TOKENIZER = tiktoken.get_encoding("o200k_base")

ORIGINALS = [
    "0074_count_digits.bfc",
    "0083_power_fast_exponentiation.bfc",
    "0470_list_binary_search.bfc",
    "0545_string_repeat.bfc",
    "0909_binary_search_first.bfc",
    "0910_binary_search_last.bfc",
    "0911_lower_bound.bfc",
    "0912_upper_bound.bfc",
    "0932_fibonacci_matrix_power.bfc",
    "0939_lis_lower_bound_length.bfc",
    "0965_newton_cube_root.bfc",
]
ACCEPTED = [
    "02_number_theory/0074_count_digits.bfc",
    "02_number_theory/0083_power_fast_exponentiation.bfc",
    "06_collections/0470_list_binary_search.bfc",
    "15_algorithms/0909_binary_search_first.bfc",
    "15_algorithms/0910_binary_search_last.bfc",
    "15_algorithms/0911_lower_bound.bfc",
    "15_algorithms/0912_upper_bound.bfc",
    "15_algorithms/0939_lis_lower_bound_length.bfc",
    "15_algorithms/0965_newton_cube_root.bfc",
]
REJECTED = [
    "0074_count_digits-raw-counter.bfc",
    "0545_string_repeat-uncapped.bfc",
    "0932_fibonacci_matrix_power-uncapped.bfc",
    "0965_newton_cube_root-min-bound.bfc",
]

records = []
for label, folder, names in (
    ("original", "original", ORIGINALS),
    ("accepted", "", ACCEPTED),
    ("rejected", "rejected", REJECTED),
):
    for name in names:
        relative = Path(folder) / name if folder else Path(name)
        path = OUT / relative if folder else ROOT / relative
        source = path.read_bytes()
        records.append({
            "attempt": label,
            "path": relative.as_posix(),
            "source_sha256": hashlib.sha256(source).hexdigest(),
            "source_bytes": len(source),
            "visible_source_tokens": len(TOKENIZER.encode_ordinary(source.decode("utf-8"))),
        })

result = {
    "tokenizer": "o200k_base",
    "provider_tokens": None,
    "scope": "Visible source tokens for original, accepted and retained rejected snapshots; not complete attempt totals.",
    "records": records,
}
(OUT / "token-measurements.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"snapshots": len(records), "visible_source_tokens": sum(r["visible_source_tokens"] for r in records)}))
