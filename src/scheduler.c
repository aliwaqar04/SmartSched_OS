/* scheduler.c - runs a chosen algorithm and names the result. */
#include <stdio.h>
#include <string.h>
#include "scheduler.h"

void options_default(Options *opt)
{
    opt->quantum = 2;
    opt->preemptive = 0;
    opt->aging = 0;
    opt->overhead = 0;
    opt->mlfq_quanta[0] = 4;
    opt->mlfq_quanta[1] = 8;
    opt->mlfq_levels = 2;
    opt->mlfq_boost = 0;
}

void run_algorithm(Algorithm alg, const Process *procs, int n, const Options *opt, Schedule *out)
{
    cpu_init(&out->cpu, procs, n, opt->overhead);
    out->note[0] = '\0';

    switch (alg) {
    case ALG_FCFS:
        schedule_fcfs(&out->cpu);
        snprintf(out->name, sizeof out->name, "FCFS");
        break;
    case ALG_SJF:
        schedule_sjf(&out->cpu);
        snprintf(out->name, sizeof out->name, "SJF");
        break;
    case ALG_SRTF:
        schedule_srtf(&out->cpu);
        snprintf(out->name, sizeof out->name, "SRTF");
        break;
    case ALG_RR:
        schedule_round_robin(&out->cpu, opt->quantum);
        snprintf(out->name, sizeof out->name, "Round Robin (q=%d)", opt->quantum);
        break;
    case ALG_PRIORITY:
        schedule_priority(&out->cpu, opt->preemptive, opt->aging);
        snprintf(out->name, sizeof out->name, "Priority (%s)",
                 opt->preemptive ? "Preemptive" : "Non-preemptive");
        if (opt->aging > 0) {
            size_t len = strlen(out->name);
            snprintf(out->name + len, sizeof out->name - len, " + Aging/%d", opt->aging);
        }
        break;
    case ALG_MLFQ: {
        int d = schedule_mlfq(&out->cpu, opt->mlfq_quanta, opt->mlfq_levels, opt->mlfq_boost);
        size_t len = (size_t)snprintf(out->name, sizeof out->name, "MLFQ (");
        for (int l = 0; l < opt->mlfq_levels && len < sizeof out->name; l++)
            len += (size_t)snprintf(out->name + len, sizeof out->name - len, "%d/", opt->mlfq_quanta[l]);
        if (len < sizeof out->name)
            snprintf(out->name + len, sizeof out->name - len, "FCFS)");
        snprintf(out->note, sizeof out->note, "%d demotion(s)", d);
        break;
    }
    }
}

void schedule_free(Schedule *s)
{
    cpu_free(&s->cpu);
}
