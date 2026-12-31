/* The shared object tests/an_overflow_in_a_library_without_the_c_library_is_reported calls. It needs no C library, so
   Spite opens it itself. Each call takes 2 MiB of the stack and touches the oldest end first, so the stack pointer is
   far past the stack's end by then:
   gcc -shared -fPIC -O1 -nostdlib -s -o fixture.so fixture.c */

int call_itself(int depth) {
    volatile char room[2097152];
    int index = sizeof(room);
    while (index > 0) {
        index = index - 4096;
        room[index + depth % 2] = 0;
    }
    if (depth < 0) return room[0];
    return call_itself(depth + 1) + room[0];
}
