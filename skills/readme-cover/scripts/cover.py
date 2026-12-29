#!/usr/bin/env python3
"""README covers: print art prompts, then typeset real fonts over the text-free art.

  cover.py prompts covers.json [id ...]        print one image prompt per item
  cover.py render  covers.json --art DIR --out DIR [--social] [id ...]
  cover.py sheet   OUT_DIR sheet.jpg           contact sheet of rendered covers

Needs: pip install pillow playwright && playwright install chromium
"""
import argparse, asyncio, hashlib, html, json, re, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets/fonts"
CACHE = Path.home() / ".cache/readme-cover-fonts"
PAPER = "#FAF8F2"
W, H = 1000, 500            # card in CSS px, rendered at 2x
ART_H, TOP = 563, 31        # 16:9 art, trimmed evenly to 2:1
CJK_URL = "https://raw.githubusercontent.com/MavCui/Blog-Color-Skill/16a848c01ec8f80cb6a69066f480287a25063845/assets/fonts/"
CJK_FONTS = {
    "SourceHanSerifSC-SemiBold.otf": "faf16caeaf207e1926e01af8d9f1a8e71b0e9d8f51bf3b5d9a78f9f30e7e3e31",
    "SourceHanSansSC-Medium.otf": "1df61d31687d04fd2f928a3bb6ca6cd61f0e988cc267cf317f32406edbb49f70",
}
CJK = re.compile(r"[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")

PROMPT = """A very wide editorial cover illustration in 16:9, in the manner of a two-colour art print. Image 1 is a style reference ONLY for its printing technique: crisp engraved hatching, slightly dry ink on warm off-white paper, bold graphic silhouette with large areas of clean paper. Do not reuse its subject, layout or colours.

Subject: {subject}

Composition: the subject is one large, instantly readable object filling the right 58% of the frame, and may crop boldly at the top, right and bottom edges. The left 42% is completely empty paper, reserved for a title that will be added later. No frame, no border, no ground texture running into the empty area.

Ink: exactly two inks on plain {paper} paper. {ink_name} {ink} carries about 85% of the drawing. {accent_name} {accent} appears only where the subject says so. Tone comes from engraved line density, never from gradients or a third colour.

Strictly no text, letters, numbers, logos, signatures or watermark anywhere. Not a 3D render, not a photograph, not a mockup, no aged-paper stains."""


def load(path, only):
    items = json.loads(Path(path).read_text(encoding="utf-8"))["items"]
    unknown = set(only) - {i["id"] for i in items}
    if unknown:
        sys.exit(f"Unknown id: {', '.join(sorted(unknown))}")
    return [i for i in items if not only or i["id"] in only]


