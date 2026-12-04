CGT ?= /Applications/ti/ccs2101/ccs/tools/compiler/ti-cgt-c2000_25.11.1.LTS
C2000WARE ?= /Applications/ti/c2000/C2000Ware_26_02_00_00
DSLITE ?= /Applications/ti/ccs2101/ccs/ccs_base/DebugServer/bin/DSLite
DEV := $(C2000WARE)/device_support/f28p65x
DRV := $(C2000WARE)/driverlib/f28p65x/driverlib
CC := $(CGT)/bin/cl2000
CCXML := $(DEV)/common/targetConfigs/TMS320F28P650DK9.ccxml
FLAGS := -v28 -ml -mt --abi=eabi --float_support=fpu32 --tmu_support=tmu0 --vcu_support=vcrc --fp_mode=relaxed -O2 --define=CPU1 --define=_LAUNCHXL_F28P65X --include_path=$(DEV)/common/include --include_path=$(DEV)/headers/include --include_path=$(DRV) --include_path=$(CGT)/include --display_error_number --diag_warning=225
SRC := $(wildcard src/*.c) $(DEV)/common/source/device.c $(DEV)/common/source/f28p65x_codestartbranch.asm
LINK = --run_linker --entry_point=code_start --stack_size=0x3F8 --heap_size=0x100 --map_file=$(@:.out=.map) --output_file=$@ $(DRV)/ccs/Debug/driverlib.lib --search_path=$(CGT)/lib --library=libc.a

.PHONY: all ram flash load load-flash hil load-hil clean
all: ram flash
ram: build/ram/iobc.out
flash: build/flash/iobc.out

# RAM image for JTAG debugging; lost on reset.
build/ram/iobc.out: $(SRC) $(wildcard src/*.h) Makefile ram_cpu1.cmd
	mkdir -p build/ram
	$(CC) $(FLAGS) --obj_directory=build/ram $(SRC) $(LINK) ram_cpu1.cmd

# Flash image: runs from power-up with no USB (LaunchPad boot switches set to flash).
build/flash/iobc.out: $(SRC) $(wildcard src/*.h) Makefile
	mkdir -p build/flash
	$(CC) $(FLAGS) --define=_FLASH --obj_directory=build/flash $(SRC) $(LINK) $(DEV)/common/cmd/28p65x_generic_flash_lnk_cpu1.cmd

# Processor-in-the-loop image (src/hil.c): RAM only, so a reset brings back the flash image.
hil: build/hil/iobc.out
build/hil/iobc.out: $(SRC) $(wildcard src/*.h) Makefile ram_cpu1.cmd
	mkdir -p build/hil
	$(CC) $(FLAGS) --define=HIL --obj_directory=build/hil $(SRC) $(LINK) ram_cpu1.cmd

load-hil: build/hil/iobc.out
	$(DSLITE) load -c $(CCXML) -f $<

load: build/ram/iobc.out
	$(DSLITE) load -c $(CCXML) -f $<

load-flash: build/flash/iobc.out
	$(DSLITE) flash -c $(CCXML) -e -f -v -u $<

clean:
	rm -rf build
