#!/bin/bash
# Installs the Spite compiler of the latest release as `spite`, and `spite-update`, which fetches a newer one.
set -e
tools=${SPITE_TOOLS:-/usr/local/bin}
cat > "$tools/spite-update" <<'UPDATE'
#!/bin/bash
# Fetches the compiler of the latest release from GitHub, if it isn't here yet.
set -e
tools=${SPITE_TOOLS:-/usr/local/bin}; home=${SPITE_HOME:-/opt/spite}
from=https://github.com/Mortaro/spite/releases/latest/download
mkdir -p "$home"; new=$(mktemp -d "$home/new.XXXXXX"); trap 'rm -rf "${new:?}"' EXIT; cd "$new"
curl -fsSL --retry 3 -m 60 -O $from/sha256.txt
grep -E '  spite_linux(_functions)?\.tar\.gz$' sha256.txt > wanted.txt
if cmp -s wanted.txt "$home/installed.txt"; then echo "the latest release is installed already"; exit 0; fi
curl -fsSL --retry 3 -m 300 -O $from/spite_linux.tar.gz -O $from/spite_linux_functions.tar.gz
sha256sum -c --quiet wanted.txt
tar -xzf spite_linux.tar.gz spite; tar -xzf spite_linux_functions.tar.gz spite.functions; chmod 755 spite
mv -f spite spite.functions "$home/"; mv -f wanted.txt "$home/installed.txt"
ln -sf "$home/spite" "$tools/spite"
echo "installed the compiler of $(curl -fsSL -m 30 -o /dev/null -w '%{url_effective}' https://github.com/Mortaro/spite/releases/latest | sed 's|.*/||')"
UPDATE
chmod 755 "$tools/spite-update"
"$tools/spite-update"
