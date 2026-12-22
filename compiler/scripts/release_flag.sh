#!/bin/bash
# scripts/release_flag.sh <compiler>: prints --release when the compiler takes it, and nothing for a compiler from
# before it (mortaro/spite#729). A build without --release is the development build; before #729 a plain build was
# already the optimised one, so a script asking for the optimised build adds what this prints:
#     (cd compiler && "$compiler" $(bash ../scripts/release_flag.sh "$compiler") --build ...)
# It checks a one-line program with the flag: an older compiler refuses the flag it does not know.
set -u
compiler=${1:?usage: release_flag.sh <compiler>}
# the probe runs in its own folder, so a relative path is read from here
case $compiler in
    /*|?:*) ;;
    *) compiler="$PWD/$compiler" ;;
esac
probe=$(mktemp -d "${TMPDIR:-/tmp}/release_flag.XXXXXX")
mkdir -p "$probe/release_probe"
printf 'func ReleaseProbe() {\n}\n' > "$probe/release_probe/release_probe.spite"
if (cd "$probe/release_probe" && "$compiler" --release --validate-unreached > /dev/null 2>&1); then
    echo --release
fi
rm -rf "${probe:?}"
