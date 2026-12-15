three.js r170 (MIT, see LICENSE) with OrbitControls, GLTFLoader and RoomEnvironment, bundled into
one IIFE (three.bundle.min.js) that sets window.THREE. Inlined into viewers made by `hm.py viewer`
so they open offline. r170 brings AgX tone mapping, the view transform of the Cycles render.

Rebuild (any machine with npm):
  npm i three@0.170.0 esbuild@0.24.0
  npx esbuild build-entry.js --bundle --minify --format=iife --legal-comments=none \
      --outfile=three.bundle.min.js
