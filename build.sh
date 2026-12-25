#!/usr/bin/env bash
# Rebuilds the models, textures and baked lighting with Blender (headless).
#   ./build.sh            everything
#   ./build.sh squirrel   squirrel.glb and squirrel.blend
#   ./build.sh cat        cat.glb and cat.blend
#   ./build.sh textures   the textures
#   ./build.sh tree       tree.glb, tree.json
#   ./build.sh room       room.glb, lights.json (then run light: it changes the lightmap UVs)
#   ./build.sh light      lightmaps and env.hdr, from the last built tree and room
#   ./build.sh draft      the same as light, but quick and slightly blotchy, for trying things out
#   ./build.sh smooth     the last step of light again: smooths the light on the mouldings
#   ./build.sh pack       small versions of all of these for the web, in demo/assets/ (every step but preview ends with this)
#   ./build.sh preview    Cycles stills of the room in build/r/
# Several steps can be given at once. BLENDER=/path/to/blender overrides the Blender used.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
if ! command -v "$BLENDER" >/dev/null; then
  echo "Blender not found at $BLENDER. Set BLENDER=/path/to/blender." >&2; exit 1
fi

export WORK="$ROOT/build"            # intermediate .blend, .npy and .exr files (git-ignored)
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$WORK/r"

# bl NAME SCRIPT [VAR=value ...]: run a script in Blender, keep its log, stop on any Python error
bl() {
  local name="$1" script="$2" start=$SECONDS; shift 2
  printf '%-18s' "$name"
  if env "$@" "$BLENDER" -b --python-exit-code 1 --python "$script" >"$WORK/$name.log" 2>&1; then
    echo "ok  $((SECONDS - start))s"
  else
    echo "FAILED, end of build/$name.log:"; tail -25 "$WORK/$name.log"; exit 1
  fi
}

need() {
  for f in "$@"; do
    [ -f "$WORK/$f.blend" ] || { echo "build/$f.blend is missing: run ./build.sh $f first." >&2; exit 1; }
  done
}

# webp QUALITY FILE.jpg ...: smaller versions of pictures in build/, in demo/assets/
webp() { local q="$1"; shift; printf '%s\n' "$@" | (cd "$WORK" && xargs -P 8 -I{} sh -c 'f="{}"; cwebp -quiet -m 6 -sharp_yuv -q '"$q"' "$f" -o "$0/${f%.jpg}.webp"' "$ROOT/demo/assets"); }

pack() {
  command -v cwebp >/dev/null || { echo "cwebp not found. Install it with: brew install webp" >&2; exit 1; }
  local f files="$ROOT/squirrel.glb=$ROOT/demo/assets/squirrel.glb"$'\n'"$ROOT/cat.glb=$ROOT/demo/assets/cat.glb" start=$SECONDS
  for f in tree room; do [ ! -f "$WORK/$f.glb" ] || files="$files"$'\n'"$WORK/$f.glb=$ROOT/demo/assets/$f.glb"; done
  bl pack-models blender/pack.py FILES="$files"
  mkdir -p "$ROOT/demo/assets/tex"; shopt -s nullglob; printf '%-18s' pack-pictures
  local n=("$WORK"/tex/*_n.jpg) all=("$WORK"/tex/*.jpg) light=("$WORK"/light_*.png) c=()
  for f in "${all[@]}"; do [[ $f == *_n.jpg ]] || c+=("$f"); done
  [ ${#n[@]} = 0 ] || webp 80 "${n[@]#"$WORK"/}"; [ ${#c[@]} = 0 ] || webp 82 "${c[@]#"$WORK"/}"; for f in ${light[@]+"${light[@]}"}; do cwebp -quiet -q 94 -m 6 -sharp_yuv -resize 1024 1024 "$f" -o "$ROOT/demo/assets/$(basename "${f%.png}").webp"; done      # pale walls and paint show every blotch in the light
  for f in "$WORK"/tex/*.png; do cwebp -quiet -lossless -z 9 "$f" -o "$ROOT/demo/assets/tex/$(basename "${f%.png}").webp"; done      # flat colours: exact, and smaller
  echo "ok  $((SECONDS - start))s"
}

squirrel() {
  bl squirrel-mesh    blender/build_mesh.py
  bl squirrel-texture blender/texture.py
  bl squirrel-rig     blender/rig_anim.py OUT="$ROOT"
  rm -f "$ROOT/squirrel.blend1"
}
cat_() {
  bl cat-model blender/cat/model.py
  bl cat-rig   blender/cat/rig.py OUT="$ROOT"
  rm -f "$ROOT/cat.blend1"
}
textures() { bl textures blender/scene/textures.py; }
tree()     { bl tree blender/scene/tree.py; }
room() {
  bl room        blender/scene/room.py
  bl room-export blender/scene/bake.py MODE=export
}
light() {
  need tree room; [ -d "$WORK/tex" ] || textures
  bl light-shell blender/scene/bake.py MODE=light GROUP=shell SPP="${SPP:-72}" SZ="${SZ:-2048}"
  bl light-furn  blender/scene/bake.py MODE=light GROUP=furn  SPP="${SPP:-72}" SZ="${SZ:-2048}"
  bl light-env   blender/scene/bake.py MODE=env SPP="${ENV_SPP:-128}"
}
smooth() { need room; bl light-finish blender/scene/bake.py MODE=finish; }
draft() { SPP=32 SZ=1024 ENV_SPP=32 light; }
preview() { need tree room; [ -d "$WORK/tex" ] || textures; bl preview blender/scene/bake.py MODE=preview; }

usage() { sed -n '2,14s/^# \{0,1\}//p' "$ROOT/build.sh"; }

[ $# -gt 0 ] || set -- all
for step in "$@"; do
  case "$step" in
    all|squirrel|cat|textures|tree|room|light|smooth|draft|preview|pack) ;;
    help|-h|--help) usage; exit 0 ;;
    *) echo "Unknown step: $step" >&2; usage >&2; exit 2 ;;
  esac
done
packing=
for step in "$@"; do
  [ "$step" = preview ] || packing=1
  if [ "$step" = all ]; then squirrel; cat_; textures; tree; room; light
  elif [ "$step" = pack ]; then :              # done last, below
  elif [ "$step" = cat ]; then cat_              # plain cat is the shell's own
  else "$step"; fi
done
[ -z "$packing" ] || pack
