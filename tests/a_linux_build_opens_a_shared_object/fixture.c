/* The shared object tests/a_linux_build_opens_a_shared_object loads with Spite's own loader, written with no C library:
   zig cc -target x86_64-linux-none -shared -fPIC -nostdlib -ffreestanding -fno-builtin -O1 -o fixture.so fixture.c */
int added(int first, int second) { return first + second; }
int subtracted(int first, int second) { return first - second; }

/* A table of exported functions: whole-address relocations naming a symbol. */
static int (*operations[])(int, int) = { added, subtracted };
int operated(int which, int first, int second) { return operations[which](first, second); }

/* A call to an exported function goes through the procedure table. */
int doubled_sum(int first, int second) { return added(first, second) * 2; }

/* An exported global is reached through the global table. */
int counted = 40;
int bumped(void) { counted = counted + 1; return counted; }

/* Two numbers past the six argument registers travel on the stack. */
long long weighted(long long a, long long b, long long c, long long d, long long e, long long f, long long g, long long h) {
    return a + 2 * b + 3 * c + 4 * d + 5 * e + 6 * f + 7 * g + 8 * h;
}

double scaled(double value, int times) { return value * times; }

int text_length(const char *text) {
    int length = 0;
    while (text[length]) length = length + 1;
    return length;
}

/* Calls back into Spite, as qsort calls its comparison. */
int sum_mapped(int count, int (*each)(int value)) {
    int total = 0;
    for (int value = 1; value <= count; value = value + 1) total = total + each(value);
    return total;
}
