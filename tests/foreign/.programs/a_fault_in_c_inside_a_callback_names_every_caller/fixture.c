/* The foreign library of tests/a_report_goes_on_past_c_without_frame_pointers and tests/a_fault_in_c_inside_a_callback_names_every_caller. It keeps no frame pointers: rbp holds a number of its
   own while it calls the program back, as in a C library built that way.
   gcc -shared -fPIC -O2 -fomit-frame-pointer -s -o fixture.so fixture.c
   x86_64-w64-mingw32-gcc -shared -O2 -fomit-frame-pointer -s -o fixture.dll fixture.c */
long long call_back(long long (*callback)(long long), long long value) {
    register long long own asm("rbp") = value * 2 + 1;
    __asm__ volatile("" : "+r"(own));
    long long answer = callback(value);
    __asm__ volatile("" : "+r"(own));
    return answer + own - own;
}

long long *volatile nowhere = 0;

/* Writes through a null pointer, with rbp as a number of its own too. */
long long write_nowhere(long long value) {
    register long long own asm("rbp") = value * 2 + 1;
    __asm__ volatile("" : "+r"(own));
    *nowhere = own;
    return value;
}
