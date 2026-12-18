/* cpu.c - the shared CPU model (see include/cpu.h for the rules). */
#include <stdio.h>
#include <stdlib.h>
#include "cpu.h"

static void *xmalloc(size_t size)
{
    void *p = malloc(size);
    if (p == NULL) {
        fprintf(stderr, "smartsched: out of memory\n");
        exit(EXIT_FAILURE);
    }
    return p;
}

void cpu_init(CPU *cpu, const Process *procs, int n, int overhead)
{
    cpu->procs = procs;
    cpu->n = n;
    cpu->time = 0;
    cpu->remaining   = xmalloc(sizeof(int) * (size_t)(n > 0 ? n : 1));
    cpu->first_start = xmalloc(sizeof(int) * (size_t)(n > 0 ? n : 1));
    cpu->completion  = xmalloc(sizeof(int) * (size_t)(n > 0 ? n : 1));
    for (int i = 0; i < n; i++) {
        cpu->remaining[i] = procs[i].burst;
        cpu->first_start[i] = -1;
        cpu->completion[i] = -1;
    }
    cpu->seg_cap = 16;
    cpu->nsegs = 0;
    cpu->segs = xmalloc(sizeof(Segment) * (size_t)cpu->seg_cap);
    cpu->last = -1;
    cpu->context_switches = 0;
    cpu->overhead = overhead;
}

void cpu_free(CPU *cpu)
{
    free(cpu->remaining);
    free(cpu->first_start);
    free(cpu->completion);
    free(cpu->segs);
    cpu->remaining = cpu->first_start = cpu->completion = NULL;
    cpu->segs = NULL;
}

/* Append a Gantt block; merge it with the previous one if same owner and contiguous. */
static void add_segment(CPU *cpu, int proc, int start, int end)
{
    if (end <= start)
        return;
    if (cpu->nsegs > 0) {
        Segment *last = &cpu->segs[cpu->nsegs - 1];
        if (last->proc == proc && last->end == start) {
            last->end = end;
            return;
        }
    }
    if (cpu->nsegs == cpu->seg_cap) {
        cpu->seg_cap *= 2;
        Segment *bigger = realloc(cpu->segs, sizeof(Segment) * (size_t)cpu->seg_cap);
        if (bigger == NULL) {
            fprintf(stderr, "smartsched: out of memory\n");
            exit(EXIT_FAILURE);
        }
        cpu->segs = bigger;
    }
    cpu->segs[cpu->nsegs].proc = proc;
    cpu->segs[cpu->nsegs].start = start;
    cpu->segs[cpu->nsegs].end = end;
    cpu->nsegs++;
}

void cpu_idle_until(CPU *cpu, int t)
{
    if (t > cpu->time) {
        add_segment(cpu, SEG_IDLE, cpu->time, t);
        cpu->time = t;
    }
}

void cpu_dispatch(CPU *cpu, int i)
{
    if (cpu->last != -1 && cpu->last != i) {        /* a real context switch */
        cpu->context_switches++;
        if (cpu->overhead > 0) {
            add_segment(cpu, SEG_CS, cpu->time, cpu->time + cpu->overhead);
            cpu->time += cpu->overhead;
        }
    }
    cpu->last = i;
}

void cpu_run(CPU *cpu, int i, int duration)
{
    if (duration > cpu->remaining[i])
        duration = cpu->remaining[i];
    if (cpu->first_start[i] == -1)
        cpu->first_start[i] = cpu->time;
    add_segment(cpu, i, cpu->time, cpu->time + duration);
    cpu->time += duration;
    cpu->remaining[i] -= duration;
    if (cpu->remaining[i] == 0)
        cpu->completion[i] = cpu->time;
}

int cpu_is_done(const CPU *cpu, int i)
{
    return cpu->remaining[i] == 0;
}

int cpu_has_arrived(const CPU *cpu, int i)
{
    return cpu->procs[i].arrival <= cpu->time && cpu->remaining[i] > 0;
}

int cpu_all_done(const CPU *cpu)
{
    for (int i = 0; i < cpu->n; i++)
        if (cpu->remaining[i] > 0)
            return 0;
    return 1;
}

int cpu_next_arrival(const CPU *cpu)
{
    int best = -1;
    for (int i = 0; i < cpu->n; i++)
        if (cpu->remaining[i] > 0 && cpu->procs[i].arrival > cpu->time &&
            (best == -1 || cpu->procs[i].arrival < best))
            best = cpu->procs[i].arrival;
    return best;
}
