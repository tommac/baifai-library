# Check the library with the BAIFAI toolchain in BAIFAI_ROOT, a checkout of tommac/baifai next to this one by default.
# toolchain.json pins the revision that continuous integration builds; publish only a verified.json made from a clean checkout of it.
BAIFAI_ROOT ?= ../baifai
export BAIFAI_ROOT := $(abspath $(BAIFAI_ROOT))
PYTHON ?= python3

.PHONY: check toolchain
check: toolchain
	$(PYTHON) -B tools/verify.py --self-test
	$(PYTHON) -B tools/verify.py

# Only the command and the compiler that rebuilds itself, as in .github/workflows/verify.yml. BAIFAI's own `make rebuild` also
# compares its ledger with the library next to it, so it can fail for a library that is newer or older than that checkout.
toolchain:
	$(MAKE) -C "$(BAIFAI_ROOT)" host
	test -f "$(BAIFAI_ROOT)/target/baifai/rebuilt.bf" || $(MAKE) compiler

.PHONY: compiler
compiler:
	mkdir -p "$(BAIFAI_ROOT)/target/baifai"
	cd "$(BAIFAI_ROOT)" && B=target/release/baifai && O=target/baifai && \
	  $$B bootstrap --seed examples/selfhost.bf --output-stage2 $$O/compiler.bf --json >/dev/null && \
	  $$B self-build compiler/compiler.bf2.json $$O/next.bf --compiler $$O/compiler.bf --cross-check --json >/dev/null && \
	  $$B self-build compiler/compiler.bf2.json $$O/rebuilt.new --compiler $$O/next.bf --cross-check --json >/dev/null && \
	  cmp $$O/next.bf $$O/rebuilt.new && mv $$O/rebuilt.new $$O/rebuilt.bf
