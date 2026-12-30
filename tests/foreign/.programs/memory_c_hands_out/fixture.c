/* The library tests/memory_c_hands_out declares: built with zig cc -shared -Os -s -target x86_64-windows-gnu fixture.c -o fixture.dll */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

static unsigned char block[64];

EXPORTED int map_block(unsigned long long size, void **data) { if (size > sizeof(block)) { *data = 0; return -1; } *data = block; return 0; }
EXPORTED int block_sum(int count) { int sum = 0; for (int index = 0; index < count; index++) sum += block[index]; return sum; }
EXPORTED void *block_address(void) { return block; }
EXPORTED void *no_block(void) { return 0; }
