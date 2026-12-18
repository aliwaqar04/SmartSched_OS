/* output.c - prints results as readable text (with an ASCII Gantt chart) or JSON. */
#include <string.h>
#include "output.h"

#define BLOCKS_PER_ROW 12

static const char *seg_label(const Schedule *s, const Segment *g)
{
    if (g->proc == SEG_IDLE) return "IDLE";
    if (g->proc == SEG_CS) return "CS";
    return s->cpu.procs[g->proc].pid;
}

/* Draws the Gantt chart in rows of up to BLOCKS_PER_ROW blocks:
 *   +------+------+
 *   |  P1  |  P2  |
 *   +------+------+
 *   0      8      12                                                  */
void print_gantt(FILE *out, const Schedule *s)
{
    const CPU *cpu = &s->cpu;
    for (int first = 0; first < cpu->nsegs; first += BLOCKS_PER_ROW) {
        int last = first + BLOCKS_PER_ROW;
        if (last > cpu->nsegs)
            last = cpu->nsegs;
        int width[BLOCKS_PER_ROW];
        for (int k = first; k < last; k++) {
            int w = (int)strlen(seg_label(s, &cpu->segs[k])) + 2;
            width[k - first] = w < 5 ? 5 : w;
        }
        /* top border, labels, bottom border */
        for (int line = 0; line < 3; line++) {
            for (int k = first; k < last; k++) {
                int w = width[k - first];
                if (line == 1) {
                    const char *lab = seg_label(s, &cpu->segs[k]);
                    int pad = w - (int)strlen(lab);
                    fprintf(out, "|%*s%s%*s", pad / 2, "", lab, pad - pad / 2, "");
                } else {
                    fputc('+', out);
                    for (int c = 0; c < w; c++)
                        fputc('-', out);
                }
            }
            fputs(line == 1 ? "|\n" : "+\n", out);
        }
        /* time labels under each boundary */
        int col = fprintf(out, "%d", cpu->segs[first].start);
        int boundary = 0;
        for (int k = first; k < last; k++) {
            boundary += width[k - first] + 1;
            int gap = boundary - col;
            if (gap < 1) gap = 1;
            col += fprintf(out, "%*s%d", gap, "", cpu->segs[k].end);
        }
        fputs("\n\n", out);
    }
}

void print_text(FILE *out, const Schedule *s, const ProcMetrics *pm, const Summary *sum)
{
    const CPU *cpu = &s->cpu;
    fprintf(out, "=== %s ===\n\n", s->name);
    fprintf(out, "Gantt chart:\n");
    print_gantt(out, s);

    fprintf(out, "%-10s %7s %5s %8s %5s %10s %10s %7s %8s\n", "PID", "Arrival", "Burst",
            "Priority", "Start", "Completion", "Turnaround", "Waiting", "Response");
    for (int i = 0; i < cpu->n; i++) {
        const Process *p = &cpu->procs[i];
        fprintf(out, "%-10s %7d %5d %8d %5d %10d %10d %7d %8d\n", p->pid, p->arrival, p->burst,
                p->priority, pm[i].start, pm[i].completion, pm[i].turnaround, pm[i].waiting,
                pm[i].response);
    }
    fprintf(out, "\nAverage waiting time    : %.3f\n", sum->avg_waiting);
    fprintf(out, "Average turnaround time : %.3f\n", sum->avg_turnaround);
    fprintf(out, "Average response time   : %.3f\n", sum->avg_response);
    fprintf(out, "CPU utilization         : %.2f %%\n", sum->utilization);
    fprintf(out, "Throughput              : %.4f processes/unit\n", sum->throughput);
    fprintf(out, "Total / busy / idle time: %d / %d / %d\n", sum->total_time, sum->busy_time,
            sum->idle_time);
    fprintf(out, "Switch overhead time    : %d\n", sum->overhead_time);
    fprintf(out, "Context switches        : %d\n", sum->context_switches);
    if (s->note[0])
        fprintf(out, "Note                    : %s\n", s->note);
    fputc('\n', out);
}

void print_comparison(FILE *out, const Schedule *s, const Summary *sums, int count)
{
    fprintf(out, "=== Algorithm comparison (same workload) ===\n\n");
    fprintf(out, "%-36s %8s %8s %8s %7s %10s %8s\n", "Algorithm", "Avg WT", "Avg TAT", "Avg RT",
            "Util %", "Throughput", "Switches");
    for (int k = 0; k < count; k++)
        fprintf(out, "%-36s %8.3f %8.3f %8.3f %7.2f %10.4f %8d\n", s[k].name, sums[k].avg_waiting,
                sums[k].avg_turnaround, sums[k].avg_response, sums[k].utilization,
                sums[k].throughput, sums[k].context_switches);

    /* best (lowest) value for the three time metrics */
    const char *labels[3] = {"average waiting time", "average turnaround time", "average response time"};
    for (int m = 0; m < 3; m++) {
        double best = 0;
        for (int k = 0; k < count; k++) {
            double v = m == 0 ? sums[k].avg_waiting : m == 1 ? sums[k].avg_turnaround : sums[k].avg_response;
            if (k == 0 || v < best)
                best = v;
        }
        fprintf(out, "%sLowest %s:", m == 0 ? "\n" : "", labels[m]);
        for (int k = 0; k < count; k++) {
            double v = m == 0 ? sums[k].avg_waiting : m == 1 ? sums[k].avg_turnaround : sums[k].avg_response;
            if (v == best)
                fprintf(out, " [%s]", s[k].name);
        }
        fputc('\n', out);
    }
    fprintf(out, "\nNo algorithm is best for every workload: the winner depends on the workload and the metric.\n");
}

/* PIDs are validated to contain only [A-Za-z0-9_-], so no JSON escaping is needed. */
void print_json(FILE *out, const Schedule *s, const ProcMetrics *pm, const Summary *sum)
{
    const CPU *cpu = &s->cpu;
    fprintf(out, "{\"algorithm\": \"%s\", \"note\": \"%s\",\n \"segments\": [", s->name, s->note);
    for (int k = 0; k < cpu->nsegs; k++)
        fprintf(out, "%s{\"pid\": \"%s\", \"start\": %d, \"end\": %d}", k ? ", " : "",
                seg_label(s, &cpu->segs[k]), cpu->segs[k].start, cpu->segs[k].end);
    fprintf(out, "],\n \"processes\": [");
    for (int i = 0; i < cpu->n; i++) {
        const Process *p = &cpu->procs[i];
        fprintf(out, "%s{\"pid\": \"%s\", \"arrival\": %d, \"burst\": %d, \"priority\": %d, "
                "\"start\": %d, \"completion\": %d, \"turnaround\": %d, \"waiting\": %d, \"response\": %d}",
                i ? ", " : "", p->pid, p->arrival, p->burst, p->priority, pm[i].start,
                pm[i].completion, pm[i].turnaround, pm[i].waiting, pm[i].response);
    }
    fprintf(out, "],\n \"summary\": {\"avg_waiting\": %.3f, \"avg_turnaround\": %.3f, "
            "\"avg_response\": %.3f, \"utilization\": %.2f, \"throughput\": %.4f, "
            "\"total_time\": %d, \"busy_time\": %d, \"idle_time\": %d, \"overhead_time\": %d, "
            "\"context_switches\": %d}}", sum->avg_waiting, sum->avg_turnaround, sum->avg_response,
            sum->utilization, sum->throughput, sum->total_time, sum->busy_time, sum->idle_time,
            sum->overhead_time, sum->context_switches);
}
