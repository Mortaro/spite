/* The shared object tests/a_singleton_read_from_c_callbacks_does_not_serialise_them opens through the system's dynamic
   linker, since it needs the C library:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdlib.h>
#include <time.h>

typedef int (*comparing)(const void *, const void *, void *);

struct work {
    comparing compare;
    void *context;
    int count;
    int sorted;
};

static int arrived;
static int met;
static __thread int here;

/* Each thread sorts its own numbers with qsort_r and the Spite comparison, which orders them from the largest down. */
static void *sort_one(void *given) {
    struct work *work = given;
    int *numbers = malloc(sizeof(int) * work->count);
    for (int index = 0; index < work->count; index++) numbers[index] = (index * 7919) % work->count;
    qsort_r(numbers, work->count, sizeof(int), work->compare, work->context);
    work->sorted = 1;
    for (int index = 1; index < work->count; index++) {
        if (numbers[index - 1] < numbers[index]) work->sorted = 0;
    }
    free(numbers);
    return 0;
}

int sort_on_threads(int threads, int count, comparing compare, void *context) {
    pthread_t made[64];
    struct work works[64];
    for (int thread = 0; thread < threads; thread++) {
        works[thread].compare = compare;
        works[thread].context = context;
        works[thread].count = count;
        works[thread].sorted = 0;
        pthread_create(&made[thread], 0, sort_one, &works[thread]);
    }
    int sorted = 0;
    for (int thread = 0; thread < threads; thread++) {
        pthread_join(made[thread], 0);
        sorted = sorted + works[thread].sorted;
    }
    return sorted;
}

/* Called by the Spite comparison: a thread's first call waits, up to ten seconds, until every thread is inside. */
void meet(int threads) {
    if (here) return;
    here = 1;
    __atomic_add_fetch(&arrived, 1, __ATOMIC_SEQ_CST);
    struct timespec start;
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &start);
    while (__atomic_load_n(&arrived, __ATOMIC_SEQ_CST) < threads) {
        sched_yield();
        clock_gettime(CLOCK_MONOTONIC, &now);
        if (now.tv_sec - start.tv_sec > 10) return;
    }
    __atomic_add_fetch(&met, 1, __ATOMIC_SEQ_CST);
}

int met_count(void) { return __atomic_load_n(&met, __ATOMIC_SEQ_CST); }
