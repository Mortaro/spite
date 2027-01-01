/* The foreign library of tests/a_fault_in_the_allocator_names_who_asked_for_memory. It takes the last page of the 64 KiB chunk a
   block lies in away, so the program's own allocator faults when it carves its blocks that far.
   gcc -O1 -shared -fPIC -s -o fixture.so fixture.c */
#include <stdint.h>
#include <sys/mman.h>

void take_the_last_page_of_its_chunk(const char *block) {
    mprotect((void *)(((uintptr_t)block / 65536 + 1) * 65536 - 4096), 4096, PROT_NONE);
}
