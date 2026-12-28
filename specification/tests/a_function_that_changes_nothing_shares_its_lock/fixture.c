/* The library tests/a_function_that_changes_nothing_shares_its_lock opens, one source for both systems:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c
   zig cc -shared -O1 -s -o fixture.dll fixture.c */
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

typedef int (*asked)(long long, long long);

struct work {
    asked ask;
    long long thread;
    long long rounds;
    long long answered;
};

/* Each thread asks the Spite function again and again and adds up what it answers. */
static void *ask_often(void *given) {
    struct work *work = given;
    for (long long round = 0; round < work->rounds; round++) work->answered += work->ask(work->thread, round);
    return 0;
}

EXPORTED int ask_on_threads(int threads, int rounds, asked ask) {
    made_thread made[64];
    struct work works[64];
    long long answered = 0;
    for (int thread = 0; thread < threads; thread++) {
        works[thread] = (struct work){ask, thread, rounds, 0};
        start_thread(&made[thread], ask_often, &works[thread]);
    }
    for (int thread = 0; thread < threads; thread++) {
        join_thread(made[thread]);
        answered += works[thread].answered;
    }
    return (int)answered;
}
