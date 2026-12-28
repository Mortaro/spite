/* The library tests/a_foreign_struct_crosses_in_a_function_that_waits declares:
   zig cc -shared -Os -s -target x86_64-windows-gnu fixture.c -o fixture.dll
   zig cc -shared -fPIC -Os -s -nostdlib -target x86_64-linux-gnu fixture.c -o fixture.so */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

typedef struct { double x; double y; double z; } Vector;
typedef struct { double weight; long long count; } Freight;

EXPORTED Vector vector_scaled(Vector vector, double by) { Vector scaled = { vector.x * by, vector.y * by, vector.z * by }; return scaled; }
EXPORTED Freight freight_added(Freight freight, long long more) { Freight added = { freight.weight * 2, freight.count + more }; return added; }
EXPORTED void vector_raised(Vector *vector, double by) { vector->x += by; vector->y += by; vector->z += by; }
