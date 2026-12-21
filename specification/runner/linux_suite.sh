#!/bin/bash
# linux_suite.sh [runner settings]: on Windows, from specification/, builds the tests for Linux (runner.exe --linux, with the
# settings given, such as --tests=tests/a*), copies what was built to the Linux machine SPITE_LINUX_HOST over ssh, runs
# them there with run_on_linux.sh and prints its lines. Exits 1 when a test fails on either side. The folder on the
# Linux machine is SPITE_LINUX_FOLDER (default spite/linux_suite, under the ssh user's home), made fresh each run.
# ../README.md#the-suite-on-linux
host=${SPITE_LINUX_HOST:?name the Linux machine ssh reaches in SPITE_LINUX_HOST}
folder=${SPITE_LINUX_FOLDER:-spite/linux_suite}
case "$folder" in
  ""|/*|.|*..*|*" "*) echo "SPITE_LINUX_FOLDER must be a folder under the home folder, not '$folder'"; exit 1 ;;
esac
rm -rf -- .linux_suite
[ -e .linux_suite ] && { echo "the last .linux_suite could not be removed"; exit 1; }
runner/.spite/build/runner.exe --linux "$@"
built=$?
[ -d .linux_suite/tests ] || { echo "nothing was built for Linux"; exit 1; }
cp runner/run_on_linux.sh .linux_suite/
# A copy made on Windows carries no mode: each built program (a file with no ending under .spite/build) is made
# executable on the Linux side, as a build on Linux makes it (mortaro/spite#887).
executable_bits="find tests -path '*/.spite/build/*' -type f ! -name '*.*' -exec chmod +x {} +"
tar czf - -C .linux_suite . | ssh "$host" "rm -rf -- \"\${HOME:?}/$folder\" && mkdir -p \"\$HOME/$folder\" && cd \"\$HOME/$folder\" && tar xzf - && $executable_bits && sh run_on_linux.sh ."
ran=$?
[ "$built" = 0 ] && [ "$ran" = 0 ]
