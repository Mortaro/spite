/* On Linux, the call of kernel32 this test makes, over a call of the C library, so that the program declares and calls
   it once. Like the Windows one it needs far more of the stack than the program's own calls, so the stack ends in it. */
#include <string.h>
#include <unistd.h>

int GetFileAttributesA(const char* path) {
    volatile char room[65536];
    for (int index = 0; index < 65536; index = index + 512) room[index] = 0;
    return access(path, F_OK) == 0 ? room[0] : -1;
}
