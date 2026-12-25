/* The shared object tests/a_function_that_changes_nothing_shares_its_lock opens through the system's dynamic
   linker, since it needs the C library:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c */
#include <pthread.h>

typedef int (*asked)(long, long);

struct work {
    asked ask;
    long thread;
    long rounds;
    long answered;
};

/* Each thread asks the Spite function again and again and adds up what it answers. */
static void *ask_often(void *given) {
    struct work *work = given;
    for (long round = 0; round < work->rounds; round++) work->answered += work->ask(work->thread, round);
    return 0;
}

int ask_on_threads(int threads, int rounds, asked ask) {
    pthread_t made[64];
    struct work works[64];
    long answered = 0;
    for (int thread = 0; thread < threads; thread++) {
        works[thread] = (struct work){ask, thread, rounds, 0};
        pthread_create(&made[thread], 0, ask_often, &works[thread]);
    }
    for (int thread = 0; thread < threads; thread++) {
        pthread_join(made[thread], 0);
        answered += works[thread].answered;
    }
    return (int)answered;
}
