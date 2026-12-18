/*
 * unit_tests.c - automated tests for the SmartSched engine.
 *
 * Every expected Gantt chart and metric below was calculated BY HAND from the
 * algorithm rules, not copied from the program's output.
 * Run with:  make test
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "metrics.h"
#include "workload.h"

static int tests_run = 0, tests_failed = 0;

#define CHECK(cond, ...) do { \
        tests_run++; \
        if (!(cond)) { \
            tests_failed++; \
            printf("  FAIL %s:%d: ", __FILE__, __LINE__); \
            printf(__VA_ARGS__); \
            printf("\n"); \
        } \
    } while (0)

/* ---------- helpers ---------- */

static Process P(const char *pid, int arrival, int burst, int priority)
{
    Process p;
    snprintf(p.pid, sizeof p.pid, "%s", pid);
    p.arrival = arrival;
    p.burst = burst;
    p.priority = priority;
    return p;
}

/* Gantt chart as text, e.g. "P1:0-8 P2:8-12" */
static void gantt_string(const Schedule *s, char *buf, size_t size)
{
    size_t len = 0;
    buf[0] = '\0';
    for (int k = 0; k < s->cpu.nsegs && len < size; k++) {
        const Segment *g = &s->cpu.segs[k];
        const char *name = g->proc == SEG_IDLE ? "IDLE" : g->proc == SEG_CS ? "CS" : s->cpu.procs[g->proc].pid;
        len += (size_t)snprintf(buf + len, size - len, "%s%s:%d-%d", k ? " " : "", name, g->start, g->end);
    }
}

/* Runs `alg`, checks the Gantt chart, returns the summary (and per-process metrics in pm). */
static Summary run_and_check(const char *test, Algorithm alg, Process *procs, int n, const Options *opt,
                             const char *expected_gantt, ProcMetrics *pm)
{
    Schedule s;
    Summary sum;
    ProcMetrics local[MAX_PROCESSES];
    char got[4096];
    run_algorithm(alg, procs, n, opt, &s);
    compute_metrics(&s, pm ? pm : local, &sum);
    gantt_string(&s, got, sizeof got);
    CHECK(strcmp(got, expected_gantt) == 0, "%s\n      expected: %s\n      got:      %s", test, expected_gantt, got);
    schedule_free(&s);
    return sum;
}

static int near(double a, double b) { return fabs(a - b) < 1e-9; }

static Options defaults(void)
{
    Options o;
    options_default(&o);
    return o;
}

/* Textbook workload used by most OS books */
static Process TB[5];
static void load_textbook(void)
{
    TB[0] = P("P1", 0, 8, 3); TB[1] = P("P2", 1, 4, 1); TB[2] = P("P3", 2, 9, 4);
    TB[3] = P("P4", 3, 5, 2); TB[4] = P("P5", 4, 2, 5);
}

