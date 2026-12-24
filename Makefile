# Check the library with the BAIFAI toolchain in BAIFAI_ROOT, a checkout of tommac/baifai next to this one by default.
# toolchain.json pins the revision that continuous integration builds; publish only a verified.json made from a clean checkout of it.
BAIFAI_ROOT ?= ../baifai
export BAIFAI_ROOT := $(abspath $(BAIFAI_ROOT))
PYTHON ?= python3

.PHONY: check toolchain
check: toolchain
	$(PYTHON) -B tools/verify.py --self-test
	$(PYTHON) -B tools/verify.py

toolchain:
	$(MAKE) -C "$(BAIFAI_ROOT)" host
	test -f "$(BAIFAI_ROOT)/target/baifai/rebuilt.bf" || $(MAKE) -C "$(BAIFAI_ROOT)" rebuild
