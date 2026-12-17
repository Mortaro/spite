/* The shared object tests/a_linux_build_stays_flat_when_c_starts_threads_that_call_back opens through the system's
   dynamic linker, since it needs the C library:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c */
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>

typedef long (*adding)(long, void *);

struct job {
    adding add;
    void *context;
    long amount;
    long answer;
};

static void *run_one(void *given) {
    struct job *job = given;
    job->answer = job->add(job->amount, job->context);
    return 0;
}

/* Starts one thread for each amount, one after another, and each calls the Spite function once before it ends. */
long add_on_new_threads(int count, adding add, void *context) {
    long total = 0;
    for (int index = 0; index < count; index++) {
        struct job job = {add, context, index, 0};
        pthread_t made;
        pthread_create(&made, 0, run_one, &job);
        pthread_join(made, 0);
        total = total + job.answer;
    }
    return total;
}

long resident_kilobytes(void) {
    long pages = 0;
    long resident = -1;
    FILE *file = fopen("/proc/self/statm", "r");
    if (!file) return -1;
    if (fscanf(file, "%ld %ld", &pages, &resident) != 2) resident = -1;
    fclose(file);
    return resident * (sysconf(_SC_PAGESIZE) / 1024);
}