/* ---------- FCFS ---------- */
static void test_fcfs(void)
{
    Options o = defaults();
    ProcMetrics pm[5];
    load_textbook();
    Summary s = run_and_check("FCFS textbook", ALG_FCFS, TB, 5, &o,
                              "P1:0-8 P2:8-12 P3:12-21 P4:21-26 P5:26-28", pm);
    int wt[5] = {0, 7, 10, 18, 22};
    for (int i = 0; i < 5; i++)
        CHECK(pm[i].waiting == wt[i], "FCFS waiting of %s: expected %d got %d", TB[i].pid, wt[i], pm[i].waiting);
    CHECK(near(s.avg_waiting, 11.4) && near(s.avg_turnaround, 17.0), "FCFS averages");
    CHECK(s.context_switches == 4, "FCFS switches = %d", s.context_switches);

    Process idle[] = {P("P1", 2, 3, 1), P("P2", 10, 2, 1)};
    s = run_and_check("FCFS idle gaps", ALG_FCFS, idle, 2, &o, "IDLE:0-2 P1:2-5 IDLE:5-10 P2:10-12", NULL);
    CHECK(s.total_time == 12 && s.busy_time == 5 && s.idle_time == 7, "idle accounting");
    CHECK(near(s.utilization, 500.0 / 12) && near(s.throughput, 2.0 / 12), "utilization/throughput");
    CHECK(s.context_switches == 1, "P1 -> idle -> P2 must be 1 switch, got %d", s.context_switches);

    Process one[] = {P("A", 0, 5, 1)};
    s = run_and_check("FCFS single process", ALG_FCFS, one, 1, &o, "A:0-5", NULL);
    CHECK(s.context_switches == 0, "single process has no switch");

    Process same[] = {P("B", 0, 2, 1), P("A", 0, 2, 1)};
    run_and_check("FCFS simultaneous arrival -> input order", ALG_FCFS, same, 2, &o, "B:0-2 A:2-4", NULL);

    Process ov[] = {P("P1", 0, 2, 1), P("P2", 0, 3, 1)};
    o.overhead = 1;
    s = run_and_check("FCFS with overhead 1", ALG_FCFS, ov, 2, &o, "P1:0-2 CS:2-3 P2:3-6", NULL);
    CHECK(s.busy_time == 5 && s.overhead_time == 1 && s.idle_time == 0, "overhead accounting");
    CHECK(near(s.avg_waiting, 1.5), "overhead shifts waiting time");
}

/* ---------- SJF ---------- */
static void test_sjf(void)
{
    Options o = defaults();
    load_textbook();
    Summary s = run_and_check("SJF textbook", ALG_SJF, TB, 5, &o, "P1:0-8 P5:8-10 P2:10-14 P4:14-19 P3:19-28", NULL);
    CHECK(near(s.avg_waiting, 8.2), "SJF avg waiting");

    Process late[] = {P("P1", 0, 6, 1), P("P2", 2, 1, 1)};
    run_and_check("SJF ignores processes that have not arrived", ALG_SJF, late, 2, &o, "P1:0-6 P2:6-7", NULL);

    Process tie[] = {P("P1", 0, 5, 1), P("P2", 1, 2, 1), P("P3", 1, 2, 1)};
    run_and_check("SJF tie on burst", ALG_SJF, tie, 3, &o, "P1:0-5 P2:5-7 P3:7-9", NULL);

    Process gap[] = {P("P1", 0, 1, 1), P("P2", 4, 2, 1)};
    run_and_check("SJF idle gap", ALG_SJF, gap, 2, &o, "P1:0-1 IDLE:1-4 P2:4-6", NULL);
}

/* ---------- SRTF ---------- */
static void test_srtf(void)
{
    Options o = defaults();
    ProcMetrics pm[4];
    Process w[] = {P("P1", 0, 7, 1), P("P2", 2, 4, 1), P("P3", 4, 1, 1), P("P4", 5, 4, 1)};
    Summary s = run_and_check("SRTF classic preemption", ALG_SRTF, w, 4, &o,
                              "P1:0-2 P2:2-4 P3:4-5 P2:5-7 P4:7-11 P1:11-16", pm);
    int wt[4] = {9, 1, 0, 2}, rt[4] = {0, 0, 0, 2};
    for (int i = 0; i < 4; i++)
        CHECK(pm[i].waiting == wt[i] && pm[i].response == rt[i], "SRTF WT/RT of %s", w[i].pid);
    CHECK(s.context_switches == 5, "SRTF switches = %d", s.context_switches);

    load_textbook();
    s = run_and_check("SRTF textbook", ALG_SRTF, TB, 5, &o, "P1:0-1 P2:1-5 P5:5-7 P4:7-12 P1:12-19 P3:19-28", NULL);
    CHECK(near(s.avg_waiting, 6.6), "SRTF avg waiting");

    Process eq[] = {P("P1", 0, 4, 1), P("P2", 1, 3, 1)};
    run_and_check("SRTF equal remaining time does not preempt", ALG_SRTF, eq, 2, &o, "P1:0-4 P2:4-7", NULL);

    Process late[] = {P("P1", 3, 2, 1)};
    run_and_check("SRTF idle before first arrival", ALG_SRTF, late, 1, &o, "IDLE:0-3 P1:3-5", NULL);
}

