"""Draws the layers of the scenes (scripts/art.py): run it again after a change, then commit the pictures.

CHROMIUM_PATH=/usr/bin/google-chrome python3 scripts/art.py
"""

import os
import random
from pathlib import Path

K = "#202024"


def P(d, f="none", s=K, w=2, x=""):
    return (
        f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {x}/>'
    )


def R(x, y, w, h, f, s=K, sw=2, rx=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>'


def C(x, y, r, f, s=K, sw=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>'


def bin_(x, y, c, k=1):
    return (
        f'<g transform="translate({x} {y}) scale({k})">'
        + P("M-11 -32H11L8.500 0H-8.500Z", c)
        + R(-13.5, -38, 27, 7, c, rx=2)
        + P("M-6 -38v-3h12v3")
        + P("M-4 -25L-3 -6M4 -25L3 -6", w=1.6)
        + C(-6, 1, 3.6, K)
        + C(6, 1, 3.6, K)
        + "</g>"
    )


def pine(x, y, k, snow, c="#3f7a50"):
    s = f'<g transform="translate({x} {y}) scale({k})">' + R(-4, -10, 8, 12, "#6b4a34")
    for a, b, w in ((-10, -38, 24), (-28, -56, 19), (-46, -74, 13)):
        s += P(
            f"M0 {b}L{w} {a}Q{w * 0.6} {a - 4} {w * 0.45} {a}Q{w * 0.2} {a - 4} 0 {a}Q{-w * 0.2} {a - 4} {-w * 0.45} {a}Q{-w * 0.6} {a - 4} {-w} {a}Z",
            c,
        )
        s += P(f"M{w * 0.15} {b + 12}L{w * 0.55} {a - 6}M{w * 0.05} {b + 18}L{w * 0.2} {a - 6}", w=1.4)
        if snow:
            s += P(
                f"M0 {b}L{-w * 0.9} {a - 2}Q{-w * 0.55} {a - 9} {-w * 0.35} {a - 5}Q{-w * 0.1} {b + 17} {w * 0.12} {b + 9}Z",
                "#fff",
                w=1.6,
            )
    return s + "</g>"


def cloud(x, y, k, f="#fff"):
    return (
        f'<g transform="translate({x} {y}) scale({k})">'
        + P("M-40 14a13 13 0 0 1 2-26a20 20 0 0 1 36-10a16 16 0 0 1 28 9a13.500 13.500 0 0 1 10 27Z", f, w=2 / k)
        + P("M-26 7h22M4 7h18M-14 1h16", w=1.4 / k)
        + "</g>"
    )


def scene(W=800, H=210, *, sky="", night=False, snow=False, land=True, front="", scale=2):
    rnd = random.Random(4)
    G = H - 24
    o = ""
    X = W - 800
    if sky == "night":
        for _ in range(int(W / 13)):
            x, y = rnd.uniform(6, W - 6), rnd.uniform(6, H * 0.55)
            k = rnd.choice((1.2, 1.2, 1.8, 3))
            if x < X + 270 and y < 112:
                continue
            o += f'<rect x="{x:.0f}" y="{y:.0f}" width="{k * 1.2:.1f}" height="{k * 1.2:.1f}" fill="#fff"/>'
        o += (
            f'<g transform="translate({X + 385} 40)">'
            + P("M6 -22a23 23 0 1 0 17 33a19 19 0 0 1 -17 -33Z", "#debe26")
            + "</g>"
        )
    elif sky == "sun":
        o += (
            f'<g transform="translate({X + 392} 48)">'
            + C(0, 0, 21, "#debe26")
            + "".join(
                f'<g transform="rotate({a})">' + P("M0 -28v-9" if a % 45 == 0 else "M0 -28v-5", w=2.4) + "</g>"
                for a in range(0, 360, 22 if 0 else 45)
            )
            + "".join(f'<g transform="rotate({a + 22.5})">' + P("M0 -28v-4", w=2.4) + "</g>" for a in range(0, 360, 45))
            + "</g>"
        )
        o += cloud(X + 455, 34, 0.62) + "".join(
            P(f"M{a} {b}q5 -6 8 0q4 -6 8 0", "none", K, 1.8) for a, b in ((X + 520, 26), (X + 546, 18), (X + 566, 30))
        )
    elif sky:
        f = "#c9cace" if sky == "dark" else "#fff"
        o += cloud(X + 400, 44, 1.15, f) + cloud(X + 500, 28, 0.72, f) + cloud(X + 300, 30, 0.6, f)
    if land:
        # collines, village au loin
        hill = "#ffffff" if snow else ("#8fae86")
        h2 = "#f4f4f0" if snow else "#b9c9a4"
        if night:
            hill, h2 = ("#c4cbd6", "#93a3bd") if snow else ("#2f5c48", "#22395c")
        o += P(
            f"M-5 {G - 34}Q{W * 0.12} {G - 62} {W * 0.26} {G - 40}T{W * 0.5} {G - 46}T{W * 0.76} {G - 58}T{W + 5} {G - 36}V{H}H-5Z",
            h2,
        )
        for k in range(9):
            x = W * 0.05 + k * W * 0.052 + rnd.uniform(-4, 4)
            if W * 0.12 < x < W * 0.27 or X + 215 < x < X + 320:
                continue
            o += P(
                f"M{x:.0f} {G - 60 + rnd.uniform(10, 16):.0f}l7 18h-14z", "#3f7a50" if not night else "#1d3d33", w=1.4
            )
        vx = W * 0.19
        o += (
            f'<g transform="translate({vx:.0f} {G - 40})">'
            + "".join(
                R(x, -12, 16, 14, "#fff" if not night else "#d8d2b0", sw=1.6)
                + P(f"M{x - 3} -12l11 -9l11 9Z", "#a82c24" if not snow else "#fff", w=1.6)
                + R(x + 5, -8, 5, 5, K if not night else "#debe26", sw=0)
                for x in (-38, -16, 26, 46)
            )
            + R(6, -26, 13, 28, "#fff" if not night else "#d8d2b0", sw=1.6)
            + P("M4 -26L12.500 -40L21 -26Z", "#26569a" if not night else K, w=1.6)
            + P("M12.500 -40v-6M9.500 -44h6", w=1.6)
            + C(12.5, -17, 3, "#fff", sw=1.4)
            + "</g>"
        )
        o += P(f"M-5 {G - 14}Q{W * 0.2} {G - 34} {W * 0.45} {G - 20}T{W + 5} {G - 26}V{H}H-5Z", hill)
        for k in range(26):
            x = rnd.uniform(8, X + 330)
            y = G - 10 + rnd.uniform(0, 8)
            o += P(f"M{x:.0f} {y:.0f}q3 -4 6 0" if snow else f"M{x:.0f} {y:.0f}l2 -5M{x + 4:.0f} {y:.0f}l1 -4", w=1.3)
        # barriere a gauche de la maison

        o += (
            pine(X + 284, G - 6, 1.22, snow)
            + pine(X + 251, G - 5, 0.8, snow)
            + pine(X + 768, G - 7, 1.5, snow)
            + pine(X + 716, G - 7, 0.8, snow)
        )
        # maison
        wall = "#e8e7e0" if not night else "#cfc9a4"
        win = "#7fa3c9" if not night else "#f0cf30"
        roof = "#a82c24"
        hx, hy = X + 440, G - 2

        def wn(x, y, w=22, h=26):
            return (
                R(x - 10, y - 1, 8, h + 2, "#26569a")
                + R(x + w + 2, y - 1, 8, h + 2, "#26569a")
                + P(
                    f"M{x - 9} {y + 6}h6M{x - 9} {y + 12}h6M{x - 9} {y + 18}h6M{x + w + 3} {y + 6}h6M{x + w + 3} {y + 12}h6M{x + w + 3} {y + 18}h6",
                    "none",
                    "#fff",
                    1.2,
                )
                + R(x, y, w, h, win)
                + P(f"M{x + w / 2} {y}v{h}M{x} {y + h * 0.45}h{w}")
                + R(x - 3, y + h, w + 6, 4, "#fff", sw=1.6)
                + (
                    P(f"M{x - 4} {y + h - 1}q4 -4 8 -2t8 -1t8 0t10 3z", "#fff", w=1.4)
                    if snow
                    else P(f"M{x} {y + h}q2 -7 5 0q2 -8 6 0q3 -8 6 0q2 -6 5 0", "#a82c24", w=1.4)
                )
            )

        h = f'<g transform="translate({hx} {hy})">'
        h += (
            R(196, -128, 22, 44, "#b8674f")
            + P("M196 -118h22M196 -108h22M196 -98h22M203 -128v10M211 -118v10M203 -108v10", w=1.2)
            + R(192, -133, 30, 7, "#e8e7e0")
        )
        h += P("M206 -139c-9 -9 7 -13 0 -23c-6 -8 8 -11 5 -20", "none", K if not night else "#fff", 2.2) + P(
            "M213 -141c-5 -7 9 -11 4 -20", "none", K if not night else "#fff", 1.8
        )
        h += R(0, -66, 240, 66, wall) + P("M-14 -62L30 -112H212L254 -62Z", roof)
        if not snow:
            h += "".join(
                P(f"M{26 - 10 * k} {-108 + 11 * k}H{215 + 9 * k}", "none", K, 1.2)
                + "".join(
                    P(f"M{x} {-108 + 11 * k}v11", "none", K, 1.1)
                    for x in range(30 - 10 * k + (k % 2) * 8, int(212 + 9 * k), 16)
                )
                for k in range(4)
            )
        else:
            h += P(
                "M-16 -61L30 -114H212L256 -61q-6 6 -13 0q-9 9 -18 1q-10 7 -20 0q-12 9 -24 0q-12 8 -24 0q-12 9 -26 0q-12 8 -24 0q-12 9 -26 0q-12 8 -22 0q-12 9 -24 0q-12 8 -24 0q-8 6 -13 0Z",
                "#fff",
            ) + P("M40 -98h26M96 -88h40M160 -100h24M60 -76h18M186 -78h22", w=1.3)
        # lucarne
        h += (
            P("M98 -66V-94L120 -112L142 -94V-66Z", wall)
            + P("M92 -91L120 -116L148 -91", "none", K, 6)
            + P("M92 -91L120 -116L148 -91", "none", "#fff" if snow else roof, 3)
            + R(110, -92, 20, 20, win)
            + P("M120 -92v20M110 -82h20")
        )
        h += wn(26, -48) + wn(182, -48)
        h += P("M58 -112v-24M50 -124h16M58 -130l0 0", w=2) + P(
            "M48 -137q3 -9 10 -6l6 -7l1 6q5 1 4 6q-8 7 -21 1z", "#debe26", w=1.4
        )
        h += P("M29 -22q-1 -11 6 -12l1 -5l3 3h3l3 -3l1 7q-1 4 -4 4q2 4 1 6z", K, w=1)
        h += P("M10 0q-3 -16 3 -28t-2 -24M10 -12q7 -4 8 -10M12 -30q-7 -4 -7 -10", "none", "#3a764c", 2.4) + "".join(
            C(x, y, 2.6, "#3a764c", sw=1)
            for x, y in ((8, -8), (14, -17), (11, -24), (15, -33), (8, -40), (12, -50), (17, -22), (5, -39))
        )
        # pierres d'angle
        h += "".join(
            R(1, -12 - 13 * k, 9 if k % 2 else 13, 8, "#d2cfc0", sw=1.3)
            + R(239 - (9 if k % 2 else 13), -12 - 13 * k, 9 if k % 2 else 13, 8, "#d2cfc0", sw=1.3)
            for k in range(4)
        )
        # porche et porte
        h += (
            P("M88 -50L120 -66L152 -50Z", roof if not snow else "#fff")
            + P("M94 -50V0M146 -50V0", "none", K, 5)
            + P("M94 -50V0M146 -50V0", "none", "#fff", 2.2)
        )
        h += (
            R(106, -44, 28, 44, "#3a764c")
            + R(110, -40, 9, 14, win, sw=1.4)
            + R(121, -40, 9, 14, win, sw=1.4)
            + R(110, -21, 20, 15, "#3a764c", sw=1.4)
            + C(130, -20, 1.8, "#debe26", sw=1)
            + R(100, -3, 40, 5, "#c9c7ba")
        )
        h += P("M152 -36v5M149 -31h7l-1.500 9h-4z", "#debe26", w=1.5)
        h += "".join(
            R(x, -12, 14, 10, "#b8674f", sw=1.6) + P(f"M{x - 1} -12q0 -13 8 -13t8 13z", "#3a764c", w=1.6)
            for x in (72, 154)
        )
        # chat, buches
        h += "".join(
            C(214 + k * 9 - (j * 4.5 if j % 2 else 0), -5 - j * 8, 4.4, "#c99a63", sw=1.4)
            + C(214 + k * 9 - (j * 4.5 if j % 2 else 0), -5 - j * 8, 1.4, "none", sw=1)
            for j in range(2)
            for k in range(3 - j * 0)
        )
        h += "</g>"
        o += h
        # barriere, portillon, boite aux lettres
        for a, b in ((X + 352, X + 434), (X + 684, W + 4)):
            o += P(f"M{a} {G - 19}H{b}M{a} {G - 8}H{b}", "none", K, 4) + P(
                f"M{a} {G - 19}H{b}M{a} {G - 8}H{b}", "none", "#fff", 1.6
            )
            x = a + 4
            while x < b:
                o += P(f"M{x - 3.500} {G + 2}V{G - 23}L{x} {G - 28}L{x + 3.500} {G - 23}V{G + 2}Z", "#fff", w=1.6)
                x += 12
        # sol
        o += f'<rect x="-2" y="{G}" width="{W + 4}" height="26" fill="{"#fff" if snow else "#b9b6aa"}" stroke="{K}" stroke-width="2"/>'
        if snow:
            for k in range(int(W / 26)):
                o += P(
                    f"M{k * 26 + rnd.uniform(0, 12):.0f} {G + rnd.uniform(8, 18):.0f}h{rnd.uniform(5, 11):.0f}", w=1.4
                )
            o += P(f"M-2 {G}H{W + 2}", w=2.4)
        else:
            for j in range(2):
                for k in range(-1, int(W / 30) + 1):
                    o += P(f"M{k * 30 + 15 * j} {G + j * 12}v12", "none", K, 1.3)
            o += P(f"M0 {G + 12}H{W}", w=1.3)
        mx = X + 334
        o += (
            P(f"M{mx} {G + 6}V{G - 22}", "none", K, 5)
            + P(f"M{mx - 12} {G - 22}v-10a7 7 0 0 1 7 -7h15a7 7 0 0 1 7 7v10z", "#26569a")
            + P(f"M{mx - 5} {G - 22}v-10a7 7 0 0 0 -7 -7", "none", K, 1.4)
            + P(f"M{mx + 8} {G - 34}v-9h7v5h-7", "#a82c24", w=1.5)
        )
        lx = X + 698
        o += (
            P(f"M{lx} {G + 8}V{G - 62}", "none", K, 4)
            + P(f"M{lx - 5} {G + 8}h10", w=4)
            + P(f"M{lx - 7} {G - 62}h14l3 -15h-20z", "#f0cf30" if night else "#fff", w=2)
            + P(f"M{lx - 12} {G - 77}h24l-12 -9z", K)
        )
        if night:
            o += "".join(
                P(f"M{lx + a} {G - 70 + b}l{c} {d}", "none", "#debe26", 2)
                for a, b, c, d in ((-16, 0, -7, 2), (16, 0, 7, 2), (-14, -13, -6, -5), (14, -13, 6, -5))
            )
        if not snow:
            bx = X + 728
            o += "".join(C(bx + q, G - 1, 10.5, "none", sw=2.4) + C(bx + q, G - 1, 1.6, K) for q in (0, 31)) + P(
                f"M{bx} {G - 1}L{bx + 9} {G - 19}H{bx + 25}L{bx + 14} {G - 1}ZM{bx + 9} {G - 19}L{bx + 14} {G - 1}M{bx + 31} {G - 1}L{bx + 24} {G - 24}h5M{bx + 8} {G - 23}h-5h9",
                "none",
                "#a82c24" if not night else "#debe26",
                2.4,
            )
        else:
            nx = X + 732
            o += (
                C(nx, G - 8, 12, "#fff")
                + C(nx, G - 26, 8.5, "#fff")
                + P(f"M{nx - 9} {G - 33}h18M{nx - 6} {G - 34}v-10h12v10z", K)
                + P(f"M{nx - 8} {G - 19}q8 4 16 0M{nx + 4} {G - 18}v8", "none", "#a82c24", 3.4)
                + P(f"M{nx} {G - 26}l9 2l-9 1z", "#debe26", w=1.2)
                + C(nx - 3, G - 28, 1.2, K, sw=0)
                + C(nx + 3, G - 28, 1.2, K, sw=0)
                + C(nx, G - 7, 1.3, K, sw=0)
                + C(nx, G - 2, 1.3, K, sw=0)
            )
    if front == "rain":
        o += "".join(
            P(f"M{x} {G + 14}q14 -7 28 0q-14 6 -28 0z", "#7fa3c9", w=1.4) for x in (X + 500, X + 590, X + 120, X + 20)
        )
        for _ in range(int(W / 9)):
            x, y = rnd.uniform(X + 230, W), rnd.uniform(62, G)
            o += P(f"M{x:.0f} {y:.0f}l-4 11", "none", "#26569a", 2)
    if front == "snow":
        for _ in range(int(W / 7)):
            x, y = rnd.uniform(X + 290, W), rnd.uniform(8, G - 2)
            o += C(round(x), round(y), rnd.choice((2, 2.6, 3.4)), "#fff", sw=1.2)
    return svg(o, W, H, scale)


def svg(o, W, H, scale):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * scale:.0f}" height="{H * scale:.0f}" viewBox="0 0 {W} {H}">{o}</svg>',
        round(W * scale),
        round(H * scale),
    )


