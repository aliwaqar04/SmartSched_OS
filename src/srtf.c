/*
 * srtf.c - Shortest Remaining Time First (preemptive SJF).
 *
 * The decision is repeated after EVERY time unit, so a newly arrived process
 * with a strictly shorter remaining time preempts the running one. On equal
 * remaining time the earlier arrival wins, so an equal newcomer does NOT preempt.
 */
#include "scheduler.h"

static int better(const CPU *cpu, int a, int b)
{
    if (cpu->remaining[a] != cpu->remaining[b])
        return cpu->remaining[a] < cpu->remaining[b];
    return cpu->procs[a].arrival < cpu->procs[b].arrival;
}

void schedule_srtf(CPU *cpu)
{
    while (!cpu_all_done(cpu)) {
        int best = -1;
        for (int i = 0; i < cpu->n; i++)
            if (cpu_has_arrived(cpu, i) && (best == -1 || better(cpu, i, best)))
                best = i;

        if (best == -1) {
            cpu_idle_until(cpu, cpu_next_arrival(cpu));
            continue;
        }
        cpu_dispatch(cpu, best);
        cpu_run(cpu, best, 1);                 /* one unit, then decide again */
    }
}
