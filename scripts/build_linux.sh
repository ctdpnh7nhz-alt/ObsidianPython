#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root="$PWD"
tag=v3.14.10
commit=b703b2c5e704341d61e367b9b940b77ed11dded0
mkdir -p .build dist
if [[ ! -f /usr/include/sqlite3.h || ! -f /usr/include/bzlib.h || ! -f /usr/include/lzma.h ]] || ! pkg-config --exists libffi; then
  bash scripts/bootstrap_deps.sh
  export PKG_CONFIG_PATH="$root/.build/local-deps/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
  export CPPFLAGS="-I$root/.build/local-deps/include ${CPPFLAGS:-}"
  export LDFLAGS="-L$root/.build/local-deps/lib ${LDFLAGS:-}"
  if [[ -f .build/local-deps/lib/libsqlite3.a ]]; then
    export LIBSQLITE3_CFLAGS="-I$root/.build/local-deps/include"
    export LIBSQLITE3_LIBS="-L$root/.build/local-deps/lib -lsqlite3 -lm"
  fi
fi
if [[ -f runtime/cpython-v3.14.10.tar.gz ]]; then
  printf '%s  %s\n' 89fe0642e0de6ddb8b51bd9bfd84f38a799609110328e71868629049cf4c85ff runtime/cpython-v3.14.10.tar.gz | sha256sum -c -
  if [[ ! -d .build/cpython ]]; then
    tar -xzf runtime/cpython-v3.14.10.tar.gz -C .build
  fi
else
  if [[ ! -d .build/cpython/.git ]]; then
    git clone --depth 1 --branch "$tag" https://github.com/python/cpython.git .build/cpython
  fi
fi
if [[ -d .build/cpython/.git ]]; then
  actual="$(git -C .build/cpython rev-parse HEAD)"
  if [[ "$actual" != "$commit" ]]; then
    echo "Unexpected CPython commit $actual; expected $commit" >&2
    exit 1
  fi
fi
if [[ ! -f .build/reference/bin/python3.14 ]]; then
  mkdir -p .build/cpython-build
  cd .build/cpython-build
  "$root/.build/cpython/configure" \
    --prefix="$root/.build/reference" \
    --disable-test-modules --with-ensurepip=install
  make -j"${BUILD_JOBS:-4}"
  make install
  cd "$root"
fi
for edition in Standard Lite; do
  target="dist/ObsidianPython-$edition"
  rm -rf "$target"
  mkdir -p "$target"
  cp -a .build/reference/. "$target/"
  site="$target/lib/python3.14/site-packages"
  mkdir -p "$site"
  cp -a obsidian_cli obsidian_explain obsidian_sdk obsidian_natural obsidian_intelligence obsidian_packages obsidian_templates "$site/"
  find "$site/obsidian_cli" "$site/obsidian_explain" "$site/obsidian_sdk" "$site/obsidian_natural" "$site/obsidian_intelligence" "$site/obsidian_packages" "$site/obsidian_templates" -name __pycache__ -type d -prune -exec rm -rf {} +
  cp packaging/obsidian-launcher "$target/bin/obsidian"
  cp packaging/PSF-LICENSE "$target/LICENSE.python"
  cp LICENSE NOTICE "$target/"
  mkdir -p "$target/licenses"
  cp packaging/licenses/* "$target/licenses/" 2>/dev/null || true
  chmod +x "$target/bin/obsidian"
done
lite=dist/ObsidianPython-Lite/lib/python3.14
rm -rf "$lite/ensurepip" "$lite/venv" "$lite/idlelib" "$lite/tkinter" "$lite/turtledemo" \
  "$lite/site-packages/pip" "$lite/site-packages/pip-"*.dist-info
lite_root=dist/ObsidianPython-Lite
rm -rf "$lite_root/include" "$lite_root/lib/pkgconfig" "$lite_root/lib/python3.14/config-3.14-x86_64-linux-gnu"
rm -f "$lite_root"/lib/libpython*.a "$lite_root"/bin/python3-config "$lite_root"/bin/python3.14-config
strip --strip-unneeded "$lite_root/bin/python3.14"
find "$lite/lib-dynload" -type f -name '*.so' -exec strip --strip-unneeded {} +
for edition in Standard Lite; do
  target="dist/ObsidianPython-$edition"
  "$target/bin/python3" -c 'import ssl,sqlite3,asyncio,ctypes,bz2,lzma; print("Core modules OK", sqlite3.sqlite_version)'
  "$target/bin/obsidian" version
  tar -C dist -czf "dist/ObsidianPython-$edition-linux-x86_64.tar.gz" "ObsidianPython-$edition"
done
printf 'Build complete. Official CPython baseline: %s\n' "$root/.build/reference/bin/python3"
