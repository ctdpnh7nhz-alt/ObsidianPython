#!/usr/bin/env bash
# Supply missing optional CPython development headers without admin access.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root="$PWD"
mkdir -p .build/local-deps/{include,lib} packaging/licenses
cd .build
fetch() {
  local filename="$1" url="$2" hash="$3"
  if [[ ! -f "$filename" ]]; then curl -fsSL --retry 2 -o "$filename" "$url"; fi
  printf '%s  %s\n' "$hash" "$filename" | sha256sum -c -
}
if [[ ! -f /usr/include/sqlite3.h && ! -f local-deps/lib/libsqlite3.a ]]; then
  commit=398900625d8889f9335482267b507805369b75a9
  if [[ ! -d sqlite-source/.git ]]; then
    git init -q sqlite-source
    git -C sqlite-source remote add origin https://github.com/sqlite/sqlite.git
    git -C sqlite-source fetch --depth 1 origin "$commit"
    git -C sqlite-source checkout -q --detach "$commit"
  fi
  [[ "$(git -C sqlite-source rev-parse HEAD)" == "$commit" ]]
  mkdir -p sqlite-build
  (cd sqlite-build && ../sqlite-source/configure --prefix="$root/.build/local-deps" --disable-shared --disable-tcl && make -j"${BUILD_JOBS:-4}" libsqlite3.a && make install)
  cp sqlite-source/LICENSE.md "$root/packaging/licenses/SQLite-LICENSE.md"
fi
if ! pkg-config --exists libffi && [[ ! -f local-deps/lib/libffi.a ]]; then
  fetch libffi-3.8.0.tar.gz https://github.com/libffi/libffi/releases/download/v3.8.0/libffi-3.8.0.tar.gz 7da3e2d9a171eb0a038f592ecad3ff2bb2550f3496d87b3b29ad0cf4430c0db4
  tar -xzf libffi-3.8.0.tar.gz
  mkdir -p libffi-build
  (cd libffi-build && CFLAGS='-O2 -fPIC' ../libffi-3.8.0/configure --prefix="$root/.build/local-deps" --disable-shared && make -j"${BUILD_JOBS:-4}" && make install)
  cp libffi-3.8.0/LICENSE "$root/packaging/licenses/libffi-LICENSE"
fi
if [[ ! -f /usr/include/bzlib.h && ! -f local-deps/lib/libbz2.a ]]; then
  fetch bzip2-1.0.8.tar.gz https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz ab5a03176ee106d3f0fa90e381da478ddae405918153cca248e682cd0c4a2269
  tar -xzf bzip2-1.0.8.tar.gz
  make -C bzip2-1.0.8 -j"${BUILD_JOBS:-4}" CFLAGS='-O2 -fPIC' libbz2.a
  cp bzip2-1.0.8/libbz2.a local-deps/lib/
  cp bzip2-1.0.8/bzlib.h local-deps/include/
  cp bzip2-1.0.8/LICENSE "$root/packaging/licenses/bzip2-LICENSE"
fi
if [[ ! -f /usr/include/lzma.h && ! -f local-deps/lib/liblzma.a ]]; then
  fetch xz-5.8.5.tar.gz https://github.com/tukaani-project/xz/releases/download/v5.8.5/xz-5.8.5.tar.gz 7393bd41ebac79c9817547f27b599a55db5574978f5902453f5a9e6665fec789
  tar -xzf xz-5.8.5.tar.gz
  mkdir -p xz-build
  (cd xz-build && ../xz-5.8.5/configure --prefix="$root/.build/local-deps" --disable-shared --disable-doc && make -j"${BUILD_JOBS:-4}" && make install)
  cp xz-5.8.5/COPYING "$root/packaging/licenses/xz-COPYING"
fi
