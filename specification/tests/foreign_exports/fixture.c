/* The library tests/foreign_exports declares: built with zig cc -shared -Os -s -target x86_64-windows-gnu fixture.c -o fixture.dll */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
/* kernel32's lstrlenA, which the test finds by name among a library's exports. */
int lstrlenA(const char* text) { int count = 0; while (text[count] != '\0') count = count + 1; return count; }
#endif

typedef struct { int x; int y; } Point;
typedef struct { int left; int top; int right; int bottom; } Box;
typedef struct { float x; float y; } Pair;
typedef struct { double x; double y; double z; } Vector;

EXPORTED int point_sum(Point point) { return point.x * 10 + point.y; }
EXPORTED int box_area(Box box) { int area = (box.right - box.left) * (box.bottom - box.top); box.left = 99; return area; }
EXPORTED float pair_total(Pair pair) { return pair.x + pair.y; }
EXPORTED Point point_made(int x, int y) { Point point = { x, y }; return point; }
EXPORTED Box box_made(int size) { Box box = { 1, 2, 1 + size, 2 + size }; return box; }
EXPORTED Vector vector_scaled(Vector vector, double by) { Vector scaled = { vector.x * by, vector.y * by, vector.z * by }; return scaled; }
EXPORTED void point_moved(Point *point, int by) { point->x += by; point->y += by; }
EXPORTED int point_given(Point *point) { return point ? 1 : 0; }

EXPORTED int add_numbers(int first, int second) { return first + second; }
typedef int (*Adding)(int, int);
EXPORTED Adding adding(void) { return add_numbers; }
typedef Point (*PointMaking)(int, int);
EXPORTED PointMaking point_making(void) { return point_made; }
typedef Vector (*VectorScaling)(Vector, double);
EXPORTED VectorScaling vector_scaling(void) { return vector_scaled; }
EXPORTED void *nothing_handed(void) { return 0; }
