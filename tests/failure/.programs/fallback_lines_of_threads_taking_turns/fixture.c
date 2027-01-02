/* On Linux, the calls of kernel32 this test makes, over pthread, so that the program declares and calls them once.
   A handle is a thread or an event that lets one waiting thread through each time it is set. */
#include <pthread.h>
#include <stdlib.h>

typedef struct {
    int is_an_event;
    pthread_t thread;
    pthread_mutex_t lock;
    pthread_cond_t changed;
    int is_set;
} handle;

long CreateThread(void* attributes, long stack, unsigned int (*routine)(void*), void* context, int flags, void* identifier) {
    handle* made = calloc(1, sizeof(handle));
    if (pthread_create(&made->thread, 0, (void* (*)(void*))routine, context) != 0) return 0;
    return (long)made;
}

long CreateEventA(void* attributes, int manual, int initial, void* name) {
    handle* made = calloc(1, sizeof(handle));
    made->is_an_event = 1;
    made->is_set = initial;
    pthread_mutex_init(&made->lock, 0);
    pthread_cond_init(&made->changed, 0);
    return (long)made;
}

int SetEvent(long event) {
    handle* set = (handle*)event;
    pthread_mutex_lock(&set->lock);
    set->is_set = 1;
    pthread_cond_signal(&set->changed);
    pthread_mutex_unlock(&set->lock);
    return 1;
}

int WaitForSingleObject(long waited, int milliseconds) {
    handle* on = (handle*)waited;
    if (!on->is_an_event) return pthread_join(on->thread, 0) == 0 ? 0 : -1;
    pthread_mutex_lock(&on->lock);
    while (!on->is_set) pthread_cond_wait(&on->changed, &on->lock);
    on->is_set = 0;
    pthread_mutex_unlock(&on->lock);
    return 0;
}
