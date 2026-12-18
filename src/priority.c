/*
 * priority.c - Priority scheduling (non-preemptive or preemptive), optional aging.
 *
 * Convention: LOWER number = HIGHER priority.
 * Aging: if aging > 0, a process's effective priority improves by 1 for every
 * `aging` time units it has spent waiting:
 *     effective = priority - waited / aging
 *     waited    = now - arrival - time_already_executed
 */
#include "scheduler.h"

static int effective_priority(const CPU *cpu, int i, int aging)
{
    const Process *p = &cpu->procs[i];
    if (aging <= 0)
        return p->priority;
    int executed = p->burst - cpu->remaining[i];
    int waited = cpu->time - p->arrival - executed;
    return p->priority - waited / aging;
}

static int better(const CPU *cpu, int a, int b, int aging)
{
    int ea = effective_priority(cpu, a, aging), eb = effective_priority(cpu, b, aging);
    if (ea != eb)
        return ea < eb;
    return cpu->procs[a].arrival < cpu->procs[b].arrival;
}

void schedule_priority(CPU *cpu, int preemptive, int aging)
{
    while (!cpu_all_done(cpu)) {
        int best = -1;
        for (int i = 0; i < cpu->n; i++)
            if (cpu_has_arrived(cpu, i) && (best == -1 || better(cpu, i, best, aging)))
                best = i;

        if (best == -1) {
            cpu_idle_until(cpu, cpu_next_arrival(cpu));
            continue;
        }
        cpu_dispatch(cpu, best);
        if (preemptive)
            cpu_run(cpu, best, 1);                         /* re-evaluate every unit */
        else
            cpu_run(cpu, best, cpu->procs[best].burst);    /* run to completion      */
    }
}