/* ---------- Round Robin ---------- */
static void test_rr(void)
{
    Options o = defaults();
    o.quantum = 2;
    load_textbook();
    Summary s = run_and_check("RR textbook q=2", ALG_RR, TB, 5, &o,
        "P1:0-2 P2:2-4 P3:4-6 P1:6-8 P4:8-10 P5:10-12 P2:12-14 P3:14-16 P1:16-18 P4:18-20 P3:20-22 P1:22-24 P4:24-25 P3:25-28",
        NULL);
    CHECK(near(s.avg_waiting, 13.0) && near(s.avg_response, 2.8), "RR averages");
    CHECK(s.context_switches == 13, "RR switches = %d", s.context_switches);

    Process early[] = {P("P1", 0, 2, 1), P("P2", 0, 5, 1)};
    o.quantum = 4;
    s = run_and_check("RR process finishes before quantum", ALG_RR, early, 2, &o, "P1:0-2 P2:2-7", NULL);
    CHECK(s.context_switches == 1, "RR early finish switches");

    Process newc[] = {P("P1", 0, 4, 1), P("P2", 2, 2, 1)};
    o.quantum = 2;
    run_and_check("RR newcomer queued before preempted process", ALG_RR, newc, 2, &o, "P1:0-2 P2:2-4 P1:4-6", NULL);

    Process gap[] = {P("P1", 0, 1, 1), P("P2", 5, 2, 1)};
    run_and_check("RR idle period", ALG_RR, gap, 2, &o, "P1:0-1 IDLE:1-5 P2:5-7", NULL);

    o.quantum = 100;
    load_textbook();
    run_and_check("RR with huge quantum equals FCFS", ALG_RR, TB, 5, &o,
                  "P1:0-8 P2:8-12 P3:12-21 P4:21-26 P5:26-28", NULL);
}

/* ---------- Priority ---------- */
static void test_priority(void)
{
    Options o = defaults();
    Process w[] = {P("P1", 0, 4, 3), P("P2", 1, 2, 1), P("P3", 2, 3, 2)};
    run_and_check("Priority non-preemptive", ALG_PRIORITY, w, 3, &o, "P1:0-4 P2:4-6 P3:6-9", NULL);
    o.preemptive = 1;
    Summary s = run_and_check("Priority preemptive", ALG_PRIORITY, w, 3, &o, "P1:0-1 P2:1-3 P3:3-6 P1:6-9", NULL);
    CHECK(s.context_switches == 3, "preemptive priority switches = %d", s.context_switches);

    o.preemptive = 0;
    load_textbook();
    s = run_and_check("Priority textbook", ALG_PRIORITY, TB, 5, &o, "P1:0-8 P2:8-12 P4:12-17 P3:17-26 P5:26-28", NULL);
    CHECK(near(s.avg_waiting, 10.6), "priority avg waiting");

    Process tie[] = {P("B", 0, 2, 1), P("A", 0, 2, 1), P("C", 0, 2, 0)};
    run_and_check("Priority ties", ALG_PRIORITY, tie, 3, &o, "C:0-2 B:2-4 A:4-6", NULL);

    /* Starvation: "Low" keeps losing to high-priority arrivals */
    Process st[] = {P("Low", 0, 4, 9), P("H1", 0, 3, 1), P("H2", 2, 3, 1), P("H3", 5, 3, 1),
                    P("H4", 8, 3, 1), P("H5", 11, 3, 1), P("H6", 14, 3, 1)};
    ProcMetrics pm[7];
    run_and_check("Starvation without aging", ALG_PRIORITY, st, 7, &o,
                  "H1:0-3 H2:3-6 H3:6-9 H4:9-12 H5:12-15 H6:15-18 Low:18-22", pm);
    CHECK(pm[0].waiting == 18, "Low waits 18 without aging, got %d", pm[0].waiting);
    o.aging = 1;
    run_and_check("Starvation with aging 1", ALG_PRIORITY, st, 7, &o,
                  "H1:0-3 H2:3-6 H3:6-9 Low:9-13 H4:13-16 H5:16-19 H6:19-22", pm);
    CHECK(pm[0].waiting == 9, "Low waits 9 with aging, got %d", pm[0].waiting);
}

