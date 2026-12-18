/* fcfs.c - First Come First Serve: non-preemptive, earliest arrival first. */
#include "scheduler.h"

void schedule_fcfs(CPU *cpu)
{
    while (!cpu_all_done(cpu)) {
        int best = -1;
        /* scanning in input order + strict '<' means ties go to the earlier row */
        for (int i = 0; i < cpu->n; i++)
            if (cpu_has_arrived(cpu, i) &&
                (best == -1 || cpu->procs[i].arrival < cpu->procs[best].arrival))
                best = i;

        if (best == -1) {                       /* nobody has arrived: CPU idle */
            cpu_idle_until(cpu, cpu_next_arrival(cpu));
            continue;
        }
        cpu_dispatch(cpu, best);
        cpu_run(cpu, best, cpu->procs[best].burst);   /* run to completion */
    }
}
