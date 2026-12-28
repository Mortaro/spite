/* The library tests/a_library_opened_twice_is_one_library opens: it counts its calls in a variable of its own.
   fixture is loaded by Spite's own loader on Linux, linked by the system's linker, since it asks the C library:
   zig cc -target x86_64-windows-gnu -shared -O1 -o fixture.dll fixture.c
   zig cc -target x86_64-windows-gnu -shared -O1 -o linked.dll fixture.c
   zig cc -target x86_64-linux-none -shared -fPIC -nostdlib -ffreestanding -fno-builtin -O1 -o fixture.so fixture.c
   gcc -shared -fPIC -O1 -DLINKED -o linked.so fixture.c */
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