/* ---------- MLFQ ---------- */
static void test_mlfq(void)
{
    Options o = defaults();      /* quanta 4, 8, then FCFS */
    load_textbook();
    run_and_check("MLFQ textbook", ALG_MLFQ, TB, 5, &o,
                  "P1:0-4 P2:4-8 P3:8-12 P4:12-16 P5:16-18 P1:18-22 P3:22-27 P4:27-28", NULL);

    Process w[] = {P("A", 0, 6, 1), P("B", 3, 1, 1)};
    o.mlfq_quanta[0] = 2;
    o.mlfq_quanta[1] = 4;
    run_and_check("MLFQ higher-queue arrival preempts", ALG_MLFQ, w, 2, &o, "A:0-3 B:3-4 A:4-7", NULL);
}

/* ---------- CPU model ---------- */
static void test_cpu_model(void)
{
    Process p[] = {P("P1", 0, 4, 1)};
    CPU cpu;
    cpu_init(&cpu, p, 1, 0);
    cpu_dispatch(&cpu, 0); cpu_run(&cpu, 0, 2);
    cpu_idle_until(&cpu, 5);
    cpu_dispatch(&cpu, 0); cpu_run(&cpu, 0, 2);
    CHECK(cpu.context_switches == 0, "P1 -> idle -> P1 is not a switch");
    CHECK(cpu.completion[0] == 7 && cpu.first_start[0] == 0, "completion/first start");
    cpu_free(&cpu);

    cpu_init(&cpu, p, 1, 3);
    cpu_dispatch(&cpu, 0); cpu_run(&cpu, 0, 4);
    CHECK(cpu.context_switches == 0 && cpu.time == 4, "first dispatch has no switch and no overhead");
    cpu_free(&cpu);
}

/* ---------- invariants on random workloads ---------- */
static unsigned rng_state = 12345;
static int rnd(int lo, int hi)
{
    rng_state = rng_state * 1103515245u + 12345u;
    return lo + (int)((rng_state >> 16) % (unsigned)(hi - lo + 1));
}

static void check_invariants(const Schedule *s, const char *what)
{
    const CPU *c = &s->cpu;
    int ok = c->nsegs > 0 && c->segs[0].start == 0;
    int executed[MAX_PROCESSES] = {0};
    for (int k = 0; k < c->nsegs; k++) {
        if (k > 0 && c->segs[k - 1].end != c->segs[k].start) ok = 0;          /* no gaps/overlaps */
        int i = c->segs[k].proc;
        if (i >= 0) {
            if (c->segs[k].start < c->procs[i].arrival) ok = 0;            /* never before arrival */
            executed[i] += c->segs[k].end - c->segs[k].start;
        }
    }
    for (int i = 0; i < c->n; i++)
        if (executed[i] != c->procs[i].burst || c->completion[i] < 0) ok = 0; /* exactly its burst */

    /* switches = changes between consecutive process blocks */
    int switches = 0, prev = -1;
    for (int k = 0; k < c->nsegs; k++) {
        int i = c->segs[k].proc;
        if (i < 0) continue;
        if (prev != -1 && prev != i) switches++;
        prev = i;
    }
    ProcMetrics pm[MAX_PROCESSES];
    Summary sum;
    compute_metrics(s, pm, &sum);
    for (int i = 0; i < c->n; i++)
        if (pm[i].waiting < 0 || pm[i].response > pm[i].waiting) ok = 0;
    if (sum.busy_time + sum.idle_time + sum.overhead_time != sum.total_time) ok = 0;
    CHECK(ok && switches == c->context_switches, "invariants broken for %s", what);
}

