/* On Linux, the calls of kernel32 this test makes, so that the program declares and calls them once. */
#include <time.h>
#include <unistd.h>

long long GetTickCount64(void) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (long long)now.tv_sec * 1000 + now.tv_nsec / 1000000;
}
int GetCurrentProcessId(void) { return (int)getpid(); }