def poster(W, night, snow, col):
    """The hill, the firs and the small house at the foot of the big figure (transparent above)."""
    H = 150
    G = H - 34
    hc = "#fff" if snow else ("#8fae86" if col else "#3a3a3d")
    st = K if snow or col else "#e8e7e0"
    o = P(f"M-5 {G - 14}Q{W * 0.25} {G - 44} {W * 0.55} {G - 20}T{W + 5} {G - 26}V{H + 5}H-5Z", hc, st, 3)
    o += pine(W * 0.1, G - 10, 1.05, snow) + pine(W * 0.24, G - 6, 0.7, snow) + pine(W * 0.93, G - 10, 1.25, snow)
    x = W * 0.62
    y = G - 4
    w = "#f0cf30" if night and col else "#7fa3c9"
    o += R(x + 38, y - 62, 10, 20, "#b8674f") + P(
        f"M{x + 43} {y - 66}q-8 -8 0 -14t2 -14", "none", "#fff" if night or not col else K, 2.4
    )
    o += R(x - 4, y - 32, 62, 34, "#e8e7e0") + P(
        f"M{x - 12} {y - 30}L{x + 8} {y - 58}H{x + 46}L{x + 66} {y - 30}Z", "#fff" if snow else "#a82c24"
    )
    o += (
        R(x + 3, y - 24, 14, 13, w)
        + P(f"M{x + 10} {y - 24}v13M{x + 3} {y - 18}h14", w=1.4)
        + R(x + 22, y - 22, 12, 24, "#3a764c")
        + R(x + 40, y - 24, 13, 13, w)
        + P(f"M{x + 46.5} {y - 24}v13M{x + 40} {y - 18}h13", w=1.4)
    )
    o += P(
        f"M-5 {G + 4}Q{W * 0.4} {G - 14} {W + 5} {G + 8}V{H + 5}H-5Z",
        "#fff" if snow else ("#3a764c" if col else "#202024"),
        st,
        3,
    )
    return svg(o, W, H, 2)


