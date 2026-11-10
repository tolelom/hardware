MOD ?=
ifeq ($(MOD),)
$(error MOD를 지정: make test MOD=<모듈 이름>)
endif

RTL_DIR := $(CURDIR)/rtl
RTL := $(wildcard $(RTL_DIR)/*.v)

.PHONY: test lint synth

test:
	$(MAKE) -f $(firstword $(MAKEFILE_LIST)) sim MOD=$(MOD) -B

lint:
	verilator --lint-only -Wall -I$(RTL_DIR) --top-module $(MOD) $(RTL_DIR)/$(MOD).v

synth:
	yosys -q -p "read_verilog $(RTL); synth -flatten -top $(MOD); check -assert; select -assert-none t:\$$_DLATCH*; delete t:\$$scopeinfo; tee -o /dev/stdout stat"

TOPLEVEL_LANG = verilog
SIM = icarus
WAVES = 1
VERILOG_SOURCES = $(RTL)
COCOTB_TOPLEVEL = $(MOD)
COCOTB_TEST_MODULES = test_$(MOD)
export PYTHONPATH := $(CURDIR)/test:$(PYTHONPATH)

sim: results.xml
include $(shell cocotb-config --makefiles)/Makefile.sim
