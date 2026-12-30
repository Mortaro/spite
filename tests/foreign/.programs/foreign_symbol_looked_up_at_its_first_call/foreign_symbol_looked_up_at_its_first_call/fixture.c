/* The library tests/foreign_symbol_looked_up_at_its_first_call calls: it exports touch and nothing else. */
#include <stdio.h>
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

EXPORTED int touch(void) {
    FILE* written = fopen(".spite/foreign_symbol_looked_up_touched.txt", "w");
    if (written == 0) { return 1; }
    fputs("touched", written);
    fclose(written);
    return 0;
}
