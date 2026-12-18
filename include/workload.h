/*
 * workload.h - reading and validating a workload CSV file.
 *
 * Format: a header line containing PID, Arrival, Burst, Priority (any order,
 * case-insensitive), then one process per line, comma-separated.
 */
#ifndef SMARTSCHED_WORKLOAD_H
#define SMARTSCHED_WORKLOAD_H

#include <stdio.h>
#include "process.h"

/* Reads up to MAX_PROCESSES processes into `procs`.
 * Returns the number of processes, or -1 if the input is invalid
 * (every problem found is printed to `err`). */
int load_workload(FILE *in, Process *procs, FILE *err);

#endif
