/*
 * round_robin.c - Round Robin with a FIFO ready queue and fixed time quantum.
 *
 * Same-instant rule: processes that arrive during (or exactly at the end of)
 * a time slice join the queue BEFORE the preempted process goes to the tail.
 */
#include <stdlib.h>
#include "scheduler.h"

/* order[] = process indexes sorted by arrival time (ties keep input order). */
static void sort_by_arrival(const CPU *cpu, int *order)
{
    for (int i = 0; i < cpu->n; i++)
        order[i] = i;
    for (int i = 1; i < cpu->n; i++) {          /* stable insertion sort */
        int key = order[i], j = i - 1;
        while (j >= 0 && cpu->procs[order[j]].arrival > cpu->procs[key].arrival) {
            order[j + 1] = order[j];
            j--;
        }
        order[j + 1] = key;
    }
}

void schedule_round_robin(CPU *cpu, int quantum)
{
    int n = cpu->n;
    if (n == 0)
        return;
    int *order = malloc(sizeof(int) * (size_t)n);
    int *queue = malloc(sizeof(int) * (size_t)n);   /* circular buffer; each process is in it at most once */
    if (order == NULL || queue == NULL)
        abort();
    int head = 0, count = 0, admitted = 0;

    sort_by_arrival(cpu, order);

    #define ENQUEUE(x) (queue[(head + count++) % n] = (x))
    #define ADMIT_ARRIVALS() \
        while (admitted < n && cpu->procs[order[admitted]].arrival <= cpu->time) \
            ENQUEUE(order[admitted++])

    ADMIT_ARRIVALS();
    while (!cpu_all_done(cpu)) {
        if (count == 0) {                       /* queue empty: idle until next arrival */
            cpu_idle_until(cpu, cpu->procs[order[admitted]].arrival);
            ADMIT_ARRIVALS();
            continue;
        }
        int current = queue[head];
        head = (head + 1) % n;
        count--;

        cpu_dispatch(cpu, current);
        cpu_run(cpu, current, quantum);         /* runs min(quantum, remaining) */
        ADMIT_ARRIVALS();                       /* newcomers first ...          */
        if (!cpu_is_done(cpu, current))
            ENQUEUE(current);                   /* ... then the preempted process */
    }
    #undef ENQUEUE
    #undef ADMIT_ARRIVALS
    free(order);
    free(queue);
}
