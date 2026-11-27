from PIL import Image, ImageDraw
S = 1024
def logo():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g = Image.new("RGBA", (S, S))
    px = g.load()
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S)
            px[x, y] = (int(79 + (168 - 79) * t), int(70 + (85 - 70) * t), int(229 + (247 - 229) * t), 255)
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, S - 1, S - 1), 230, fill=255)
    im.paste(g, (0, 0), m)
    d = ImageDraw.Draw(im)
    W = (255, 255, 255, 255)
    d.rounded_rectangle((382, 190, 642, 560), 130, fill=W)                 # mic body
    d.arc((300, 360, 724, 700), 0, 180, fill=W, width=40)                  # holder
    d.rectangle((492, 700, 532, 790), fill=W)                              # stem
    d.rounded_rectangle((392, 770, 632, 815), 22, fill=W)                  # base
    for r, a in ((330, 200), (410, 120)):                                  # sound waves
        wv = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(wv).arc((512 - r, 375 - r, 512 + r, 375 + r), -40, 40, fill=(255, 255, 255, a), width=30)
        ImageDraw.Draw(wv).arc((512 - r, 375 - r, 512 + r, 375 + r), 140, 220, fill=(255, 255, 255, a), width=30)
        im.alpha_composite(wv)
    return im
L = logo()
L.resize((512, 512), Image.LANCZOS).save("assets/logo.png")
L.resize((28, 28), Image.LANCZOS).save("assets/logo_small.png")
L.save("assets/logo.ico", sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
# installer wizard images
big = Image.new("RGB", (164, 314), (30, 30, 46))
big.paste(L.resize((120, 120), Image.LANCZOS), (22, 60), L.resize((120, 120), Image.LANCZOS))
big.save("assets/wizard.bmp")
sm = Image.new("RGB", (55, 55), (255, 255, 255))
l2 = L.resize((48, 48), Image.LANCZOS)
sm.paste(l2, (3, 3), l2)
sm.save("assets/wizard_small.bmp")
