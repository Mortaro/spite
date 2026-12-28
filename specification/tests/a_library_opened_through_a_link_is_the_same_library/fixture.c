/* The library tests/a_library_opened_through_a_link_is_the_same_library opens: the same source as that of
   tests/a_library_opened_twice_is_one_library.
   zig cc -target x86_64-linux-none -shared -fPIC -nostdlib -ffreestanding -fno-builtin -O1 -o fixture.so fixture.c */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif
#ifdef LINKED
#include <unistd.h>
EXPORTED int asked(void) { return (int)getpid() > 0; }
#endif

static int count = 0;

EXPORTED int counted(void) {
    count = count + 1;
    return count;
}
