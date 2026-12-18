/*
 * process.h - the Process type and workload limits.
 */
#ifndef SMARTSCHED_PROCESS_H
#define SMARTSCHED_PROCESS_H

#define MAX_PROCESSES 200   /* largest workload accepted                  */
#define PID_LEN       32    /* max PID length including the '\0'          */

/* One process in the workload. Times are whole time units. */
typedef struct {
    char pid[PID_LEN];
    int  arrival;   /* time the process enters the ready queue (>= 0)      */
    int  burst;     /* CPU time it needs (>= 1)                            */
    int  priority;  /* LOWER number = HIGHER priority (>= 0)               */
} Process;

#endif
