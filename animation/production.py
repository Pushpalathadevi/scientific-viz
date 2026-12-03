"""Render the editable, vector-based Fig. 4 motion-graphics project."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import textwrap
import wave
from array import array
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

SOURCE = Path(__file__).resolve().parent
OUT = SOURCE.parent / "output" / "mechanism-animation"
WORK = OUT / "source"
NAME = "Hydrogen_Gettering_Mechanism"
STORY = json.loads((SOURCE / "story.json").read_text())
FPS = 30
W, H = 1920, 1080
BG = (250, 251, 252)
INK = (24, 39, 49)
MUTED = (75, 96, 110)
BLUE = (69, 119, 148)
LINE = (213, 222, 228)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
AX, AY = 650, 190


def run(*args):
    subprocess.run(args, check=True)


def ink(source, output, width):
    run("inkscape", str(source), "--export-width", str(width), "--export-filename", str(output))


def assets():
    WORK.mkdir(parents=True, exist_ok=True)
    ink(SOURCE / "Fig4_Reference.svg", WORK / "Fig4_Reference.png", 2250)
    ET.register_namespace("", SVG)
    ET.register_namespace("xlink", XLINK)
    root = ET.parse(SOURCE / "Fig4_Reference.svg").getroot()
    tag = lambda name: f"{{{SVG}}}{name}"
    geometry = ET.Element(tag("svg"), width="1300", height="380", viewBox="-325 -95 650 190")
    definitions = ET.SubElement(geometry, tag("defs"))
    for node in root.iter():
        if node.get("id") in ("capsule", "chunk"):
            definitions.append(node)
    ET.SubElement(geometry, tag("use"), {f"{{{XLINK}}}href": "#capsule"})
    ET.ElementTree(geometry).write(WORK / "Capsule.svg", encoding="UTF-8")
    ink(WORK / "Capsule.svg", WORK / "Capsule.png", 1300)


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(FONT + ("-Bold" if bold else "") + ".ttf", size)


def smooth(p):
    p = max(0, min(1, p))
    return p * p * (3 - 2 * p)


def mix(a, b, p):
    return a + (b - a) * p


def camera(t):
    """Time, scene-space focus, magnification, and projected view angle."""
    keys = [
        (0, 0, 0, 1.63, 24), (6, 0, 0, 1.67, 29),
        (9, 0, 0, 1.67, 29), (12, -121, 22, 6.4, 17),
        (21, -121, 22, 6.4, 17), (24, -112, 16, 7.25, 13),
        (34, -105, 13, 7.25, 13), (37, -107, 13, 7.65, 12),
        (45, -104, 13, 7.65, 12), (50, 0, 0, 1.67, 29),
        (58, 0, 0, 1.67, 29), (62, 126, 17, 8.0, 17),
        (71, 126, 17, 8.0, 17), (75, 134, 31, 8.0, 17),
        (77, 134, 31, 8.0, 17), (81, 0, 0, 1.67, 29),
    ]
    for (first, *a), (last, *b) in zip(keys, keys[1:]):
        if t <= last:
            return [mix(x, y, smooth((t - first) / (last - first))) for x, y in zip(a, b)]
    return keys[-1][1:]


def time_groups():
    for start, end, heading, subheading, first, second in STORY:
        split = (start + end) / 2
        if start == 0:
            split = 4
        if start == 72:
            split = 82
        yield start, split, first
        yield split, end, second


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def write_documents():
    groups = list(time_groups())
    (OUT / f"{NAME}.srt").write_text("\n\n".join(
        f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{textwrap.fill(s, 65)}"
        for i, (a, b, s) in enumerate(groups, 1)
    ) + "\n")
    (OUT / "Mechanism_Animation_Narration.txt").write_text("\n\n".join(
        f"{a:05.1f}–{b:05.1f} s\n{s}" for a, b, s in groups
    ) + "\n")
    sequences = [
        "Establish the capsule and point out the physical gap between the two metals. Ease the projected angle toward the manuscript view.",
        "Push into the donor. A sparse schematic host lattice frames the mobile interstitial H population.",
        "Show asynchronous hops in the donor. Selected atoms approach its external surface.",
        "Bring two atoms together at the donor surface. Introduce the H₂ bond as the pair leaves the solid.",
        "Return to the complete capsule. A few bonded pairs drift along different paths, with one net-direction cue toward Y.",
        "Push into the getter. An approaching bonded pair reaches the surface, its bond disappears and two separate atoms remain.",
        "Move both atoms into Y, pull back to the capsule, then show the complete pathway and the manuscript schematic.",
    ]
    doc = ["# Mechanism animation storyboard\n",
           "90 seconds · 1920 × 1080 · 30 fps\n",
           "The depicted microscopic steps are proposed. Hydrogen depletion from Zr-2.5Nb and uptake by Y are experimentally supported.\n"]
    for row, action in zip(STORY, sequences):
        start, end, head, sub, first, second = row
        doc.append(f"## {start:02}–{end:02} s · {head}\n\n{action}\n\n{first} {second}\n")
    (OUT / "Mechanism_Animation_Storyboard.md").write_text("\n".join(doc))


def narration():
    """Fit synthesized phrases into their subtitle windows and assemble PCM."""
    rate = 48000
    pcm = array("h", [0]) * (90 * rate)
    work = WORK / "voice"
    work.mkdir(exist_ok=True)
    for i, (start, stop, cue) in enumerate(time_groups()):
        phrase = cue.replace("Zr-2.5Nb", "zirconium two point five niobium").replace("H₂", "H two")
        text = work / f"{i:02}.txt"
        raw = work / f"{i:02}.wav"
        fitted = work / f"{i:02}-fitted.wav"
        text.write_text(phrase)
        run("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
            f"flite=textfile={text}:voice=slt", "-ar", str(rate), str(raw))
        with wave.open(str(raw), "rb") as f:
            seconds = f.getnframes() / f.getframerate()
        tempo = max(.89, seconds / (stop - start - .34))
        run("ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
            f"atempo={tempo:.5f},highpass=f=85,lowpass=f=7000,volume=1.18",
            "-ar", str(rate), str(fitted))
        with wave.open(str(fitted), "rb") as f:
            samples = array("h", f.readframes(f.getnframes()))
        offset = round((start + .16) * rate)
        limit = round((stop - .03) * rate) - offset
        samples = samples[:limit]
        pcm[offset:offset + len(samples)] = samples
    with wave.open(str(WORK / "Narration.wav"), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())


def scene_index(t):
    return next((i for i, row in enumerate(STORY) if t < row[1]), 6)


def hop(track, t):
    i = min(len(track) - 2, max(0, int(t)))
    p = smooth(t - i)
    return tuple(mix(a, b, p) for a, b in zip(track[i], track[i + 1]))


def arrow(draw, points, color, width):
    draw.line(points, fill=color, width=width, joint="curve")
    x, y = points[-1]
    a, b = points[-2]
    theta = math.atan2(y - b, x - a)
    length = max(11, width * 3)
    side = .54
    draw.polygon([(x, y), (x - length * math.cos(theta - side), y - length * math.sin(theta - side)),
                  (x - length * math.cos(theta + side), y - length * math.sin(theta + side))], fill=color)


def wrapped(draw, phrase, limit, typeface):
    lines, line = [], ""
    for word in phrase.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=typeface) > limit:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


@lru_cache
def inputs():
    capsule = Image.open(WORK / "Capsule.png").convert("RGBA")
    figure = Image.open(WORK / "Fig4_Reference.png").convert("RGB")
    figure.thumbnail((1120, 720), Image.Resampling.LANCZOS)
    return capsule, figure


def frame(t):
    capsule, figure = inputs()
    i = scene_index(t)
    _, _, title, subheading, _, _ = STORY[i]
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)
    if t >= 81:
        title = "Hydrogen removal without metallurgical bonding"
        subheading = "Proposed gas-phase-mediated hydrogen-transfer pathway"
    if i == 0 and t >= 4:
        subheading = "Can hydrogen move between metals without metallurgical bonding?"
    draw.text((96, 56), title, fill=INK, font=font(49 if t >= 81 else 58, True))
    draw.text((100, 136), subheading, fill=MUTED, font=font(28))
    draw.rounded_rectangle((1650, 67, 1824, 111), radius=22, fill=(231, 239, 244))
    draw.text((1737, 89), f"{i+1:02} / 07", fill=MUTED, font=font(22, True), anchor="mm")
    draw.line((96, 185, 1824, 185), fill=LINE, width=2)

    if t >= 84:
        canvas.paste(figure, ((W - figure.width) // 2, 195))
    else:
        fx, fy, zoom, degrees = camera(t)
        theta = math.radians(degrees)
        c, s = math.cos(theta), math.sin(theta)
        # A gentle projected change of view keeps the exact Fig. 4 vector silhouette.
        foreshorten = mix(.92, 1, smooth(t / 6)) if i == 0 else 1
        x0, y0 = 960, mix(352, 318, smooth((zoom-1.67)/5))

        def project(x, y):
            return (x0 + zoom * (c * (x - fx) * foreshorten - s * (y - fy)),
                    y0 + zoom * (s * (x - fx) * foreshorten + c * (y - fy)))

        sx = 2 / (zoom * foreshorten)
        sy = 2 / zoom
        mapped = capsule.transform(
            (W, 735), Image.Transform.AFFINE,
            (c*sx, s*sx, AX + 2*fx - c*sx*x0 - s*sx*y0,
             -s*sy, c*sy, AY + 2*fy + s*sy*x0 - c*sy*y0),
            Image.Resampling.BILINEAR)
        visual = Image.new("RGB", (W, 735), BG)
        visual.paste(mapped, (0, 0), mapped)
        scene = ImageDraw.Draw(visual)

        def atom(x, y, radius=4.7):
            a, b = project(x, y)
            r = max(5, radius * zoom)
            scene.ellipse((a-r, b-r, a+r, b+r), fill=BLUE, outline=(53, 95, 123), width=max(1, round(r/9)))
            d = r * .27
            scene.ellipse((a-r*.44-d, b-r*.42-d, a-r*.44+d, b-r*.42+d), fill=(113, 157, 181))

        def molecule(x, y, angle=0, separation=16, bond=True, radius=4.7):
            dx, dy = math.cos(angle) * separation/2, math.sin(angle) * separation/2
            if bond:
                scene.line([project(x-dx, y-dy), project(x+dx, y+dy)],
                           fill=BLUE, width=max(3, round(zoom*1.8)))
            atom(x-dx, y-dy, radius)
            atom(x+dx, y+dy, radius)

        def callout(x, y, text, side):
            a, b = project(x, y)
            b2 = b + 62
            a2 = a + side * 61
            scene.line([(a, b), (a2, b2), (a2+side*28, b2)], fill=MUTED, width=2)
            scene.ellipse((a-4,b-4,a+4,b+4), fill=MUTED)
            scene.text((a2+side*36, b2), text, fill=INK, anchor="lm" if side>0 else "rm", font=font(27,True))

        if i == 0:
            if t > 1.2:
                callout(-148, 44, "Zr-2.5Nb donor", -1)
            if t > 3:
                callout(149, 49, "Y getter", 1)
        if i in (1, 2, 3):
            if i in (1, 2):
                # Lattice dots indicate host material; they are not a crystal structure model.
                for row, y in enumerate((14, 23, 32, 39)):
                    for x in range(-172-(row*4), -55-(row*4), 12):
                        a, b = project(x, y)
                        radius = zoom * .84
                        scene.ellipse((a-radius, b-radius, a+radius, b+radius), fill=(119, 123, 125))
            if i == 1:
                for k, (x,y) in enumerate([(-158,32),(-133,22),(-110,34),(-91,24),(-67,18)]):
                    atom(x+1.5*math.sin(t*1.3+k), y+1.2*math.sin(t+k))
            if i == 2:
                paths = [
                    [(-157,32),(-146,24),(-151,31),(-139,35),(-129,26),(-132,19),(-120,16),(-115,15)],
                    [(-81,32),(-94,28),(-98,33),(-90,25),(-100,29),(-93,20),(-91,17),(-90,15)],
                    [(-132,31),(-124,35),(-116,29),(-127,24),(-130,32),(-119,37),(-120,30),(-125,34)]]
                for k, path in enumerate(paths):
                    atom(*hop(path, (t-23) * .65 - k*.28))
            if i == 3:
                p = smooth((t-37.5)/3.6)
                if t < 41.1:
                    atom(mix(-115,-111,p),mix(15,4,p))
                    atom(mix(-90,-97,p),mix(15,4,p))
                else:
                    p = smooth((t-41.1)/6.9)
                    molecule(mix(-104,-57,p),mix(4,-38,p),mix(0,.25,p),mix(14,16,p))
        if i == 4:
            p = (t-48)/12
            for j, lag in enumerate((0,.14,.28)):
                u = max(0,p-lag)
                x = -57+191*u - 17*j
                y = -36+9*j + 6*math.sin(u*9+j*2)
                molecule(x,y,.45*math.sin(u*7+j))
            points = [project(x, -55 - 9*math.sin((x+23)/125*math.pi)) for x in range(-23,103,5)]
            arrow(scene, points, (113, 150, 172), 3)
        if i == 5:
            p = smooth((t-60)/6)
            if t < 66:
                molecule(mix(109,108,p),mix(-28,12,p),0)
            else:
                p = smooth((t-66)/4.5)
                molecule(108,mix(12,15,p),0,mix(16,26,p),bond=False)
        if i == 6:
            p=smooth((t-72)/4)
            atom(mix(95,108,p),mix(15,24,p),mix(4.7,3.2,p))
            atom(mix(121,137,p),mix(15,32,p),mix(4.7,3.2,p))
            if t >= 81:
                scene.text((960, 710), "Zr-2.5Nb  →  H₂ in shared atmosphere  →  Y getter",
                           font=font(32,True), fill=INK, anchor="mm")
        if t >= 83:
            closing = Image.new("RGB", (W, 735), BG)
            closing.paste(figure, ((W - figure.width) // 2, 9))
            visual = Image.blend(visual, closing, smooth(t-83))
        canvas.paste(visual, (0, 186))

    draw.rectangle((0, 923, W, H), fill=(240, 245, 248))
    draw.line((96, 923, 1824, 923), fill=LINE, width=2)
    phrase = next(s for a,b,s in time_groups() if a <= t < b)
    lines = wrapped(draw, phrase, 1580, font(35))
    for n, line in enumerate(lines):
        draw.text((960, 984 + n*44 - (len(lines)-1)*22), line, fill=INK, anchor="mm", font=font(35))
    draw.rounded_rectangle((96, 1045, 1824, 1051), radius=3, fill=LINE)
    draw.rounded_rectangle((96, 1045, max(102,96+1728*t/90), 1051), radius=3, fill=BLUE)
    return canvas


def render(path, start, stop, preview=False):
    if preview:
        size = (960,540)
    else:
        size = (W,H)
    process = subprocess.Popen([
        "ffmpeg","-v","error","-y","-threads","4","-f","rawvideo","-pixel_format","rgb24",
        "-video_size",f"{size[0]}x{size[1]}","-framerate",str(FPS),"-i","-","-an",
        "-c:v","libx264","-threads","4","-preset","fast","-crf","17","-pix_fmt","yuv420p",
        "-movflags","+faststart",str(path)
    ], stdin=subprocess.PIPE)
    with process.stdin as pipe:
        for f in range(round(start*FPS), round(stop*FPS)):
            image = frame(f / FPS)
            if preview:
                image = image.resize(size, Image.Resampling.BILINEAR)
            pipe.write(image.tobytes())
            if f % 300 == 0:
                print(f"Rendered through {f/FPS:.0f}s", flush=True)
    if process.wait():
        raise RuntimeError("FFmpeg video encoding failed")


def mux():
    silent = OUT / f"{NAME}_Silent.mp4"
    audio = WORK / "Narration.wav"
    narrated = OUT / f"{NAME}_Narrated.mp4"
    run("ffmpeg","-v","error","-y","-i",str(silent),"-i",str(audio),"-c:v","copy",
        "-af","loudnorm=I=-18:LRA=6:TP=-2","-c:a","aac","-b:a","160k",
        "-movflags","+faststart",str(narrated))
    final = OUT / f"{NAME}_1080p.mp4"
    import shutil
    shutil.copyfile(narrated, final)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["prepare","preview","render","mux","stills"])
    args = parser.parse_args()
    if args.mode == "prepare":
        assets()
        write_documents()
        narration()
    elif args.mode == "preview":
        render(OUT / "Mechanism_Animation_Preview.mp4", 45, 57, preview=True)
    elif args.mode == "render":
        render(OUT / f"{NAME}_Silent.mp4", 0, 90)
    elif args.mode == "mux":
        mux()
    elif args.mode == "stills":
        times = [2, 8, 11, 17, 25, 32, 38, 42, 46, 51, 57, 63, 68, 74, 80, 85, 89]
        contact = Image.new("RGB", (1440, 270*math.ceil(len(times)/3)), (255,255,255))
        for index, t in enumerate(times):
            shot=frame(t).resize((480,270),Image.Resampling.LANCZOS)
            ImageDraw.Draw(shot).text((471, 7), f"{t}s", fill=MUTED, font=font(10), anchor="ra")
            contact.paste(shot,(480*(index%3),270*(index//3)))
        contact.save(OUT / "Mechanism_Animation_Review.png")


if __name__ == "__main__":
    main()
