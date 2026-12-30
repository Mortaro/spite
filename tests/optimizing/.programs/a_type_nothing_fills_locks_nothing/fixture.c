/* On Linux, the calls of kernel32 this test makes, over pthread, so that the program declares and calls them once. */
#include <pthread.h>
#include <unistd.h>

long CreateThread(void* attributes, long stack, unsigned int (*routine)(void*), void* context, int flags, void* identifier) {
    pthread_t thread;
    if (pthread_create(&thread, 0, (void* (*)(void*))routine, context) != 0) return 0;
    return (long)thread;
}
int WaitForSingleObject(long handle, int milliseconds) { return pthread_join((pthread_t)handle, 0) == 0 ? 0 : -1; }
void Sleep(int milliseconds) { usleep((useconds_t)milliseconds * 1000); }
void ExitProcess(int code) { _exit(code); }
