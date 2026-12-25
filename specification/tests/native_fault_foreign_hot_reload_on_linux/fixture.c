/* The shared object tests/native_fault_foreign_hot_reload_on_linux loads, written with no C library:
   gcc -shared -fPIC -nostdlib -O1 -s -o fixture.so fixture.c */
#include <stdint.h>

int add_numbers(int left, int right) { return left + right; }
int read_integer_at(int64_t address) { return *(volatile int*)(intptr_t)address; }
