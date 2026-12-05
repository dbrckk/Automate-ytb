# Mapped material stage — December 5, 2026

Architecture choice: keep the current original 2.5D scene/actor pipeline, and replace approximate silhouette lighting with actual per-pixel map-driven shading when an author supplies a mapped material. This avoids rewriting the video engine or reviving archived CPU Blender experiments. Render source materials once at their native resolution, then fit them into the existing parallax stage and reuse them during animation. Legacy PNG/WebP and vector stories remain compatible.

New renderer `automate_ytb.pbr_surface`: linear-light Cook-Torrance/GGX direct illumination, roughness, metallic reflectance, ambient occlusion, Fresnel, approximate studio environment and filmic highlight shoulder. Normal maps come from authored geometry/assets, not an alpha-derived fake bevel. The light rig can be evaluated with moving lights for standalone material animation. Fixed native plates are shaded once when loading universal story scenes; they do not dynamically relight as a camera moves. This is not a full 3D renderer, shadow tracer, glass transmission or GI.

## Authored story layer

```json
{
  "file": "owned/albedo.png",
  "z": 45,
  "parallaxX": 0.8,
  "parallaxY": 0.4,
  "material": "none",
  "rights": "Original author-owned geometry, albedo and all four material maps.",
  "rightsConfirmed": true,
  "surfaceMaps": {
    "normal": "owned/normal.png",
    "roughness": "owned/roughness.png",
    "metallic": "owned/metallic.png",
    "occlusion": "owned/occlusion.png"
  }
}
```

All maps must be native aligned PNG/WebP assets, no symlinks or outside paths, at most 4,194,304 pixels each; normal RGB (OpenGL +Y, +Z toward camera), scalar maps L, albedo RGB/RGBA. No double application of the old material tint. NumPy from existing motion extra is required only for this feature. SHA256 and native resolution for all five source assets are included in the existing story artwork provenance. A change to a map source ends continuous actor identity, rather than silently pretending it is the same plate.

## Evidence and limits

`python scripts/review_pbr_surfaces.py --out build/material-review --motion` generates 1024-square original height-field surface maps, before/after comparison and 120 actual shader-evaluated lighting frames at 720x1280. This is a silent engineering review, not a finished Short. The review workflow also runs the actual universal story loader, validates safe source paths, renders 120 frames with the existing production frame function, and decodes the resulting MP4. No automatic claim of photorealism or visual quality approval. Existing generic vector subjects do not acquire real geometry from this feature.

Next: authored professional source-asset packs, articulated object geometry, source-anchored causal animations and camera-aware materials. No generic shapes as substitute for missing assets.
