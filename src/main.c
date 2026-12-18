/*
 * main.c - SmartSched command-line interface.
 *
 *   smartsched [options] <workload.csv | ->
 *
 * Reads a workload, runs the chosen scheduling algorithm(s) and prints the
 * Gantt chart and performance metrics as text (default) or JSON (-j).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include "metrics.h"
#include "output.h"
#include "workload.h"

#define EXIT_USAGE 1
#define EXIT_BAD_INPUT 2

static void usage(FILE *out)
{
    fprintf(out,
        "SmartSched - CPU scheduling simulator\n\n"
        "Usage: smartsched [options] <workload.csv>   (use '-' to read from standard input)\n\n"
        "Options:\n"
        "  -a ALGO   fcfs | sjf | srtf | rr | priority | mlfq | all   (default: all)\n"
        "  -q N      Round Robin time quantum (default 2)\n"
        "  -p        preemptive priority scheduling (default: non-preemptive)\n"
        "  -g K      priority aging: +1 priority every K waiting units (default 0 = off)\n"
        "  -o N      context-switch overhead in time units (default 0)\n"
        "  -m LIST   MLFQ quanta, e.g. 4,8 (last queue is always FCFS; default 4,8)\n"
        "  -b N      MLFQ priority boost period (default 0 = off)\n"
        "  -x        with -a all, also run MLFQ\n"
        "  -j        print JSON instead of text (used by the visualizer)\n"
        "  -h        show this help\n\n"
        "CSV format: header PID,Arrival,Burst,Priority then one process per line.\n"
        "Priority: a LOWER number means a HIGHER priority.\n");
}

/* Parses a non-negative integer option; exits with a message on error. */
static int int_option(const char *text, char flag, int min, int max)
{
    char *end;
    long v = strtol(text, &end, 10);
    if (*text == '\0' || *end != '\0' || v < min || v > max) {
        fprintf(stderr, "smartsched: -%c must be a whole number from %d to %d.\n", flag, min, max);
        exit(EXIT_USAGE);
    }
    return (int)v;
}

static void parse_quanta(char *text, Options *opt)
{
    opt->mlfq_levels = 0;
    for (char *tok = strtok(text, ","); tok; tok = strtok(NULL, ",")) {
        if (opt->mlfq_levels == MAX_MLFQ_LEVELS - 1) {
            fprintf(stderr, "smartsched: at most %d MLFQ quanta.\n", MAX_MLFQ_LEVELS - 1);
            exit(EXIT_USAGE);
        }
        opt->mlfq_quanta[opt->mlfq_levels++] = int_option(tok, 'm', 1, 1000);
    }
    if (opt->mlfq_levels == 0) {
        fprintf(stderr, "smartsched: -m needs at least one quantum.\n");
        exit(EXIT_USAGE);
    }
}

static int parse_algorithm(const char *name, Algorithm *alg)
{
    static const struct { const char *name; Algorithm alg; } table[] = {
        {"fcfs", ALG_FCFS}, {"sjf", ALG_SJF}, {"srtf", ALG_SRTF},
        {"rr", ALG_RR}, {"priority", ALG_PRIORITY}, {"mlfq", ALG_MLFQ},
    };
    for (size_t i = 0; i < sizeof table / sizeof table[0]; i++)
        if (strcasecmp(name, table[i].name) == 0) {
            *alg = table[i].alg;
            return 1;
        }
    return 0;
}

int main(int argc, char **argv)
{
    Options opt;
    options_default(&opt);
    const char *algo_name = "all";
    int json = 0, with_mlfq = 0, c;

    while ((c = getopt(argc, argv, "a:q:pg:o:m:b:xjh")) != -1) {
        switch (c) {
        case 'a': algo_name = optarg; break;
        case 'q': opt.quantum = int_option(optarg, 'q', 1, 1000); break;
        case 'p': opt.preemptive = 1; break;
        case 'g': opt.aging = int_option(optarg, 'g', 0, 1000); break;
        case 'o': opt.overhead = int_option(optarg, 'o', 0, 100); break;
        case 'm': parse_quanta(optarg, &opt); break;
        case 'b': opt.mlfq_boost = int_option(optarg, 'b', 0, 100000); break;
        case 'x': with_mlfq = 1; break;
        case 'j': json = 1; break;
        case 'h': usage(stdout); return 0;
        default:  usage(stderr); return EXIT_USAGE;
        }
    }
    if (optind != argc - 1) {
        usage(stderr);
        return EXIT_USAGE;
    }

    Algorithm list[6];
    int count = 0;
    if (strcasecmp(algo_name, "all") == 0) {
        Algorithm all[] = {ALG_FCFS, ALG_SJF, ALG_SRTF, ALG_RR, ALG_PRIORITY, ALG_MLFQ};
        count = with_mlfq ? 6 : 5;
        memcpy(list, all, sizeof(Algorithm) * (size_t)count);
    } else if (parse_algorithm(algo_name, &list[0])) {
        count = 1;
    } else {
        fprintf(stderr, "smartsched: unknown algorithm '%s'.\n", algo_name);
        return EXIT_USAGE;
    }

    /* ---- read the workload ---- */
    const char *path = argv[optind];
    FILE *in = strcmp(path, "-") == 0 ? stdin : fopen(path, "r");
    if (in == NULL) {
        perror(path);
        return EXIT_BAD_INPUT;
    }
    static Process procs[MAX_PROCESSES];
    int n = load_workload(in, procs, stderr);
    if (in != stdin)
        fclose(in);
    if (n < 0)
        return EXIT_BAD_INPUT;

    /* ---- simulate ---- */
    Schedule sched[6];
    Summary sums[6];
    ProcMetrics *pm = malloc(sizeof(ProcMetrics) * (size_t)n);
    if (pm == NULL)
        return EXIT_FAILURE;

    if (json)
        fputs(count > 1 ? "[\n" : "", stdout);
    for (int k = 0; k < count; k++) {
        run_algorithm(list[k], procs, n, &opt, &sched[k]);
        compute_metrics(&sched[k], pm, &sums[k]);
        if (json) {
            print_json(stdout, &sched[k], pm, &sums[k]);
            fputs(k < count - 1 ? ",\n" : "\n", stdout);
        } else {
            print_text(stdout, &sched[k], pm, &sums[k]);
        }
    }
    if (json && count > 1)
        fputs("]\n", stdout);
    if (!json && count > 1)
        print_comparison(stdout, sched, sums, count);

    for (int k = 0; k < count; k++)
        schedule_free(&sched[k]);
    free(pm);
    return 0;
}
