/* The foreign library tests/an_overflow_in_c_on_a_thread_c_made_is_reported calls: it calls the program on a thread of
   its own with 1 MiB of stack, and the program calls the function that fills it:
   x86_64-w64-mingw32-gcc -shared -O1 -s -mno-stack-arg-probe -static-libgcc -o fixture.dll fixture.c
   gcc -shared -fPIC -O1 -s -o fixture.so fixture.c */
#define STACK_SIZE 1048576
#ifdef _WIN32
#include <windows.h>
#define EXPORTED __declspec(dllexport)

EXPORTED void run_on_a_new_thread(void (*callback)(void)) {
    LPTHREAD_START_ROUTINE body = (LPTHREAD_START_ROUTINE)callback;
    HANDLE made = CreateThread(0, STACK_SIZE, body, 0, STACK_SIZE_PARAM_IS_A_RESERVATION, 0);
    WaitForSingleObject(made, INFINITE);
}
#else
#include <pthread.h>
#define EXPORTED

EXPORTED void run_on_a_new_thread(void (*callback)(void)) {
    pthread_attr_t wanted;
    pthread_attr_init(&wanted);
    pthread_attr_setstacksize(&wanted, STACK_SIZE);
    pthread_t made;
    pthread_create(&made, &wanted, (void* (*)(void*))callback, 0);
    pthread_join(made, 0);
}
#endif

EXPORTED int call_itself(int depth) {
    volatile char room[32768];
    int index = sizeof(room);
    while (index > 0) {
        index = index - 4096;
        room[index + depth % 2] = 0;
    }
    if (depth < 0) return room[0];
    return call_itself(depth + 1) + room[0];
}
