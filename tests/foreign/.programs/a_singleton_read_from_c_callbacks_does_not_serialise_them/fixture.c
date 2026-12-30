/* The library tests/a_singleton_read_from_c_callbacks_does_not_serialise_them opens, one source for both systems:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c
   zig cc -shared -O1 -s -o fixture.dll fixture.c */
#define _GNU_SOURCE
#ifndef _WIN32
#include <sched.h>
#include <time.h>
#endif
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#define EXPORTED __declspec(dllexport)
typedef HANDLE made_thread;
static void start_thread(made_thread *made, void *(*run)(void *), void *given) {
    *made = CreateThread(0, 0, (LPTHREAD_START_ROUTINE)(void *)run, given, 0, 0);
}
static void join_thread(made_thread made) {
    WaitForSingleObject(made, INFINITE);
    CloseHandle(made);
}
#else
#include <pthread.h>
#define EXPORTED
typedef pthread_t made_thread;
static void start_thread(made_thread *made, void *(*run)(void *), void *given) { pthread_create(made, 0, run, given); }
static void join_thread(made_thread made) { pthread_join(made, 0); }
#endif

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
#ifdef _WIN32
/* The C runtime's qsort_s asks in another order than qsort_r, so a comparison that isn't a true order would end
   otherwise: here each pair is asked as qsort_r asks it. */
static void sort_numbers(int *numbers, int count, comparing compare, void *context) {
    for (int next = 1; next < count; next++) {
        for (int at = next; at > 0 && compare(&numbers[at - 1], &numbers[at], context) > 0; at--) {
            int held = numbers[at];
            numbers[at] = numbers[at - 1];
            numbers[at - 1] = held;
        }
    }
}
#endif

/* Each thread sorts its own numbers with qsort_r and the Spite comparison, which orders them from the largest down. */
static void *sort_one(void *given) {
    struct work *work = given;
    int *numbers = malloc(sizeof(int) * work->count);
    for (int index = 0; index < work->count; index++) numbers[index] = (index * 7919) % work->count;
#ifdef _WIN32
    sort_numbers(numbers, work->count, work->compare, work->context);
#else
    qsort_r(numbers, work->count, sizeof(int), work->compare, work->context);
#endif
    work->sorted = 1;
    for (int index = 1; index < work->count; index++) {
        if (numbers[index - 1] < numbers[index]) work->sorted = 0;
    }
    free(numbers);
    return 0;
}

EXPORTED int sort_on_threads(int threads, int count, comparing compare, void *context) {
    made_thread made[64];
    struct work works[64];
    for (int thread = 0; thread < threads; thread++) {
        works[thread].compare = compare;
        works[thread].context = context;
        works[thread].count = count;
        works[thread].sorted = 0;
        start_thread(&made[thread], sort_one, &works[thread]);
    }
    int sorted = 0;
    for (int thread = 0; thread < threads; thread++) {
        join_thread(made[thread]);
        sorted = sorted + works[thread].sorted;
    }
    return sorted;
}

/* Called by the Spite comparison: a thread's first call waits, up to ten seconds, until every thread is inside. */
EXPORTED void meet(int threads) {
    if (here) return;
    here = 1;
    __atomic_add_fetch(&arrived, 1, __ATOMIC_SEQ_CST);
#ifdef _WIN32
    unsigned long long start = GetTickCount64();
    while (__atomic_load_n(&arrived, __ATOMIC_SEQ_CST) < threads) {
        SwitchToThread();
        if (GetTickCount64() - start > 10000) return;
    }
#else
    struct timespec start;
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &start);
    while (__atomic_load_n(&arrived, __ATOMIC_SEQ_CST) < threads) {
        sched_yield();
        clock_gettime(CLOCK_MONOTONIC, &now);
        if (now.tv_sec - start.tv_sec > 10) return;
    }
#endif
    __atomic_add_fetch(&met, 1, __ATOMIC_SEQ_CST);
}

EXPORTED int met_count(void) { return __atomic_load_n(&met, __ATOMIC_SEQ_CST); }
