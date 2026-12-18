/* metrics.c - per-process and overall metrics (formulas in include/metrics.h). */
#include "metrics.h"

void compute_metrics(const Schedule *s, ProcMetrics *pm, Summary *sum)
{
    const CPU *cpu = &s->cpu;
    int n = cpu->n;
    long total_wt = 0, total_tat = 0, total_rt = 0;

    for (int i = 0; i < n; i++) {
        const Process *p = &cpu->procs[i];
        pm[i].start = cpu->first_start[i];
        pm[i].completion = cpu->completion[i];
        pm[i].turnaround = pm[i].completion - p->arrival;
        pm[i].waiting = pm[i].turnaround - p->burst;
        pm[i].response = pm[i].start - p->arrival;
        total_wt += pm[i].waiting;
        total_tat += pm[i].turnaround;
        total_rt += pm[i].response;
    }

    sum->total_time = cpu->nsegs > 0 ? cpu->segs[cpu->nsegs - 1].end : 0;
    sum->busy_time = 0;
    sum->overhead_time = 0;
    for (int k = 0; k < cpu->nsegs; k++) {
        int d = cpu->segs[k].end - cpu->segs[k].start;
        if (cpu->segs[k].proc >= 0)
            sum->busy_time += d;
        else if (cpu->segs[k].proc == SEG_CS)
            sum->overhead_time += d;
    }
    sum->idle_time = sum->total_time - sum->busy_time - sum->overhead_time;
    sum->context_switches = cpu->context_switches;

    sum->avg_waiting = n ? (double)total_wt / n : 0.0;
    sum->avg_turnaround = n ? (double)total_tat / n : 0.0;
    sum->avg_response = n ? (double)total_rt / n : 0.0;
    sum->utilization = sum->total_time ? 100.0 * sum->busy_time / sum->total_time : 0.0;
    sum->throughput = sum->total_time ? (double)n / sum->total_time : 0.0;
}
