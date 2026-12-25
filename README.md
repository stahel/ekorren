# Ekorren

**[Play it here](https://stahel.github.io/ekorren/)**

A small browser game about a squirrel (*ekorren* in Swedish) in a Christmas tree. Climb and leap from limb to limb to reach the star at the top. Don't go too far out, or you'll fall. And watch out for the cat.

The tree stands in a Swedish country house from about 1900, with several Swedish details to look for, such as a red advent candlestick and advent star in the window, typical Christmastime flowers and fika, a straw goat and a Mora clock.

## Made by AI

**This project was vibe-coded.** Both the game code and the Python scripts that generate the 3D models, animations, textures and lighting in Blender were made by AI. A human directed the work. This README was written by AI too.

## Controls

| Key | Action |
| --- | --- |
| ↑ or W | Walk forward, climb up |
| ↓ or S | Turn around, climb down |
| ← → or A D | Choose where to leap; on the trunk, crawl sideways |
| Space | Leap to the glowing spot |
| Shift | Go faster |

Drag to look around. On a phone or tablet, drag near the squirrel to move it, tap it to leap, and drag anywhere else to turn the camera.

## Run it yourself

There is nothing to build. Start a web server in this folder:

```bash
python3 -m http.server 8125 --bind 127.0.0.1
```

Then open <http://localhost:8125/>. Everything it needs is included, also [three.js](https://threejs.org/), so it works offline too.

## What's here

- `demo/` is the game.
- `blender/` holds the Python scripts that generate the models, textures and lighting, and `build.sh` runs them.
- `squirrel.blend`, `cat.blend` and the matching `.glb` files are the animals, ready to open or use elsewhere.

[DEVELOPMENT.md](DEVELOPMENT.md) explains how it all works, the settings, and how to rebuild the models.
