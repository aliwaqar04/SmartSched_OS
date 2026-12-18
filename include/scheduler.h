/*
 * scheduler.h - the scheduling algorithms.
 *
 * Tie-breaking (all algorithms): when two processes are equally good, the one
 * that arrived first wins; if they also arrived together, the one that comes
 * first in the input file wins.
 */
#ifndef SMARTSCHED_SCHEDULER_H
#define SMARTSCHED_SCHEDULER_H

#include "cpu.h"

#define MAX_MLFQ_LEVELS 8

typedef enum { ALG_FCFS, ALG_SJF, ALG_SRTF, ALG_RR, ALG_PRIORITY, ALG_MLFQ } Algorithm;

typedef struct {
    int quantum;                         /* Round Robin time quantum (>= 1)       */
    int preemptive;                      /* priority: 1 = preemptive              */
    int aging;                           /* priority aging interval, 0 = off      */
    int overhead;                        /* context-switch overhead (time units)  */
    int mlfq_quanta[MAX_MLFQ_LEVELS];    /* quantum of each RR level of MLFQ      */
    int mlfq_levels;                     /* number of RR levels (last level FCFS) */
    int mlfq_boost;                      /* MLFQ priority boost period, 0 = off   */
} Options;

/* The result of one simulation. */
typedef struct {
    char name[64];     /* e.g. "Round Robin (q=2)"     */
    char note[64];     /* extra info, e.g. MLFQ demotions */
    CPU  cpu;          /* Gantt chart, times, switches   */
} Schedule;

void options_default(Options *opt);

/* Each algorithm drives an initialised CPU until every process completes. */
void schedule_fcfs(CPU *cpu);
void schedule_sjf(CPU *cpu);
void schedule_srtf(CPU *cpu);
void schedule_round_robin(CPU *cpu, int quantum);
void schedule_priority(CPU *cpu, int preemptive, int aging);
int  schedule_mlfq(CPU *cpu, const int *quanta, int levels, int boost); /* returns demotions */

/* Convenience: run algorithm `alg` on a workload and fill `out`. */
void run_algorithm(Algorithm alg, const Process *procs, int n, const Options *opt, Schedule *out);
void schedule_free(Schedule *s);

#endif
