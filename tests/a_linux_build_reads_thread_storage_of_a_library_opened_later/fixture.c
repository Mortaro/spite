/* The shared object tests/a_linux_build_reads_thread_storage_of_a_library_opened_later opens through the system's
   dynamic linker, since it needs the C library:
   gcc -shared -fPIC -O1 -o fixture.so fixture.c */

static __thread int counted;
static __thread int counted_in_place __attribute__((tls_model("initial-exec"))) = 100;

/* Counts on the calling thread, in thread-local storage of both models: found through __tls_get_addr and at a fixed
   place beside the thread's block. */
int count_here(void) {
    counted = counted + 1;
    counted_in_place = counted_in_place + 1;
    return counted * 1000 + counted_in_place;
}
