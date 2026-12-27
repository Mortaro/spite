/* The library tests/foreign_unlisted_number declares: built with zig cc -shared -target x86_64-windows-gnu fixture.c -o fixture.dll */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

typedef struct { int x; int y; } Point;

EXPORTED int AddNumbers(int left, int right) { return left + right; }
EXPORTED int GetCursorPos(Point* point) { point->x = 3; point->y = 4; return 1; }
EXPORTED int TextLengthA(const char* text) { int count = 0; while (text[count] != '\0') count = count + 1; return count; }
EXPORTED int TextLengthW(const unsigned short* text) { return -1; }
EXPORTED int ShowCursor(int show) { if (show) return 1; return 0; }
EXPORTED int CurrentFormat(void) { return 37; }
EXPORTED int UnknownFormat(void) { return 12; }
EXPORTED int FormatSize(int format) { if (format == 37) return 4; return 0; }
EXPORTED double HalfOf(int value) { return value / 2.0; }
static int forgotten = 0;
EXPORTED void Forget(void) { forgotten = forgotten + 1; }
EXPORTED int ForgottenCount(void) { return forgotten; }
