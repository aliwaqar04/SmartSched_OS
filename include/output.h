/* output.h - printing results as human-readable text or JSON. */
#ifndef SMARTSCHED_OUTPUT_H
#define SMARTSCHED_OUTPUT_H

#include <stdio.h>
#include "metrics.h"

void print_text(FILE *out, const Schedule *s, const ProcMetrics *pm, const Summary *sum);
void print_gantt(FILE *out, const Schedule *s);
void print_comparison(FILE *out, const Schedule *s, const Summary *sums, int count);
void print_json(FILE *out, const Schedule *s, const ProcMetrics *pm, const Summary *sum);

#endif
