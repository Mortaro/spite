/* The shared object tests/repl_line_keeps_the_names_of_foreign_calls_on_linux loads, written with no C library:
   gcc -shared -fPIC -nostdlib -O1 -s -o fixture.so fixture.c */
#include <stdint.h>

int add_numbers(int left, int right) { return left + right; }
int read_integer_at(int64_t address) { return *(volatile int*)(intptr_t)address; }
