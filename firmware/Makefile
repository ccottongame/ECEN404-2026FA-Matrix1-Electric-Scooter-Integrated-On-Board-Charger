CGT ?= /Applications/ti/ccs2101/ccs/tools/compiler/ti-cgt-c2000_25.11.1.LTS
C2000WARE ?= /Applications/ti/c2000/C2000Ware_26_02_00_00
DEV := $(C2000WARE)/device_support/f28p65x
DRV := $(C2000WARE)/driverlib/f28p65x/driverlib
CC := $(CGT)/bin/cl2000
FLAGS := -v28 -ml -mt --abi=eabi --float_support=fpu32 --tmu_support=tmu0 --vcu_support=vcrc --define=CPU1 --define=_LAUNCHXL_F28P65X --include_path=$(DEV)/common/include --include_path=$(DEV)/headers/include --include_path=$(DRV) --include_path=$(CGT)/include --display_error_number --diag_warning=225 --obj_directory=build

.PHONY: all
all: build/iobc_cpu1_ram.out

build:
	mkdir -p build

build/main.obj: src/main.c | build
	$(CC) $(FLAGS) --compile_only $<

build/device.obj: $(DEV)/common/source/device.c | build
	$(CC) $(FLAGS) --compile_only $<

build/f28p65x_codestartbranch.obj: $(DEV)/common/source/f28p65x_codestartbranch.asm | build
	$(CC) $(FLAGS) --compile_only $<

build/iobc_cpu1_ram.out: build/main.obj build/device.obj build/f28p65x_codestartbranch.obj
	$(CC) $(FLAGS) --run_linker --entry_point=code_start --stack_size=0x3F8 --heap_size=0x100 --map_file=build/iobc_cpu1_ram.map --output_file=$@ $^ $(DEV)/common/cmd/28p65x_generic_ram_lnk_cpu1.cmd $(DRV)/ccs/Debug/driverlib.lib --search_path=$(CGT)/lib --library=libc.a
