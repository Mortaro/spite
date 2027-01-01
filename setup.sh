#!/bin/bash
# Installs the Spite compiler of the latest release as `spite`, and `spite-update`, which fetches a newer one.
set -e
tools=${SPITE_TOOLS:-/usr/local/bin}
cat > "$tools/spite-update" <<'UPDATE'
#!/bin/bash
# spite-update [RELEASE]: fetches the compiler of that release from GitHub, or of the latest one, if it isn't here yet. A compiler fits the source it was released with.
set -e
tools=${SPITE_TOOLS:-/usr/local/bin}; home=${SPITE_HOME:-/opt/spite}
at=https://github.com/Mortaro/spite/releases; from=$at/latest/download; [ -z "$1" ] || from=$at/download/$1
mkdir -p "$home"; new=$(mktemp -d "$home/new.XXXXXX"); trap 'rm -rf "${new:?}"' EXIT; cd "$new"
curl -fsSL --retry 3 -m 60 -O $from/sha256.txt
grep -E '  spite_linux(_functions)?\.tar\.gz$' sha256.txt > wanted.txt
if cmp -s wanted.txt "$home/installed.txt"; then echo "that compiler is installed already"; exit 0; fi
curl -fsSL --retry 3 -m 300 -O $from/spite_linux.tar.gz -O $from/spite_linux_functions.tar.gz
sha256sum -c --quiet wanted.txt
tar -xzf spite_linux.tar.gz spite; tar -xzf spite_linux_functions.tar.gz spite.functions; chmod 755 spite
mv -f spite spite.functions "$home/"; mv -f wanted.txt "$home/installed.txt"
ln -sf "$home/spite" "$tools/spite"
tag=$1; [ -n "$tag" ] || tag=$(curl -fsSL -m 30 -o /dev/null -w '%{url_effective}' $at/latest | sed 's|.*/||')
echo "installed the compiler of $tag"
UPDATE
chmod 755 "$tools/spite-update"
"$tools/spite-update"
