#!/bin/sh
# Builds each build_0N_*.js = its "// HEAD" header lines + src/helpers.js + (src/body_defs.js for 01 and 03) + the rest of src/0N_*.js.
# Each result is ONE forma_code paste. Edit src/, then run: sh assemble.sh
cd "$(dirname "$0")" || exit 1
mk() { out="$1"; src="$2"; defs="$3"
  grep '^// HEAD ' "src/$src" | sed 's#^// HEAD #// #' > "$out"
  cat src/helpers.js >> "$out"
  [ "$defs" = defs ] && cat src/body_defs.js >> "$out"
  grep -v '^// HEAD ' "src/$src" >> "$out"; }
mk build_01_body.js 01_body.js defs
mk build_02_head.js 02_head.js nodefs
mk build_03_cover.js 03_cover.js defs
mk build_04_wings.js 04_wings.js nodefs
mk build_05_tail_fur.js 05_tail_fur.js nodefs
mk build_06_body_fur.js 06_body_fur.js defs
ls -la build_0*.js
