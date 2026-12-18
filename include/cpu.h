/*
 * cpu.h - a tiny CPU model shared by every scheduling algorithm.
 *
 * RULES (identical for all algorithms)
 *  - Time starts at 0 and advances in whole units.
 *  - Idle CPU is recorded as a Gantt segment with proc = SEG_IDLE.
 *  - Context switch: counted when the CPU starts a process DIFFERENT from the
 *    last process that ran. The first dispatch is not a switch. Idle gaps are
 *    ignored:  P1 -> idle -> P2 = 1 switch,   P1 -> idle -> P1 = 0 switches.
 *  - Optional overhead: each switch inserts a SEG_CS block of `overhead` units
 *    before the new process starts. Overhead is neither busy nor idle time.
 *
 * The algorithm only decides WHICH process runs and for HOW LONG; this module
 * keeps the clock, the Gantt chart, first-start/completion times and the
 * context-switch count, so every algorithm follows the same rules.
 */
#ifndef SMARTSCHED_CPU_H
#define SMARTSCHED_CPU_H

#include "process.h"

#define SEG_IDLE (-1)   /* segment where the CPU had nothing to run      */
#define SEG_CS   (-2)   /* segment spent performing a context switch     */

/* One block of the Gantt chart: [start, end). */
typedef struct {
    int proc;    /* index into the process array, or SEG_IDLE / SEG_CS   */
    int start;
    int end;
} Segment;

typedef struct {
    const Process *procs;
    int  n;
    int  time;              /* current simulation clock                      */
    int *remaining;         /* remaining burst of each process               */
    int *first_start;       /* first time each process got the CPU (-1 = not yet) */
    int *completion;        /* completion time of each process (-1 = not yet)     */
    Segment *segs;          /* Gantt chart                                   */
    int  nsegs, seg_cap;
    int  last;              /* index of the last process that ran, -1 = none */
    int  context_switches;
    int  overhead;          /* time units per context switch (0 = ideal)     */
} CPU;

void cpu_init(CPU *cpu, const Process *procs, int n, int overhead);
void cpu_free(CPU *cpu);

void cpu_idle_until(CPU *cpu, int t);          /* CPU idle until time t          */
void cpu_dispatch(CPU *cpu, int i);            /* prepare to run process i       */
void cpu_run(CPU *cpu, int i, int duration);   /* run i for min(duration, remaining) */

int  cpu_has_arrived(const CPU *cpu, int i);   /* arrived and not finished       */
int  cpu_is_done(const CPU *cpu, int i);
int  cpu_all_done(const CPU *cpu);
int  cpu_next_arrival(const CPU *cpu);         /* earliest future arrival, -1 if none */

#endif