def cjk_font(name):
    """Source Han is too large to bundle, so fetch it once and verify it."""
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {name} ...", file=sys.stderr)
        data = urllib.request.urlopen(CJK_URL + name, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != CJK_FONTS[name]:
            sys.exit(f"Checksum mismatch for {name}")
        path.write_bytes(data)
    return path


def luminance(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(h):
    return (luminance(PAPER) + .05) / (luminance(h) + .05)


def css(needs_cjk):
    face = lambda fam, p, extra="": f"@font-face{{font-family:{fam};src:url('{p.as_uri()}');{extra}}}"
    out = [face("B", FONTS / "BodoniModa.ttf", "font-weight:400 900"),
           face("C", FONTS / "CormorantGaramond-Italic.ttf", "font-weight:300 700"),
           face("M", FONTS / "IBMPlexMono-Regular.ttf")]
    if needs_cjk:
        out += [face("S", cjk_font("SourceHanSerifSC-SemiBold.otf")),
                face("SS", cjk_font("SourceHanSansSC-Medium.otf"))]
    # opsz is pinned low: at display size Bodoni's hairlines vanish once GitHub scales the image down.
    return "\n".join(out) + f"""
*{{margin:0;box-sizing:border-box}}body{{background:transparent}}
#c{{width:{W}px;height:{H}px;position:relative;overflow:hidden;border-radius:12px;background:{PAPER}}}
#a{{position:absolute;top:-{TOP}px;width:{W}px;height:{ART_H}px}}
.l{{position:absolute;left:52px;white-space:nowrap;font:15px/1 M,SS}}
#k{{top:46px;letter-spacing:.05em}}#f{{bottom:44px;letter-spacing:.03em}}
#m{{position:absolute;left:52px;top:0;height:{H}px;display:flex;flex-direction:column;justify-content:center;padding-top:4px}}
#t{{font-family:B,S;font-weight:600;font-optical-sizing:none;font-variation-settings:'opsz' 22;letter-spacing:-.022em;line-height:.98;margin-left:-3px}}
#t span{{display:block;white-space:nowrap;width:max-content}}
#t .z{{line-height:1.12;margin-top:6px;letter-spacing:.02em;font-size:.86em}}
#s{{white-space:pre;margin-top:24px;width:max-content;font:600 32px/1.12 C}}
#s.z{{font:25px/1.48 S;letter-spacing:.02em}}"""


# Finds the first inked pixel in every row, then shrinks the title until it clears the drawing.
FIT = """async([shift,top,min,max])=>{await document.fonts.ready;const i=document.getElementById('a');await i.decode();
i.style.left=shift+'px';const c=document.createElement('canvas');c.width=1000;c.height=563;const g=c.getContext('2d',{willReadFrequently:true});
g.fillStyle='#FAF8F2';g.fillRect(0,0,1000,563);g.drawImage(i,shift,0,1000,563);const d=g.getImageData(0,0,1000,563).data;
const left=y=>{for(let x=30;x<1000;x++){let n=0;for(let q=0;q<3;q++){const p=((y+top)*1000+Math.min(999,x+q))*4;if(Math.min(d[p],d[p+1],d[p+2])<205)n++}if(n>=2)return x}return 1000};
const L=[...Array(500).keys()].map(left);const R=e=>e.getBoundingClientRect();
const gap=e=>{const r=R(e);let m=1e4;for(let y=Math.max(0,r.top|0);y<Math.min(499,r.bottom);y++)m=Math.min(m,L[y]-r.right);return Math.round(m)};
const $=x=>document.getElementById(x),t=$('t');let s=max;
for(;s>min;s--){t.style.fontSize=s+'px';if([...t.children].every(e=>gap(e)>=22&&R(e).right<620))break}
return {size:s,title:Math.min(...[...t.children].map(gap)),kicker:gap($('k')),tagline:gap($('s')),footer:gap($('f')),
above:Math.round(R(t).top-R($('k')).bottom),below:Math.round(R($('f')).top-R($('s')).bottom)}}"""


def page(item, lang, text, art, needs_cjk):
    esc = html.escape
    z = lambda s: "z" if CJK.search(s) else ""
    title_ink = item["accent"] if contrast(item["accent"]) >= 4.3 else item["ink"]
    fade = item.get("fade")
    mask = f"transparent {fade[0]}%,#000 {fade[1]}%" if fade else "transparent 0,#000 9%"
    spans = "".join(f'<span class="{z(x)}">{esc(x)}</span>' for x in text["title"])
    kicker = text["kicker"] if CJK.search(text["kicker"]) else text["kicker"].upper()
    return (f'<!doctype html><meta charset="utf-8"><style>{css(needs_cjk)}</style>'
            f'<div id="c" lang="{esc(lang)}" style="color:{item["ink"]}">'
            f'<img id="a" style="-webkit-mask-image:linear-gradient(90deg,{mask})" src="{art.as_uri()}">'
            f'<div id="k" class="l">{esc(kicker)}</div>'
            f'<div id="m"><div id="t" style="color:{title_ink}">{spans}</div>'
            f'<div id="s" class="{z(text["tagline"])}">{esc(text["tagline"])}</div></div>'
            f'<div id="f" class="l">{esc(text["footer"])}</div></div>')


def problems(m):
    out = []
    if m["title"] < 22: out.append("title touches the art")
    if m["size"] < 60: out.append(f"title is only {m['size']}px; split or shorten it")
    for k in ("kicker", "tagline", "footer"):
        if m[k] < 16: out.append(f"{k} touches the art")
    if m["above"] < 20 or m["below"] < 20: out.append("text block is too tall")
    return out


async def render(args):
    from PIL import Image, ImageOps
    from playwright.async_api import async_playwright
    items, art_dir, out = load(args.config, args.ids), Path(args.art), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    failed = False
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--allow-file-access-from-files"])
        tab = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for item in items:
                src = next((f for e in ("png", "webp", "jpg", "jpeg") if (f := art_dir / f"{item['id']}.{e}").exists()), None)
                if not src:
                    print(f"MISSING {item['id']}: no art in {art_dir}"); failed = True; continue
                art = tmp / "art.png"
                ImageOps.fit(Image.open(src).convert("RGB"), (2000, 1126)).save(art)
                for lang, text in item["versions"].items():
                    needs = bool(CJK.search(json.dumps(text, ensure_ascii=False)))
                    doc = tmp / "page.html"; doc.write_text(page(item, lang, text, art, needs), encoding="utf-8")
                    await tab.goto(doc.as_uri())
                    # Slide the art right only as far as the title needs.
                    for shift in ([item["shift"]] if "shift" in item else range(0, 81, 20)):
                        m = await tab.evaluate(FIT, [shift, TOP, 44, 106])
                        if m["size"] >= 72 and not problems(m): break
                    png = tmp / "shot.png"
                    await tab.locator("#c").screenshot(path=png, omit_background=True)
                    im = Image.open(png).convert("RGBA")
                    dest = out / f"{item['id']}.{lang}.webp"
                    im.save(dest, quality=90, method=6)
                    if args.social:
                        bg = Image.new("RGBA", im.size, PAPER); bg.alpha_composite(im)
                        bg.convert("RGB").resize((1280, 640), Image.LANCZOS).save(out / f"{item['id']}.{lang}.social.jpg", quality=90)
                    bad = problems(m); failed |= bool(bad)
                    print(f"{'CHECK' if bad else 'OK'} {dest.name} title={m['size']}px shift={shift} {dest.stat().st_size // 1024}KB {'; '.join(bad)}")
        await browser.close()
    sys.exit(1 if failed else 0)


def sheet(args):
    from PIL import Image
    files = sorted(Path(args.dir).glob("*.webp"))
    if not files: sys.exit("No covers found")
    cols, w, g = min(3, len(files)), 700, 14
    rows = -(-len(files) // cols)
    board = Image.new("RGB", (cols * (w + g) + g, rows * (w // 2 + g) + g), "#0d1117" if args.dark else "#ffffff")
    for n, f in enumerate(files):
        im = Image.open(f).convert("RGBA").resize((w, w // 2), Image.LANCZOS)
        board.paste(im, (g + n % cols * (w + g), g + n // cols * (w // 2 + g)), im)
    board.save(args.output, quality=90); print(args.output)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prompts"); a.add_argument("config"); a.add_argument("ids", nargs="*")
    a = sub.add_parser("render"); a.add_argument("config"); a.add_argument("ids", nargs="*")
    a.add_argument("--art", required=True); a.add_argument("--out", required=True)
    a.add_argument("--social", action="store_true", help="also write 1280x640 JPGs")
    a = sub.add_parser("sheet"); a.add_argument("dir"); a.add_argument("output"); a.add_argument("--dark", action="store_true")
    args = ap.parse_args()
    if args.cmd == "prompts":
        for i in load(args.config, args.ids):
            print(f"=== {i['id']}\n{PROMPT.format(paper=PAPER, **{k: i[k] for k in ('subject', 'ink', 'ink_name', 'accent', 'accent_name')})}\n")
    elif args.cmd == "render": asyncio.run(render(args))
    else: sheet(args)


if __name__ == "__main__":
    main()
