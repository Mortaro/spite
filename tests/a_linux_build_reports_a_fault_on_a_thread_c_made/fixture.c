/* The shared object tests/a_linux_build_reports_a_fault_on_a_thread_c_made opens through the system's dynamic linker,
   since it needs the C library:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c */
#include <pthread.h>

/* Writes through a null pointer on a thread of its own, which never calls Spite. */
static void *fault(void *unused) {
    volatile int *nowhere = 0;
    *nowhere = 1;
    return unused;
}

void fault_on_a_new_thread(void) {
    pthread_t made;
    pthread_create(&made, 0, fault, 0);
    pthread_join(made, 0);
}
