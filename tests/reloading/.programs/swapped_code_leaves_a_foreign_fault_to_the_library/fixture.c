/* The foreign library tests/swapped_code_leaves_a_foreign_fault_to_the_library calls: it reads where nothing is and leaves
   the fault to the program. The shared object: gcc -shared -fPIC -O1 -s -o fixture.so fixture.c */
#include <stdint.h>
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

EXPORTED int read_integer_at(int64_t address) {
    return *(volatile int*)(intptr_t)address;
}
