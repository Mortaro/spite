/* The library tests/a_linux_build_reads_thread_storage_of_a_library_opened_later opens, one source for both systems:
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

#ifdef _WIN32
static __thread int counted;
static __thread int counted_in_place = 100;
#else
static __thread int counted;
static __thread int counted_in_place __attribute__((tls_model("initial-exec"))) = 100;
#endif

/* Counts on the calling thread, in thread-local storage of both models: found through __tls_get_addr and at a fixed
   place beside the thread's block. */
EXPORTED int count_here(void) {
    counted = counted + 1;
    counted_in_place = counted_in_place + 1;
    return counted * 1000 + counted_in_place;
}
