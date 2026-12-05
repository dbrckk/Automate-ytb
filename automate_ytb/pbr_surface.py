"""Linear-light, map-driven PBR approximation for independently authored plates.

Real normal/roughness/metallic/AO maps, not normals invented from an alpha
silhouette. Orthographic camera, studio lights, GGX direct lighting and
approximate diffuse/specular environment. No refraction, shadow tracing or
full global illumination. Maps share the native albedo pixel coordinates.
NumPy is needed only for this opt-in path; old Pillow artwork remains valid.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from PIL import Image

VERSION = "mapped-linear-ggx-studio-v1"
MAP_KEYS = ("normal", "roughness", "metallic", "occlusion")
MAX_PIXELS = 4_194_304
MAX_BYTES = 20 * 1024 * 1024
# Direction toward light in the plate coordinate frame (X right, Y up, Z camera),
# linear RGB tint, light intensity. Fill and rim are distinct, not global glow.
STUDIO = (((-.48, .63, .61), (1., .91, .78), 2.1),
          ((.68, -.26, .68), (.53, .74, 1.), .72),
          ((.43, .83, .35), (.72, .87, 1.), .52))


def _np():
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Mapped materials require NumPy; install automate-ytb[motion]") from exc
    return np


def validate_path(name: str) -> str:
    if (type(name) is not str or not 1 <= len(name) <= 180 or
            Path(name).is_absolute() or ".." in Path(name).parts or
            Path(name).suffix.lower() not in (".png", ".webp") or
            any(c in name for c in (":", "\\", "\x00"))):
        raise ValueError("Unsafe mapped material path")
    return name


def validate_maps(raw) -> dict:
    if type(raw) is not dict or set(raw) != set(MAP_KEYS):
        raise ValueError("surfaceMaps requires normal, roughness, metallic and occlusion")
    return {k: validate_path(raw[k]) for k in MAP_KEYS}


def read_map(root: Path, name: str, mode: str):
    root = root.resolve(strict=True)
    rel = Path(validate_path(name))
    file = root / rel
    # Reject symlinks in every component, not only the resolved final path.
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Linked material asset is not permitted")
    if not file.resolve().is_relative_to(root) or not file.is_file() or not 0 < file.stat().st_size <= MAX_BYTES:
        raise ValueError("Missing or oversized local material asset")
    with Image.open(file) as im:
        if (im.format not in ("PNG", "WEBP") or min(im.size) < 16 or
                im.width * im.height > MAX_PIXELS or max(im.size) > 4096):
            raise ValueError("Invalid material map resolution or encoding")
        # Avoid silently converting an RGBA normal image or a colored scalar map.
        if mode == "RGB" and im.mode != "RGB":
            raise ValueError("Normal map must be an RGB image")
        if mode == "L" and im.mode != "L":
            raise ValueError("Scalar map must be a grayscale L image")
        if mode == "RGBA" and im.mode not in ("RGB", "RGBA"):
            raise ValueError("Albedo must be RGB or RGBA")
        im.load()
        image = im.convert(mode)
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    return image, {"file": name, "sha256": digest, "width": image.width, "height": image.height}


def _vector(value, name):
    np = _np()
    if not isinstance(value, (tuple, list)) or len(value) != 3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in value):
        raise ValueError("Invalid " + name)
    v = np.asarray(value, dtype=np.float32)
    norm = float(np.linalg.norm(v))
    if norm < 1e-6:
        raise ValueError("Degenerate " + name)
    return v / norm


def shade_maps(albedo: Image.Image, normal: Image.Image, roughness: Image.Image,
               metallic: Image.Image, occlusion: Image.Image, *, lights=STUDIO,
               eye=(0.,0.,1.)) -> Image.Image:
    """Shade aligned native maps using a Cook-Torrance/GGX approximation.

    Albedo is sRGB, maps are linear data. Normal channels encode -1..1,
    Y is up (OpenGL convention), Z faces the viewer. Alpha stays byte-exact.
    Lights are fixed in the plate's coordinate system, independent of pixel
    size. Process bands to cap peak temporary memory for high-res plates.
    """
    np = _np()
    if (not isinstance(albedo,Image.Image) or albedo.mode != "RGBA" or
            min(albedo.size) < 16 or albedo.width*albedo.height > MAX_PIXELS):
        raise ValueError("Invalid native RGBA albedo")
    maps=(normal,roughness,metallic,occlusion)
    if any(not isinstance(im,Image.Image) or im.size!=albedo.size or im.mode!=mode
           for im,mode in zip(maps,("RGB","L","L","L"))):
        raise ValueError("Material maps must align exactly with albedo")
    view = _vector(eye,"view vector")
    if view[2] <= 0:
        raise ValueError("View must face the plate")
    if not isinstance(lights,(tuple,list)) or not 1 <= len(lights) <= 8:
        raise ValueError("Expected one to eight studio lights")
    prepared=[]
    for spec in lights:
        if not isinstance(spec,(tuple,list)) or len(spec)!=3:
            raise ValueError("Invalid studio light")
        direction,color,intensity=spec
        l=_vector(direction,"light direction")
        if (not isinstance(color,(tuple,list)) or len(color)!=3 or
                any(type(c) not in (int,float) or not math.isfinite(c) or not 0<=c<=1 for c in color) or
                type(intensity) not in (int,float) or not math.isfinite(intensity) or not 0<=intensity<=8):
            raise ValueError("Invalid light color or intensity")
        hv=l+view
        length=float(np.linalg.norm(hv))
        if length<1e-6:
            continue
        prepared.append((l,hv/length,np.asarray(color,np.float32)*intensity))
    result=Image.new("RGBA",albedo.size)
    w,h=albedo.size
    for y in range(0,h,128):
        box=(0,y,w,min(h,y+128))
        rgba=np.asarray(albedo.crop(box),dtype=np.uint8)
        srgb=rgba[...,:3].astype(np.float32)/255.
        base=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
        n=np.asarray(normal.crop(box),dtype=np.float32)/127.5-1.
        length=np.linalg.norm(n,axis=-1,keepdims=True)
        active=rgba[...,3]>0
        if np.any((length[...,0]<.10)&active):
            raise ValueError("Degenerate normal on visible material")
        n=n/np.maximum(length,1e-6)
        rough=np.clip(np.asarray(roughness.crop(box),np.float32)/255.,.10,1.)[...,None]
        metal=(np.asarray(metallic.crop(box),np.float32)/255.)[...,None]
        ao=(np.asarray(occlusion.crop(box),np.float32)/255.)[...,None]
        ndv=np.clip(np.sum(n*view,axis=-1,keepdims=True),.001,1.)
        f0=.04*(1.-metal)+base*metal
        alpha2=rough**4
        # Approximate studio environment: non-directional fill and view-
        # dependent reflections. Occlusion only reduces ambient lighting.
        grazing=f0+(1.-f0)*(1.-ndv)**5
        reflected=2.*ndv*n-view
        broad=np.clip(.5+.5*reflected[...,1:2],0.,1.)
        ambient=base*(1.-metal)*(.17+.14*np.maximum(n[...,1:2],0.))
        env=grazing*(.10+.32*broad)*(1.-.55*rough)
        radiance=(ambient+env)*ao
        for l,hv,energy in prepared:
            ndl=np.clip(np.sum(n*l,axis=-1,keepdims=True),0.,1.)
            ndh=np.clip(np.sum(n*hv,axis=-1,keepdims=True),0.,1.)
            vdh=float(np.clip(np.dot(view,hv),0.,1.))
            fresnel=f0+(1.-f0)*(1.-vdh)**5
            denom=ndh**2*(alpha2-1.)+1.
            distribution=alpha2/(math.pi*np.maximum(denom**2,1e-7))
            k=(rough+1.)**2/8.
            geometry=(ndv/(ndv*(1.-k)+k))*(ndl/(ndl*(1.-k)+k))
            specular=distribution*geometry*fresnel/np.maximum(4.*ndv*ndl,1e-5)
            diffuse=(1.-fresnel)*(1.-metal)*base/math.pi
            radiance+=(diffuse+specular)*energy*ndl
        # Filmic shoulder (luminance-preserving soft compression) rather than
        # independently clipping channels into harsh white highlights.
        lum=np.sum(radiance*np.array([.2126,.7152,.0722],np.float32),axis=-1,keepdims=True)
        mapped=radiance/(1.+.38*lum)
        mapped=np.maximum(mapped,0.)
        encoded=np.where(mapped<=.0031308,12.92*mapped,1.055*np.power(mapped,1./2.4)-.055)
        rgb=np.rint(np.clip(encoded,0.,1.)*255.).astype(np.uint8)
        output=np.concatenate((rgb,rgba[...,3:4]),axis=-1)
        # Preserve hidden color too, so no filtering fringe is introduced.
        output[~active]=rgba[~active]
        result.paste(Image.fromarray(output),box[:2])
    return result


def render_surface(root: Path, layer: dict) -> tuple[Image.Image,dict]:
    """Load exactly the author's maps; return shaded plate and source proof."""
    if layer.get("rightsConfirmed") is not True:
        raise ValueError("Explicit rights confirmation must cover albedo and all maps")
    raw=validate_maps(layer.get("surfaceMaps"))
    albedo,proof=read_map(root,layer["file"],"RGBA")
    images=[]; records={}
    for key in MAP_KEYS:
        im,record=read_map(root,raw[key],"RGB" if key=="normal" else "L")
        images.append(im); records[key]=record
    result=shade_maps(albedo,*images)
    return result,{"engine":VERSION,"albedo":proof,"maps":records,
                   "normalConvention":"OpenGL +Y; +Z toward camera",
                   "nativeWidth":result.width,"nativeHeight":result.height,
                   "lighting":"linear GGX + approximate studio environment",
                   "fullRayTracing":False,"rightsConfirmedByAuthor":True}