/* On Linux, the call of kernel32 this test makes, so that the program declares and calls it once. */
#include <unistd.h>

int GetCurrentProcessId(void) { return (int)getpid(); }
