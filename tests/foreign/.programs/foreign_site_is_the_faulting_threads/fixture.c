/* The foreign library tests/foreign_site_is_the_faulting_threads calls: a thread of its own blocks in a call. */
#ifdef _WIN32
#include <windows.h>
#define EXPORTED __declspec(dllexport)
#else
#include <pthread.h>
#include <unistd.h>
#define EXPORTED
#define WINAPI
#define INFINITE -1
#define TRUE 1
typedef unsigned int DWORD;
typedef void* LPVOID;
typedef pthread_t HANDLE;
typedef DWORD (*ThreadBody)(LPVOID);
static HANDLE CreateThread(void* security, int stack, ThreadBody body, LPVOID argument, int flags, void* identifier) {
    HANDLE thread;
    pthread_create(&thread, 0, (void* (*)(void*))body, argument);
    return thread;
}
#define CloseHandle(thread) pthread_detach(thread)
#define Sleep(milliseconds) ((milliseconds) == INFINITE ? pause() : usleep((milliseconds) * 1000))
#endif

static DWORD WINAPI later_main(LPVOID argument) {
    Sleep(50);
    ((void (*)(void))argument)();
    return 0;
}

EXPORTED void start_later(void (*callback)(void)) {
    HANDLE thread = CreateThread(0, 0, later_main, (LPVOID)callback, 0, 0);
    CloseHandle(thread);
}

EXPORTED void block_forever(void) {
    Sleep(INFINITE);
}
