/* The library tests/foreign_structs_of_every_size declares:
   zig cc -shared -Os -s -target x86_64-windows-gnu fixture.c -o fixture.dll
   zig cc -shared -fPIC -Os -s -nostdlib -target x86_64-linux-gnu fixture.c -o fixture.so */
#ifdef _WIN32
#define EXPORTED __declspec(dllexport)
#else
#define EXPORTED
#endif

typedef struct { unsigned char a; } Byte1;
typedef struct { short a; short b; short c; } Shorts6;
typedef struct { int a; int b; } Whole8;
typedef struct { short a; short b; short c; short d; short e; } Shorts10;
typedef struct { int a; int b; int c; } Whole12;
typedef struct { long long a; long long b; } Whole16;
typedef struct { long long a; long long b; long long c; } Whole24;
typedef struct { long long a; long long b; long long c; long long d; long long e; } Whole40;
typedef struct { float a; } Floats4;
typedef struct { float a; float b; } Floats8;
typedef struct { float a; float b; float c; } Floats12;
typedef struct { float a; float b; float c; float d; } Floats16;
typedef struct { double a; } Doubles8;
typedef struct { double a; double b; } Doubles16;
typedef struct { double a; double b; double c; } Doubles24;
typedef struct { double a; double b; double c; double d; double e; } Doubles40;
typedef struct { float a; int b; } Mixed8;
typedef struct { float a; float b; int c; } DecimalsFirst12;
typedef struct { int a; int b; float c; } WholesFirst12;
typedef struct { double a; long long b; } DecimalFirst16;
typedef struct { long long a; double b; } WholeFirst16;
typedef struct { double a; int b; float c; long long d; } Mixed24;
typedef struct { long long a; double b; int c; float d; double e; long long f; } Mixed40;

