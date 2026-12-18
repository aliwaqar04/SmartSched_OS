/*
 * mlfq.c - Multilevel Feedback Queue (extension).
 *
 * 1. There are `levels` Round Robin queues (quantum quanta[i]) plus one final
 *    FCFS queue. Queue 0 has the highest priority.
 * 2. A new process always enters queue 0.
 * 3. A process that uses its WHOLE quantum is demoted one level.
 * 4. A lower queue runs only when all higher queues are empty. If a process
 *    appears in a higher queue, the running lower-level process is preempted
 *    and goes back to the TAIL of its own queue (same level, fresh quantum).
 * 5. Optional boost: every `boost` time units, every process moves back to
 *    queue 0 (prevents starvation).
 */
#include <stdlib.h>
#include "scheduler.h"

typedef struct {        /* simple circular FIFO queue of process indexes */
    int *items;
    int head, count, cap;
} Queue;

static void q_push(Queue *q, int x) { q->items[(q->head + q->count++) % q->cap] = x; }
static int  q_pop(Queue *q)
{
    int x = q->items[q->head];
    q->head = (q->head + 1) % q->cap;
    q->count--;
    return x;
}

int schedule_mlfq(CPU *cpu, const int *quanta, int levels, int boost)
{
    int n = cpu->n;
    if (n == 0)
        return 0;
    int total_levels = levels + 1;                /* + final FCFS queue */
    Queue q[MAX_MLFQ_LEVELS + 1];
    int *level = malloc(sizeof(int) * (size_t)n);
    int *order = malloc(sizeof(int) * (size_t)n);
    int *tmp = malloc(sizeof(int) * (size_t)n);
    if (level == NULL || order == NULL || tmp == NULL)
        abort();
    for (int l = 0; l < total_levels; l++) {
        q[l].items = malloc(sizeof(int) * (size_t)n);
        if (q[l].items == NULL)
            abort();
        q[l].head = q[l].count = 0;
        q[l].cap = n;
    }

    /* order[] = indexes sorted by arrival (stable) */
    for (int i = 0; i < n; i++)
        order[i] = i;
    for (int i = 1; i < n; i++) {
        int key = order[i], j = i - 1;
        while (j >= 0 && cpu->procs[order[j]].arrival > cpu->procs[key].arrival) {
            order[j + 1] = order[j];
            j--;
        }
        order[j + 1] = key;
    }

    int admitted = 0, running = -1, used = 0, demotions = 0;
    int next_boost = boost > 0 ? boost : -1;

    #define ADMIT() \
        while (admitted < n && cpu->procs[order[admitted]].arrival <= cpu->time) { \
            level[order[admitted]] = 0; \
            q_push(&q[0], order[admitted++]); \
        }

    while (!cpu_all_done(cpu)) {
        ADMIT();

        /* priority boost: move everyone back to queue 0, keeping queue order */
        while (next_boost != -1 && cpu->time >= next_boost) {
            int k = 0;
            for (int l = 0; l < total_levels; l++)
                while (q[l].count > 0)
                    tmp[k++] = q_pop(&q[l]);
            for (int j = 0; j < k; j++) {
                level[tmp[j]] = 0;
                q_push(&q[0], tmp[j]);
            }
            if (running != -1) {
                level[running] = 0;
                used = 0;
            }
            next_boost += boost;
        }

        /* preempt a lower-level process if a higher queue has work */
        if (running != -1) {
            for (int l = 0; l < level[running]; l++)
                if (q[l].count > 0) {
                    q_push(&q[level[running]], running);
                    running = -1;
                    break;
                }
        }

        if (running == -1) {
            int top = -1;
            for (int l = 0; l < total_levels && top == -1; l++)
                if (q[l].count > 0)
                    top = l;
            if (top == -1) {                      /* nothing ready: idle */
                cpu_idle_until(cpu, cpu->procs[order[admitted]].arrival);
                continue;
            }
            running = q_pop(&q[top]);
            used = 0;
        }

        cpu_dispatch(cpu, running);
        cpu_run(cpu, running, 1);
        used++;

        int lvl = level[running];
        if (cpu_is_done(cpu, running)) {
            running = -1;
        } else if (lvl < total_levels - 1 && used >= quanta[lvl]) {
            ADMIT();                              /* arrivals at this instant go first */
            level[running] = lvl + 1;
            q_push(&q[lvl + 1], running);
            demotions++;
            running = -1;
        }
    }
    #undef ADMIT

    for (int l = 0; l < total_levels; l++)
        free(q[l].items);
    free(level);
    free(order);
    free(tmp);
    return demotions;
}