static void test_random_workloads(void)
{
    for (int round = 0; round < 60; round++) {
        int n = round == 59 ? 150 : rnd(1, 15);
        Process w[MAX_PROCESSES];
        for (int i = 0; i < n; i++) {
            char name[16];
            snprintf(name, sizeof name, "P%d", i + 1);
            w[i] = P(name, rnd(0, 40), rnd(1, 12), rnd(0, 5));
        }
        Options o = defaults();
        o.quantum = rnd(1, 5);
        o.overhead = rnd(0, 1);
        o.preemptive = round % 2;
        o.aging = rnd(0, 3);
        o.mlfq_boost = rnd(0, 1) * 10;
        for (int a = ALG_FCFS; a <= ALG_MLFQ; a++) {
            Schedule s;
            run_algorithm((Algorithm)a, w, n, &o, &s);
            check_invariants(&s, s.name);
            schedule_free(&s);
        }
    }
}

/* ---------- CSV validation ---------- */
static int parse(const char *text)
{
    Process procs[MAX_PROCESSES];
    FILE *in = fmemopen((void *)text, strlen(text), "r");
    FILE *devnull = fopen("/dev/null", "w");
    int n = load_workload(in, procs, devnull);
    fclose(in);
    fclose(devnull);
    return n;
}

static void test_validation(void)
{
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,3,1\nP2,2,4,2\n") == 2, "valid CSV");
    CHECK(parse("pid , arrival,burst,PRIORITY\r\n\r\nP1,0,3,1\r\n") == 1, "case-insensitive header, CRLF, blank line");
    CHECK(parse("Burst,PID,Priority,Arrival\n5,P1,1,0\n") == 1, "columns in any order");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,3,1\nP1,1,2,1\n") == -1, "duplicate PID");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,-1,3,1\n") == -1, "negative arrival");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,0,1\n") == -1, "zero burst");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,2.5,1\n") == -1, "non-integer burst");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,x,2,1\n") == -1, "not a number");
    CHECK(parse("PID,Arrival,Burst,Priority\n,0,2,1\n") == -1, "empty PID");
    CHECK(parse("PID,Arrival,Burst,Priority\nIDLE,0,2,1\n") == -1, "reserved PID");
    CHECK(parse("PID,Arrival,Burst,Priority\nP 1,0,2,1\n") == -1, "PID with a space");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,2,-1\n") == -1, "negative priority");
    CHECK(parse("PID,Arrival,Burst,Priority\nP1,0,2\n") == -1, "missing value");
    CHECK(parse("PID,Arrival,Burst\nP1,0,2\n") == -1, "missing column");
    CHECK(parse("PID,Arrival,Burst,Priority\n") == -1, "no processes");
    CHECK(parse("") == -1, "empty input");
}

int main(void)
{
    struct { const char *name; void (*fn)(void); } groups[] = {
        {"FCFS", test_fcfs}, {"SJF", test_sjf}, {"SRTF", test_srtf}, {"Round Robin", test_rr},
        {"Priority + aging", test_priority}, {"MLFQ", test_mlfq}, {"CPU model", test_cpu_model},
        {"Random workload invariants", test_random_workloads}, {"CSV validation", test_validation},
    };
    for (size_t g = 0; g < sizeof groups / sizeof groups[0]; g++) {
        int before = tests_failed, run_before = tests_run;
        groups[g].fn();
        printf("[%s] %-28s %d checks\n", tests_failed == before ? "PASS" : "FAIL", groups[g].name,
               tests_run - run_before);
    }
    printf("\n%d checks, %d failed\n", tests_run, tests_failed);
    return tests_failed ? EXIT_FAILURE : EXIT_SUCCESS;
}