def main():
    from PIL import Image
    from playwright.sync_api import sync_playwright

    out = Path(__file__).parent.parent / "custom_components/epaper/draw/assets/art"
    jobs = {}
    for sky in ("sun", "cloud", "dark", "night"):
        jobs[f"sky-{sky}"] = scene(sky=sky, land=False)
    for front in ("rain", "snow"):
        jobs[f"front-{front}"] = scene(land=False, front=front)
    for night in (False, True):
        for snow in (False, True):
            n = ("night" if night else "day") + ("-snow" if snow else "")
            jobs[f"land-{n}"] = scene(night=night, snow=snow)
            jobs[f"wide-{n}"] = scene(W=1474, night=night, snow=snow, scale=1.4)
            for W in (300, 480):
                for col in (True, False):
                    jobs[f"poster-{W}-{n}-{'colour' if col else 'mono'}"] = poster(W, night, snow, col)
    jobs["bin"] = svg(bin_(20, 44, "#fff", 1), 40, 49, 14)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for name, (s, w, h) in jobs.items():
            g = b.new_page(viewport={"width": w, "height": h})
            g.set_content(f'<body style="margin:0;background:transparent">{s}')
            f = out / f"{name}.png"
            g.screenshot(path=str(f), omit_background=True)
            g.close()
            Image.open(f).convert("RGBA").quantize(128, method=Image.Quantize.FASTOCTREE).save(f, optimize=True)
        b.close()


if __name__ == "__main__":
    main()
