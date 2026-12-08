"""Pillow renderer for the animated glyph-art Christmas scene."""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .scene import Scene, create_scene


PALETTE = {
    "night_top": (4, 7, 22), "night_bottom": (17, 25, 53),
    "green": (28, 112, 57), "gold": (255, 213, 110),
    "snow": (218, 231, 250), "red": (183, 26, 42),
}


def _font(size: int, mono: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        os.environ.get("NATAL_GLYPH_FONT", ""),
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf" if mono else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
        "/Library/Fonts/Menlo.ttc",
        "C:/Windows/Fonts/consola.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _smooth(t: float) -> float:
    t = _clamp(t)
    return t * t * (3.0 - 2.0 * t)


def _project(x: float, y: float, z: float, width: int, height: int) -> tuple[float, float, float]:
    # Mild perspective; the camera is just above the snow plane.
    depth = 7.0 - z
    perspective = 6.8 / max(4.2, depth)
    sx = width * 0.5 + x * width * 0.235 * perspective
    ground = height * 0.805
    sy = ground - y * height * 0.158 * perspective - z * height * 0.010
    return sx, sy, perspective


def _gradient(width: int, height: int, t: float) -> Image.Image:
    y = np.linspace(0, 1, height, dtype=np.float32)[:, None, None]
    top = np.array(PALETTE["night_top"], dtype=np.float32)[None, None, :]
    bottom = np.array(PALETTE["night_bottom"], dtype=np.float32)[None, None, :]
    arr = top * (1.0 - y) + bottom * y
    arr = np.repeat(arr, width, axis=1)
    yy, xx = np.mgrid[0:height, 0:width]
    vignette = np.clip(1.0 - (((xx - width * .5) / (width * .8)) ** 2 + ((yy - height * .45) / (height * .9)) ** 2) * .20, .68, 1.0)
    arr *= vignette[..., None]
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)), "RGB")


def _glow_layer(size: tuple[int, int], dots: list[tuple[float, float, float, tuple[int, int, int], int]], blur: float) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x, y, radius, color, alpha in dots:
        r = max(1.0, radius)
        d.ellipse((x-r, y-r, x+r, y+r), fill=(*color, alpha))
    return layer.filter(ImageFilter.GaussianBlur(max(1, blur)))