/* Each field answered is ten times the one given, and the three numbers around the struct. */
EXPORTED Byte1 byte_1_turned(int before, Byte1 given, double beside, int after) { int around = before + (int)beside + after; Byte1 made = { (unsigned char)(given.a * 10 + around) }; return made; }
EXPORTED Shorts6 shorts_6_turned(int before, Shorts6 given, double beside, int after) { int around = before + (int)beside + after; Shorts6 made = { (short)(given.a * 10 + around), (short)(given.b * 10 + around), (short)(given.c * 10 + around) }; return made; }
EXPORTED Whole8 whole_8_turned(int before, Whole8 given, double beside, int after) { int around = before + (int)beside + after; Whole8 made = { (int)(given.a * 10 + around), (int)(given.b * 10 + around) }; return made; }
EXPORTED Shorts10 shorts_10_turned(int before, Shorts10 given, double beside, int after) { int around = before + (int)beside + after; Shorts10 made = { (short)(given.a * 10 + around), (short)(given.b * 10 + around), (short)(given.c * 10 + around), (short)(given.d * 10 + around), (short)(given.e * 10 + around) }; return made; }
EXPORTED Whole12 whole_12_turned(int before, Whole12 given, double beside, int after) { int around = before + (int)beside + after; Whole12 made = { (int)(given.a * 10 + around), (int)(given.b * 10 + around), (int)(given.c * 10 + around) }; return made; }
EXPORTED Whole16 whole_16_turned(int before, Whole16 given, double beside, int after) { int around = before + (int)beside + after; Whole16 made = { (long long)(given.a * 10 + around), (long long)(given.b * 10 + around) }; return made; }
EXPORTED Whole24 whole_24_turned(int before, Whole24 given, double beside, int after) { int around = before + (int)beside + after; Whole24 made = { (long long)(given.a * 10 + around), (long long)(given.b * 10 + around), (long long)(given.c * 10 + around) }; return made; }
EXPORTED Whole40 whole_40_turned(int before, Whole40 given, double beside, int after) { int around = before + (int)beside + after; Whole40 made = { (long long)(given.a * 10 + around), (long long)(given.b * 10 + around), (long long)(given.c * 10 + around), (long long)(given.d * 10 + around), (long long)(given.e * 10 + around) }; return made; }
EXPORTED Floats4 floats_4_turned(int before, Floats4 given, double beside, int after) { int around = before + (int)beside + after; Floats4 made = { (float)(given.a * 10 + around) }; return made; }
EXPORTED Floats8 floats_8_turned(int before, Floats8 given, double beside, int after) { int around = before + (int)beside + after; Floats8 made = { (float)(given.a * 10 + around), (float)(given.b * 10 + around) }; return made; }
EXPORTED Floats12 floats_12_turned(int before, Floats12 given, double beside, int after) { int around = before + (int)beside + after; Floats12 made = { (float)(given.a * 10 + around), (float)(given.b * 10 + around), (float)(given.c * 10 + around) }; return made; }
EXPORTED Floats16 floats_16_turned(int before, Floats16 given, double beside, int after) { int around = before + (int)beside + after; Floats16 made = { (float)(given.a * 10 + around), (float)(given.b * 10 + around), (float)(given.c * 10 + around), (float)(given.d * 10 + around) }; return made; }
EXPORTED Doubles8 doubles_8_turned(int before, Doubles8 given, double beside, int after) { int around = before + (int)beside + after; Doubles8 made = { (double)(given.a * 10 + around) }; return made; }
EXPORTED Doubles16 doubles_16_turned(int before, Doubles16 given, double beside, int after) { int around = before + (int)beside + after; Doubles16 made = { (double)(given.a * 10 + around), (double)(given.b * 10 + around) }; return made; }
EXPORTED Doubles24 doubles_24_turned(int before, Doubles24 given, double beside, int after) { int around = before + (int)beside + after; Doubles24 made = { (double)(given.a * 10 + around), (double)(given.b * 10 + around), (double)(given.c * 10 + around) }; return made; }
EXPORTED Doubles40 doubles_40_turned(int before, Doubles40 given, double beside, int after) { int around = before + (int)beside + after; Doubles40 made = { (double)(given.a * 10 + around), (double)(given.b * 10 + around), (double)(given.c * 10 + around), (double)(given.d * 10 + around), (double)(given.e * 10 + around) }; return made; }
EXPORTED Mixed8 mixed_8_turned(int before, Mixed8 given, double beside, int after) { int around = before + (int)beside + after; Mixed8 made = { (float)(given.a * 10 + around), (int)(given.b * 10 + around) }; return made; }
EXPORTED DecimalsFirst12 decimals_first_12_turned(int before, DecimalsFirst12 given, double beside, int after) { int around = before + (int)beside + after; DecimalsFirst12 made = { (float)(given.a * 10 + around), (float)(given.b * 10 + around), (int)(given.c * 10 + around) }; return made; }
EXPORTED WholesFirst12 wholes_first_12_turned(int before, WholesFirst12 given, double beside, int after) { int around = before + (int)beside + after; WholesFirst12 made = { (int)(given.a * 10 + around), (int)(given.b * 10 + around), (float)(given.c * 10 + around) }; return made; }
EXPORTED DecimalFirst16 decimal_first_16_turned(int before, DecimalFirst16 given, double beside, int after) { int around = before + (int)beside + after; DecimalFirst16 made = { (double)(given.a * 10 + around), (long long)(given.b * 10 + around) }; return made; }
EXPORTED WholeFirst16 whole_first_16_turned(int before, WholeFirst16 given, double beside, int after) { int around = before + (int)beside + after; WholeFirst16 made = { (long long)(given.a * 10 + around), (double)(given.b * 10 + around) }; return made; }
EXPORTED Mixed24 mixed_24_turned(int before, Mixed24 given, double beside, int after) { int around = before + (int)beside + after; Mixed24 made = { (double)(given.a * 10 + around), (int)(given.b * 10 + around), (float)(given.c * 10 + around), (long long)(given.d * 10 + around) }; return made; }
EXPORTED Mixed40 mixed_40_turned(int before, Mixed40 given, double beside, int after) { int around = before + (int)beside + after; Mixed40 made = { (long long)(given.a * 10 + around), (double)(given.b * 10 + around), (int)(given.c * 10 + around), (float)(given.d * 10 + around), (double)(given.e * 10 + around), (long long)(given.f * 10 + around) }; return made; }

/* The registers run out. */
EXPORTED long long one_register_left(int a, int b, int c, int d, int e, Whole16 given, int f, int g) { return a + b * 2 + c * 3 + d * 4 + e * 5 + given.a * 100 + given.b * 10000 + f * 1000000 + g * 10000000; }
EXPORTED double one_decimal_register_left(double a, double b, double c, double d, double e, double f, double g, Doubles16 given, double h, double i) { return a + b * 2 + c * 3 + d * 4 + e * 5 + f * 6 + g * 7 + given.a * 1000 + given.b * 100000 + h * 10000000 + i * 100000000; }
EXPORTED double no_decimal_register_left(double a, double b, double c, double d, double e, double f, double g, double h, DecimalFirst16 given, long long i) { return a + b + c + d + e + f + g + h + given.a * 100 + given.b * 10000 + i * 1000000; }
EXPORTED Whole24 the_answer_takes_a_register(int a, int b, int c, int d, Whole16 given, int e, Whole8 last) { Whole24 made = { a + b * 10 + c * 100 + d * 1000, given.a + given.b * 10, e + last.a * 10 + last.b * 100 }; return made; }
EXPORTED long long large_beside_small(Whole40 large, int a, Floats12 small, Mixed24 middle, int b) { return large.a + large.b * 10 + large.c * 100 + large.d * 1000 + large.e * 10000 + a * 100000 + (long long)(small.a + small.b + small.c) * 1000000 + (long long)(middle.a + middle.b + middle.c + middle.d) * 100000000 + b * 10000000000LL; }
