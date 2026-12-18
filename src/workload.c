/*
 * workload.c - reads a workload CSV and validates every field.
 *
 * Rules: PID 1-31 characters (letters, digits, '_' or '-'), unique, not the
 * reserved words IDLE / CS; Arrival >= 0; Burst >= 1; Priority >= 0; all whole
 * numbers; at most MAX_PROCESSES rows. Blank lines and Windows line endings
 * are accepted. Fields are separated by commas (quoted fields are not supported).
 */
#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include "workload.h"

#define LINE_LEN 512
#define MAX_FIELDS 16
#define MAX_VALUE 10000        /* keeps simulations fast and far from int overflow */

/* Remove leading/trailing whitespace (including '\r') in place. */
static char *trim(char *s)
{
    while (isspace((unsigned char)*s))
        s++;
    char *end = s + strlen(s);
    while (end > s && isspace((unsigned char)end[-1]))
        *--end = '\0';
    return s;
}

/* Split a line on commas. Returns the number of fields. */
static int split(char *line, char **fields)
{
    int count = 0;
    char *p = line;
    while (count < MAX_FIELDS) {
        char *comma = strchr(p, ',');
        if (comma)
            *comma = '\0';
        fields[count++] = trim(p);
        if (!comma)
            break;
        p = comma + 1;
    }
    return count;
}

/* Parse a whole number. Returns 1 on success. */
static int parse_int(const char *s, int *out)
{
    if (*s == '\0')
        return 0;
    errno = 0;
    char *end;
    long v = strtol(s, &end, 10);
    if (*end != '\0' || errno == ERANGE || v < INT_MIN || v > INT_MAX)
        return 0;
    *out = (int)v;
    return 1;
}

static int valid_pid_chars(const char *s)
{
    for (; *s; s++)
        if (!isalnum((unsigned char)*s) && *s != '_' && *s != '-')
            return 0;
    return 1;
}

int load_workload(FILE *in, Process *procs, FILE *err)
{
    char line[LINE_LEN];
    char *f[MAX_FIELDS];
    int col_pid = -1, col_arr = -1, col_burst = -1, col_pri = -1;
    int have_header = 0, n = 0, errors = 0, line_no = 0, row = 0;

    while (fgets(line, sizeof line, in) != NULL) {
        line_no++;
        if (strchr(line, '\n') == NULL && !feof(in)) {
            fprintf(err, "Line %d: line is too long.\n", line_no);
            return -1;
        }
        char *text = trim(line);
        if (*text == '\0')
            continue;                                   /* blank line */
        int nf = split(text, f);

        if (!have_header) {
            for (int i = 0; i < nf; i++) {
                if (strcasecmp(f[i], "pid") == 0) col_pid = i;
                else if (strcasecmp(f[i], "arrival") == 0) col_arr = i;
                else if (strcasecmp(f[i], "burst") == 0) col_burst = i;
                else if (strcasecmp(f[i], "priority") == 0) col_pri = i;
            }
            if (col_pid < 0 || col_arr < 0 || col_burst < 0 || col_pri < 0) {
                fprintf(err, "Header must contain the columns PID, Arrival, Burst, Priority.\n");
                return -1;
            }
            have_header = 1;
            continue;
        }

        row++;
        if (n >= MAX_PROCESSES) {
            fprintf(err, "Too many processes: the maximum is %d.\n", MAX_PROCESSES);
            return -1;
        }
        int needed = col_pid;
        if (col_arr > needed) needed = col_arr;
        if (col_burst > needed) needed = col_burst;
        if (col_pri > needed) needed = col_pri;
        if (nf <= needed) {
            fprintf(err, "Row %d: expected at least %d values.\n", row, needed + 1);
            errors++;
            continue;
        }

        Process p;
        int ok = 1;
        const char *pid = f[col_pid];
        if (*pid == '\0') {
            fprintf(err, "Row %d: PID is empty.\n", row);
            ok = 0;
        } else if (strlen(pid) >= PID_LEN) {
            fprintf(err, "Row %d: PID '%s' is longer than %d characters.\n", row, pid, PID_LEN - 1);
            ok = 0;
        } else if (!valid_pid_chars(pid)) {
            fprintf(err, "Row %d: PID '%s' may only use letters, digits, '_' and '-'.\n", row, pid);
            ok = 0;
        } else if (strcasecmp(pid, "IDLE") == 0 || strcasecmp(pid, "CS") == 0) {
            fprintf(err, "Row %d: '%s' is a reserved name; choose another PID.\n", row, pid);
            ok = 0;
        } else {
            for (int j = 0; j < n; j++)
                if (strcmp(procs[j].pid, pid) == 0) {
                    fprintf(err, "Row %d: duplicate PID '%s'.\n", row, pid);
                    ok = 0;
                    break;
                }
        }

        struct { const char *name; int col; int min; int *dst; } nums[] = {
            {"Arrival", col_arr, 0, &p.arrival},
            {"Burst", col_burst, 1, &p.burst},
            {"Priority", col_pri, 0, &p.priority},
        };
        for (int k = 0; k < 3; k++) {
            int v;
            if (!parse_int(f[nums[k].col], &v)) {
                fprintf(err, "Row %d (%s): %s must be a whole number.\n", row, pid, nums[k].name);
                ok = 0;
            } else if (v < nums[k].min) {
                fprintf(err, "Row %d (%s): %s must be %s.\n", row, pid, nums[k].name,
                        nums[k].min == 1 ? "greater than 0" : "0 or more");
                ok = 0;
            } else if (v > MAX_VALUE) {
                fprintf(err, "Row %d (%s): %s must be at most %d.\n", row, pid, nums[k].name, MAX_VALUE);
                ok = 0;
            } else {
                *nums[k].dst = v;
            }
        }

        if (ok) {
            strcpy(p.pid, pid);
            procs[n++] = p;
        } else {
            errors++;
        }
    }

    if (!have_header) {
        fprintf(err, "The input is empty.\n");
        return -1;
    }
    if (errors > 0)
        return -1;
    if (n == 0) {
        fprintf(err, "The workload has no processes.\n");
        return -1;
    }
    return n;
}
