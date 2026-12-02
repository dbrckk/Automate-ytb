# Why Lateral Raises Get Harder — Anatomical Cinema

This renderer replaces procedural mannequin geometry with the real Écorché anatomical meshes. It reads the pinned, uncompressed GLB directly, including its quantized mesh positions, normals, vertex colours and baked ambient occlusion. Named shoulder muscles and bones are preserved. No primitive mannequin fallback is allowed. The scene uses a moving orthographic camera, studio lights, highlighted deltoid and animated force geometry.

The fixed-shoulder abduction is an illustrative deformation, not a clinical or physiological simulation. The external 49.05 N load is attached at the wrist with a cuff and a suspended 5 kg weight or an illustrative low pulley; arm weight, joint movement in other planes, acceleration and internal muscle force are excluded. The low-pulley location is illustrative. Torque is calculated from the projected force moment about the shoulder. This does not claim that muscle tension or hypertrophy peaks at a particular angle.

30 seconds; English typography; native 720x1280 rendering, exported 1080x1920, 30 fps, H.264/AAC, original 120 BPM stereo music, no voice. The workflow verifies the downloaded public movie byte for byte.

## Credits and license

Écorché, https://github.com/Charleeh/ecorche, CC BY-SA 4.0, pinned commit 320805e06aee51e2e6f6b22533eb2a59d43f2d4d.
BodyParts3D, © The Database Center for Life Science, https://dbarchive.biosciencedbc.jp/en/bodyparts3d/, CC BY 4.0.
Z-Anatomy, the libre 3D atlas of anatomy, by Gauthier Kervyn, https://www.z-anatomy.com/, CC BY-SA 4.0.
BodyExplorer, Johan Bellander, https://github.com/JohanBellander/BodyExplorer, source of the Z-Anatomy mesh export used by Écorché.
Full source attribution: https://github.com/Charleeh/ecorche/blob/320805e06aee51e2e6f6b22533eb2a59d43f2d4d/ATTRIBUTION.md
License: https://creativecommons.org/licenses/by-sa/4.0/

The derived anatomical animation is distributed under CC BY-SA 4.0. Modifications: illustrative arm articulation, studio lighting, highlight colours, force diagram, typography, and original soundtrack. No endorsement implied. No medical use.

## Reproduction

Use the release workflow, or place the pinned GLB at build/anatomy-cinema/ecorche.glb and run render.py with VTK 9.6.2, NumPy, Pillow, OpenCV, Lato, FFmpeg and EGL software rendering. The review contact sheet and atlas QA report are included with the release.

## Visual QA corrections

Inspected seven locally rendered atlas frames. Corrected carpal and extensor indicis meshes that were left at the rest position, constrained proximal muscle deformation, removed the distracting facial crop, adjusted the camera to preserve the hand in frame, added an explicit suspended wrist load and a visible pulley. The atlas has 634 structures; this shot selects 316 static, 66 rigidly moving and 18 deforming meshes, including all three deltoid heads. The fixed-shoulder motion remains an illustrative, not clinical, model.
