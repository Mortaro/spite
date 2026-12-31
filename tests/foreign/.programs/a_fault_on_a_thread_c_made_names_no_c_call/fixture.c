/* The foreign library of tests/a_fault_on_a_thread_c_made_names_no_c_call. It needs the C library on Linux:
   x86_64-w64-mingw32-gcc -shared -O1 -s -nostdlib -Wl,--entry,_DllMainCRTStartup -o fixture.dll fixture.c -lkernel32
   gcc -shared -fPIC -O1 -s -o fixture.so fixture.c -lpthread */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#define IMPORTED __declspec(dllimport)

IMPORTED void Sleep(unsigned long milliseconds);
IMPORTED void *CreateThread(void *security, unsigned long long stack, unsigned long (*runs)(void *), void *given,
    unsigned long flags, unsigned long *number);

/* Writes through a null pointer on a thread of its own, which never calls Spite. */
static unsigned long fault(void *unused) {
    volatile int *nowhere = 0;
    Sleep(200);
    *nowhere = 1;
    return 0;
}

EXPORTED void start_later(void) { CreateThread(0, 0, fault, 0, 0, 0); }

EXPORTED void block_forever(void) { Sleep(60000); }

/* The library links no C library, so it starts itself. */
int _DllMainCRTStartup(void *module, unsigned long reason, void *reserved) { return 1; }
#else
#include <pthread.h>
#include <unistd.h>

/* Writes through a null pointer on a thread of its own, which never calls Spite. */
static void *fault(void *unused) {
    volatile int *nowhere = 0;
    usleep(200000);
    *nowhere = 1;
    return unused;
}

void start_later(void) {
    pthread_t made;
    pthread_create(&made, 0, fault, 0);
}

void block_forever(void) { sleep(60); }
#endif
