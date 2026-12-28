/* The library tests/a_linux_build_stays_flat_when_c_starts_threads_that_call_back opens, one source for both systems:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c
   zig cc -shared -O1 -s -o fixture.dll fixture.c */
#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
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
#ifndef _WIN32
#include <stdio.h>
#include <unistd.h>
#endif

typedef long long (*adding)(long long, void *);

struct job {
    adding add;
    void *context;
    long long amount;
    long long answer;
};

static void *run_one(void *given) {
    struct job *job = given;
    job->answer = job->add(job->amount, job->context);
    return 0;
}

/* Starts one thread for each amount, one after another, and each calls the Spite function once before it ends. */
EXPORTED long long add_on_new_threads(int count, adding add, void *context) {
    long long total = 0;
    for (int index = 0; index < count; index++) {
        struct job job = {add, context, index, 0};
        made_thread made;
        start_thread(&made, run_one, &job);
        join_thread(made);
        total = total + job.answer;
    }
    return total;
}

EXPORTED long long resident_kilobytes(void) {
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS_EX counters;
    if (!K32GetProcessMemoryInfo(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS *)&counters, sizeof(counters))) return -1;
    return (long long)(counters.PrivateUsage / 1024);
#else
    long pages = 0;
    long resident = -1;
    FILE *file = fopen("/proc/self/statm", "r");
    if (!file) return -1;
    if (fscanf(file, "%ld %ld", &pages, &resident) != 2) resident = -1;
    fclose(file);
    return resident * (sysconf(_SC_PAGESIZE) / 1024);
#endif
}
