/* The library tests/a_function_is_handed_to_c_from_two_threads_at_once opens, one source for both systems:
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

/* The same with user data first, as XAudio2 passes it. */
typedef struct { int calls; void (*report)(void* context, int value); void* context; } ReportJob;
static void *report_main(void *argument) {
    ReportJob* job = (ReportJob*)argument;
    for (int call = 0; call < job->calls; call = call + 1) job->report(job->context, 1);
    return 0;
}
EXPORTED void report_from_threads(int threads, int calls, void (*report)(void*, int), void* context) {
    made_thread made[16];
    ReportJob job = { calls, report, context };
    for (int index = 0; index < threads; index = index + 1) start_thread(&made[index], report_main, &job);
    for (int index = 0; index < threads; index = index + 1) join_thread(made[index]);
}
