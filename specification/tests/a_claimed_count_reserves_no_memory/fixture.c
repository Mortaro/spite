/* On Linux, the calls of kernel32 this test makes, read from /proc, so that the program declares and calls them once.
   The counters are PROCESS_MEMORY_COUNTERS_EX as eight byte words. */
#include <stdio.h>
#include <string.h>

static long long bytes_of(const char* path, const char* name) {
    FILE* file = fopen(path, "r");
    char line[256];
    long long found = 0;
    size_t length = strlen(name);
    if (file == 0) return 0;
    while (fgets(line, sizeof line, file) != 0) {
        if (strncmp(line, name, length) == 0) sscanf(line + length, "%lld", &found);
    }
    fclose(file);
    return found * 1024;
}

long long GetCurrentProcess(void) { return -1; }

int K32GetProcessMemoryInfo(long long process, long long* counters, int size) {
    counters[7] = bytes_of("/proc/self/status", "RssAnon:") + bytes_of("/proc/self/status", "VmSwap:");
    if (size >= 72) counters[8] = bytes_of("/proc/self/status", "VmPeak:");
    return 1;
}
