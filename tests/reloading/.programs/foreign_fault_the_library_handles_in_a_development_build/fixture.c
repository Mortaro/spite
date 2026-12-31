/* The foreign library tests/foreign_fault_the_library_handles_in_a_development_build calls: it catches its own fault. On Linux it does so with a
   signal handler of its own, and puts back the one it found.
   The shared object: gcc -shared -fPIC -O1 -s -o fixture.so fixture.c */
#include <stdint.h>
#ifdef _WIN32
#include <windows.h>

__declspec(dllexport) int read_or_answer(int64_t address) {
    __try {
        return *(volatile int*)(intptr_t)address;
    } __except (GetExceptionCode() == EXCEPTION_ACCESS_VIOLATION ? EXCEPTION_EXECUTE_HANDLER : EXCEPTION_CONTINUE_SEARCH) {
        return -1;
    }
}
#else
#include <setjmp.h>
#include <signal.h>

static sigjmp_buf before_the_read;

static void go_back(int number) { siglongjmp(before_the_read, number); }

int read_or_answer(int64_t address) {
    struct sigaction own = {0};
    struct sigaction found;
    volatile int answer = -1;
    own.sa_handler = go_back;
    own.sa_flags = SA_ONSTACK;
    sigaction(SIGSEGV, &own, &found);
    if (sigsetjmp(before_the_read, 1) == 0) answer = *(volatile int*)(intptr_t)address;
    sigaction(SIGSEGV, &found, 0);
    return answer;
}
#endif
