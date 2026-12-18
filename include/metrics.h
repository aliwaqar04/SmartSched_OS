/*
 * metrics.h - performance metrics computed from a finished Schedule.
 *
 *   TAT = completion - arrival     WT = TAT - burst     RT = first start - arrival
 *   total time  = time the last process completes, measured from t = 0
 *                 (idle time before the first arrival is included)
 *   busy time   = sum of process blocks      overhead = sum of context-switch blocks
 *   idle time   = total - busy - overhead
 *   utilization = busy / total * 100         throughput = processes / total
 */
#ifndef SMARTSCHED_METRICS_H
#define SMARTSCHED_METRICS_H

#include "scheduler.h"

typedef struct {
    int start, completion, turnaround, waiting, response;
} ProcMetrics;

typedef struct {
    double avg_waiting, avg_turnaround, avg_response;
    double utilization;     /* percent           */
    double throughput;      /* processes per unit */
    int total_time, busy_time, idle_time, overhead_time, context_switches;
} Summary;

/* pm must have room for s->cpu.n entries. */
void compute_metrics(const Schedule *s, ProcMetrics *pm, Summary *sum);

#endif