def _draw_background(image: Image.Image, scene: Scene, t: float, seed: int = 0) -> None:
    w, h = image.size
    d = ImageDraw.Draw(image, "RGBA")
    # Moon and halo, kept to the right of the tree's crown.
    mx, my, mr = w * .79, h * .185, w * .052
    halo = Image.new("RGBA", image.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse((mx-mr*2.4, my-mr*2.4, mx+mr*2.4, my+mr*2.4), fill=(188, 204, 255, 40))
    image.alpha_composite(halo.filter(ImageFilter.GaussianBlur(max(8, int(w*.025))))) if image.mode == "RGBA" else image.paste(halo.filter(ImageFilter.GaussianBlur(max(8, int(w*.025)))), (0,0), halo.filter(ImageFilter.GaussianBlur(max(8, int(w*.025)))))
    d = ImageDraw.Draw(image, "RGBA")
    d.ellipse((mx-mr, my-mr, mx+mr, my+mr), fill=(248, 239, 216, 245), outline=(255, 249, 233, 180), width=max(1, w//600))
    d.ellipse((mx-mr*.84, my-mr*.87, mx+mr*.81, my+mr*.82), fill=(245, 235, 211, 255))
    # Starfield with deterministic twinkle.
    for i, (rx, ry, strength, phase) in enumerate(scene.stars):
        x, y = rx*w, ry*h*.68
        pulse = .55 + .45 * math.sin(t*1.6 + phase)
        r = max(1, int((.7 + strength*1.5) * w/720))
        a = int((70 + 150*strength) * pulse)
        d.ellipse((x-r, y-r, x+r, y+r), fill=(203, 218, 255, a))
        if strength > .91 and i % 4 == 0:
            d.line((x-r*2, y, x+r*2, y), fill=(210, 224, 255, a//2), width=1)
    # Distant tree silhouettes, lower contrast than the central tree.
    for idx, (xw, height_factor, width_factor, depth, phase) in enumerate(scene.forest):
        cx = w*.5 + xw*w*.19
        base = h*(.81 - depth*.035)
        th = h*(.10 + height_factor*.10)
        tw = w*(.018 + width_factor*.022)
        sway = math.sin(t*.25 + phase)*w*.0015
        points = [(cx, base-th), (cx-tw*.22+sway, base-th*.62),
                  (cx-tw*.72, base-th*.62), (cx-tw*.35+sway, base-th*.35),
                  (cx-tw, base-th*.35), (cx, base), (cx+tw, base-th*.35),
                  (cx+tw*.35+sway, base-th*.35), (cx+tw*.72, base-th*.62),
                  (cx+tw*.22+sway, base-th*.62)]
        color = (5, 12, 27, int(150 + depth*55))
        d.polygon(points, fill=color)
    # Snowy ground and horizon fog.
    ground_y = int(h*.81)
    d.rectangle((0, ground_y, w, h), fill=(18, 28, 54, 255))
    d.ellipse((-w*.28, ground_y-h*.025, w*1.28, h*1.08), fill=(31, 43, 72, 255))
    d.ellipse((-w*.12, ground_y+h*.025, w*1.12, h*1.09), fill=(50, 62, 91, 120))
    # Thin horizon mist.
    mist = Image.new("RGBA", image.size, (0,0,0,0))
    md = ImageDraw.Draw(mist)
    md.rectangle((0, ground_y-h*.10, w, ground_y+h*.06), fill=(100, 125, 174, 26))
    mist = mist.filter(ImageFilter.GaussianBlur(max(6, int(h*.018))))
    image.paste(mist, (0,0), mist)


def _draw_gift(draw: ImageDraw.ImageDraw, cx: float, base: float, box_w: float, box_h: float,
               color: tuple[int, int, int], ribbon: tuple[int, int, int], angle: float) -> None:
    # Isometric-ish package with top face and two ribbon bands.
    bw, bh = box_w, box_h
    skew = bw*.20
    x0, x1 = cx-bw/2, cx+bw/2
    y0, y1 = base-bh, base
    top = [(x0, y0+skew), (cx, y0), (x1, y0+skew), (cx, y0+skew*2)]
    front = [(x0, y0+skew), (cx, y0+skew*2), (cx, y1), (x0, y1-skew*.15)]
    side = [(cx, y0+skew*2), (x1, y0+skew), (x1, y1-skew*.15), (cx, y1)]
    def shade(col: tuple[int,int,int], fac: float) -> tuple[int,int,int]:
        return tuple(int(c*fac) for c in col)
    draw.polygon(side, fill=shade(color, .72), outline=(15, 18, 34))
    draw.polygon(front, fill=shade(color, .9), outline=(15, 18, 34))
    draw.polygon(top, fill=tuple(min(255,int(c*1.13)) for c in color), outline=(15, 18, 34))
    draw.line((cx, y0+skew*.9, cx, y1), fill=ribbon, width=max(2,int(bw*.075)))
    draw.line((x0+bw*.12, y0+skew*1.1, x1-bw*.12, y0+skew*1.1), fill=ribbon, width=max(2,int(bw*.075)))
    # Small bow loops.
    draw.ellipse((cx-bw*.20, y0-bh*.06, cx-bw*.02, y0+bh*.07), outline=ribbon, width=max(2,int(bw*.055)))
    draw.ellipse((cx+bw*.02, y0-bh*.06, cx+bw*.20, y0+bh*.07), outline=ribbon, width=max(2,int(bw*.055)))


def prepare_foliage_layer(scene: Scene, width: int, height: int) -> Image.Image:
    """Rasterize static glyph foliage once for efficient multi-frame rendering."""
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    font = _font(max(7, int(11 * width / 720.0)))
    for leaf in sorted(scene.foliage, key=lambda point: point.z):
        x, y, _ = _project(leaf.x, leaf.y, leaf.z, width, height)
        draw.text((x, y), leaf.char, font=font, fill=(*leaf.color, 235), anchor="mm")
    return layer


def render_frame(t: float, width: int = 720, height: int = 1280,
                 duration: float = 7.5, scene: Optional[Scene] = None,
                 show_snow: bool = True, show_ornaments: bool = True,
                 show_lights: bool = True, seed: int = 20261206,
                 prepared_foliage: Optional[Image.Image] = None) -> Image.Image:
    """Render one frame at time t (seconds) as an RGB Pillow image."""
    if width < 240 or height < 320:
        raise ValueError("Resolução mínima: 240 × 320 px")
    duration = max(1.0, float(duration))
    t = max(0.0, min(float(t), duration))
    scene = scene or create_scene(seed)
    image = _gradient(width, height, t)
    _draw_background(image, scene, t, seed)
    scale = width / 720.0
    small_font = _font(max(7, int(11*scale)))
    medium_font = _font(max(9, int(14*scale)))

    # A bottom-up reveal creates the characteristic "filling" effect.
    reveal = _smooth((t - .42) / 3.55)
    tree_height = 4.35
    reveal_height = tree_height * reveal
    active_front_y = reveal_height
    glow_dots: list[tuple[float,float,float,tuple[int,int,int],int]] = []
    d = ImageDraw.Draw(image, "RGBA")

    # Trunk, revealed just before the foliage reaches the base.
    if reveal > .015:
        tx, base_y, p = _project(0, .02, -.04, width, height)
        _, top_y, _ = _project(0, .70, -.04, width, height)
        trunk_w = width*.034*p
        visible_top = base_y - (base_y-top_y)*min(1, reveal*7)
        d.rounded_rectangle((tx-trunk_w/2, visible_top, tx+trunk_w/2, base_y),
                            radius=max(2,int(5*scale)), fill=(92, 57, 37, 255))
        d.line((tx-trunk_w*.16,visible_top+3*scale,tx-trunk_w*.16,base_y-3*scale), fill=(151,102,62,150), width=max(1,int(2*scale)))

    # The animation renderer can reuse a pre-rasterized glyph layer; the mask
    # still reveals it progressively from the base to the crown.
    if prepared_foliage is not None:
        cut_y = int(_project(0, reveal_height, 0, width, height)[1])
        cut_y = max(0, min(height, cut_y))
        if cut_y < height:
            visible = prepared_foliage.crop((0, cut_y, width, height))
            image.paste(visible, (0, cut_y), visible.getchannel("A"))
    else:
        # Render far foliage first; glyphs remain individually visible rather than a flat texture.
        for leaf in sorted(scene.foliage, key=lambda p: p.z):
            if leaf.y > reveal_height:
                continue
            x, y, perspective = _project(leaf.x, leaf.y, leaf.z, width, height)
            color = leaf.color
            if active_front_y - .12 < leaf.y < active_front_y + .035 and reveal < .99:
                color = (178, 229, 164)
            d.text((x, y), leaf.char, font=small_font, fill=(*color, 235), anchor="mm", stroke_width=0)

    # The leading edge sweeps up the tree as a soft green-white shimmer.
    if .02 < reveal < .995:
        front_dots = []
        for j in range(12):
            a = (j/12)*math.tau + t*.35
            r = 1.52*(1-active_front_y/tree_height)
            x,y,_ = _project(math.cos(a)*r, active_front_y, math.sin(a)*r*.8, width, height)
            front_dots.append((x,y,4.5*scale,(187,240,175),110))
        glow_dots.extend(front_dots)

    # Garland / string lights turn on sequentially from bottom to top.
    light_progress = _smooth((t - 2.05) / 2.25)
    if show_lights and light_progress > 0:
        for i, lamp in enumerate(scene.lights):
            if lamp.phase > light_progress:
                continue
            x,y,p = _project(lamp.x,lamp.y,lamp.z,width,height)
            pulse = .72 + .28*math.sin(t*3.2 + lamp.phase*math.tau*2)
            radius = max(1.3, 2.3*scale*p*pulse)
            glow_dots.append((x,y,10*scale*p, lamp.color, 115))
            d.ellipse((x-radius,y-radius,x+radius,y+radius), fill=(255,245,202,255), outline=(255,210,118,220))

    # Spherical red/gold ornaments fade in after the tree is formed.
    ornament_progress = _smooth((t - 3.05) / 1.35)
    if show_ornaments and ornament_progress > 0:
        visible_n = int(len(scene.ornaments)*ornament_progress)
        for ornament in scene.ornaments[:visible_n]:
            x,y,p = _project(ornament.x,ornament.y,ornament.z,width,height)
            r = max(3.0, ornament.radius*width*.21*p)
            glow_dots.append((x,y,r*3,ornament.color,95))
            d.ellipse((x-r,y-r,x+r,y+r), fill=(*ornament.color,255), outline=(255,231,174,230), width=max(1,int(scale)))
            d.ellipse((x-r*.48,y-r*.60,x-r*.06,y-r*.15), fill=(255,250,231,220))
            d.arc((x-r*.82,y-r*.82,x+r*.82,y+r*.82), 190, 290, fill=(255,255,255,180), width=max(1,int(scale)))

    # Five-point topper, scaling up and sparkling into position.
    star_progress = _smooth((t - 4.05) / .85)
    if star_progress > 0:
        sx,sy,_ = _project(0,4.47,-.015,width,height)
        pulse = .95 + .07*math.sin(t*4.5)
        r = width*.026*(.35 + .65*star_progress)*pulse
        glow_dots.append((sx,sy,r*1.55,(255,215,113),115))
        points=[]
        for i in range(10):
            a=-math.pi/2+i*math.pi/5
            rr=r if i%2==0 else r*.43
            points.append((sx+math.cos(a)*rr,sy+math.sin(a)*rr))
        d.polygon(points, fill=(255,224,132,255), outline=(255,248,205,255))
        d.ellipse((sx-r*.22,sy-r*.22,sx+r*.22,sy+r*.22), fill=(255,255,235,255))

    # Gifts appear below the tree after the ornaments.
    gift_progress = _smooth((t - 4.45) / .65)
    if gift_progress > 0:
        gift_scale = width/720
        gift_specs = [(-.88,.31,.20,.46,(190,25,42),(247,207,108)),
                      (.76,.22,.18,.54,(218,168,61),(193,30,44)),
                      (.02,.08,.22,.42,(230,232,239),(196,32,47)),
                      (1.12,.34,.17,.36,(37,118,72),(241,207,110)),
                      (-1.26,.39,.16,.34,(227,230,236),(44,128,77))]
        for i,spec in enumerate(gift_specs):
            if gift_progress < (i+1)/len(gift_specs)*.95:
                continue
            gx,gy,_ = _project(spec[0],.06,spec[1],width,height)
            _draw_gift(d,gx,gy,width*spec[2],height*spec[3]/6.5,spec[4],spec[5],0)

    # Diffused light emitted by bulbs, baubles and topper.
    if glow_dots:
        glow = _glow_layer(image.size, glow_dots, max(3,int(width*.012)))
        image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")

    # Re-draw fine bright centres above the diffused glow.
    d = ImageDraw.Draw(image, "RGBA")
    if show_snow:
        for flake in scene.snow:
            fy = (flake.y - t*flake.speed*2.0) % 5.7 - .25
            fx = flake.x + math.sin(t*.8 + flake.phase)*flake.drift
            x,y,p = _project(fx,fy,flake.z,width,height)
            r = max(.7, flake.radius*scale*p)
            alpha = int(100 + 120*(.5+.5*math.sin(t*2+flake.phase)))
            d.ellipse((x-r,y-r,x+r,y+r), fill=(231,240,255,alpha))
    # Foreground snow sparkle on the ground.
    for i in range(38):
        phase = i*2.399
        x = (i*83.7 + math.sin(t*.35+i)*19) % width
        y = height*(.83 + .15*((i*37)%41)/41)
        r = (1.2 + (i%4)*.45)*scale
        a = int(80+100*(.5+.5*math.sin(t*1.8+phase)))
        d.ellipse((x-r,y-r,x+r,y+r), fill=(223,235,255,a))

    # Small title treatment fades in at the end; unobtrusive, removable via web controls.
    title_alpha = int(180*_smooth((t-5.2)/.7))
    if title_alpha:
        title_font = _font(max(12,int(width*.035)), mono=False)
        subtitle_font = _font(max(7,int(width*.012)), mono=True)
        d.text((width*.5,height*.91), "MERRY CHRISTMAS", font=title_font,
               fill=(255,235,190,title_alpha), anchor="mm", stroke_width=max(0,int(scale)), stroke_fill=(15,20,38,120))
        d.text((width*.5,height*.935), "A WINTER GLYPH EXPERIENCE", font=subtitle_font,
               fill=(187,203,233,int(title_alpha*.75)), anchor="mm")
    return image.convert("RGB")


def render_poster(output: str | Path, width: int = 1080, height: int = 1920,
                  time: float = 7.5, seed: int = 20261206) -> Path:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = render_frame(time, width, height, duration=max(time, 7.5), seed=seed)
    image.save(path, quality=95)
    return path


def render_video(output: str | Path, width: int = 720, height: int = 1280,
                 fps: int = 18, duration: float = 7.5, seed: int = 20261206,
                 crf: int = 19) -> Path:
    """Render MP4 with FFmpeg via raw RGB frames; no temporary frame directory."""
    import shutil
    import subprocess

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg não foi encontrado. Instale FFmpeg e adicione-o ao PATH.")
    if width % 2 or height % 2:
        raise ValueError("A largura e a altura devem ser números pares para H.264.")
    if not 6 <= fps <= 60:
        raise ValueError("FPS deve estar entre 6 e 60.")
    if not 2.0 <= duration <= 30.0:
        raise ValueError("Duração deve estar entre 2 e 30 segundos.")
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    scene = create_scene(seed)
    foliage_layer = prepare_foliage_layer(scene, width, height)
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        total = max(1, round(fps*duration))
        assert proc.stdin is not None
        for frame_index in range(total):
            t = frame_index / fps
            frame = render_frame(t, width, height, duration, scene=scene, seed=seed, prepared_foliage=foliage_layer)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read() if proc.stderr else b""
        code = proc.wait()
        if code:
            raise RuntimeError(f"FFmpeg falhou ({code}): {stderr.decode('utf-8','replace')[-2000:]}")
    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return path
