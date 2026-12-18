/* sjf.c - Shortest Job First (non-preemptive). Only ARRIVED processes are eligible. */
#include "scheduler.h"

/* Is process a a better choice than process b?  (shorter burst, then earlier arrival) */
static int better(const CPU *cpu, int a, int b)
{
    const Process *pa = &cpu->procs[a], *pb = &cpu->procs[b];
    if (pa->burst != pb->burst)
        return pa->burst < pb->burst;
    return pa->arrival < pb->arrival;          /* equal -> keep earlier row */
}

void schedule_sjf(CPU *cpu)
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
        cpu_run(cpu, best, cpu->procs[best].burst);   /* non-preemptive */
    }
}
