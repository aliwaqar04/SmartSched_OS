# SmartSched - CPU scheduling simulator
#   make          build bin/smartsched
#   make test     C unit tests + golden output tests
#   make help     list all targets
CC      := gcc
CFLAGS  ?= -std=c11 -Wall -Wextra -Wpedantic -O2
CFLAGS  += -D_POSIX_C_SOURCE=200809L -Iinclude
BIN     := bin/smartsched
TEST_BIN := bin/unit_tests

CORE_SRC := src/cpu.c src/fcfs.c src/sjf.c src/srtf.c src/round_robin.c \
            src/priority.c src/mlfq.c src/scheduler.c src/metrics.c \
            src/workload.c src/output.c
CORE_OBJ := $(CORE_SRC:src/%.c=build/%.o)

.PHONY: all test unit golden expected samples pytest gui clean help

all: $(BIN)

$(BIN): $(CORE_OBJ) build/main.o | bin
	$(CC) $(CFLAGS) -o $@ $^

build/%.o: src/%.c include/*.h | build
	$(CC) $(CFLAGS) -c $< -o $@

$(TEST_BIN): tests/unit_tests.c $(CORE_OBJ) | bin
	$(CC) $(CFLAGS) -o $@ $^ -lm

bin build:
	mkdir -p $@

## make test  : C unit tests + golden output tests
test: unit golden

unit: $(TEST_BIN)
	./$(TEST_BIN)

golden: $(BIN)
	sh tests/run_golden.sh

## make expected : regenerate tests/expected/ (only after checking the new output by hand!)
expected: $(BIN)
	sh tests/run_golden.sh --update

## make samples : write the output of every sample workload into samples/
samples: $(BIN)
	for f in samples/*.csv; do ./$(BIN) -a all -x "$$f" > "$${f%.csv}_output.txt"; done

## make pytest : Python test harness (calls the C engine; needs the venv, see README)
pytest: $(BIN)
	python3 -m pytest tests/python -q

## make gui : start the Streamlit visualizer (needs the Python venv, see README)
gui: $(BIN)
	cd visualizer && streamlit run app.py

clean:
	rm -rf build bin

help:
	@grep -E '^## ' Makefile | sed 's/## /  /'
