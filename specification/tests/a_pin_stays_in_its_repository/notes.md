# What a compiler without these checks does

Measured on Windows with the compiler of a4c35729, by running this test with it:

| Case | Its answer |
|---|---|
| `..` in the middle | builds: it reads a folder that isn't under the pinned commit |
| `..` at the end, `kit/../..` | tries to load the folder above the commit, and fails only because of a name in it |
| `..` far outside | reads the class outside the program's folder, then crashes while building it |
| a plain `load` that leaves the copy | builds, with the files outside open to the pinned package |
| a plain `preload` that leaves the copy | fails, saying the file doesn't exist |
| the cases with a symbolic link | fail or pass as if the link were a file, since git writes it as a text file on a Windows without the right to make links |

Where git writes real links, as on Linux, the link cases are expected to follow the link out. That hasn't been run.
