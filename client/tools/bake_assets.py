#!/usr/bin/env python3
"""bake_assets.py — 粉末工坊的全部位图资产（一次烘焙，可复现）。

为什么改成程序化烘焙
--------------------
* 上一轮的底板是 AI 生成的**高频噪点**石台：整块画面都在动，实际看不见
  结构，格子弹上去更像铺了一层沙。这轮要的是**低频有结构**：大块石板 +
  缝隙 + 局部烟熏/油渍——程序化噪声可控，AI 噪点不可控。
* 格子贴图（火/水/烟/沙）原先是纯色小块，没有体积。这轮给每种材质加
  **高光与边缘过渡**：火有黄芯与软边、水有波光与高光、烟向上渐隐、
  沙有颗粒与暗边。
* UI 底板（按钮/面板/导轨/工具条）原先是"圆角矩形 + 纯色"，这轮改成
  **美术底板**。引擎没有 border-image，九宫格得自己切（运行时用
  `CDraw.BlitImageSrc` 裁源矩形拼 9 块），所以底板按"角固定、边可拉"的
  方式画：所有细节（铆钉、切角、托架）都放在角上，中间保持平滑（中间
  会被横向拉到 1200px，放噪声就成条纹了）。

配色（铁灰 + 炉火橙 + 黄铜）与 `client/src/PowderPalette.zan`、
`client/assets/skins/powder/skin.css` 是同一套：改色先改这三处。

用法：
    python client/tools/bake_assets.py [--assets <assets 目录>]
"""

import argparse
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- 配色 ---

IRON_DEEP = (28, 25, 22)      # 缝隙 / 最深阴影
IRON_BODY = (70, 63, 54)      # 石板本体
IRON_LIGHT = (78, 71, 62)     # 斜面亮边
BRASS = (199, 154, 78)        # 黄铜描边
BRASS_BRIGHT = (232, 200, 122)
EMBER = (232, 134, 43)        # 炉火橙（强调）
EMBER_BRIGHT = (245, 160, 85)
EMBER_DEEP = (138, 70, 20)

SAND = (214, 182, 116)
WOOD = (138, 90, 43)
STONE = (104, 100, 94)
ASH = (118, 112, 104)
WATER = (58, 124, 196)
WATER_BRIGHT = (150, 208, 246)
OIL = (74, 66, 34)
OIL_BRIGHT = (168, 158, 92)
FIRE_CORE = (255, 238, 158)
FIRE_MID = (255, 146, 42)
FIRE_TIP = (214, 66, 24)
SMOKE = (152, 154, 158)

TILE = 24                     # 格子贴图边长（格子 6px → 4 倍）


# ------------------------------------------------------------ 通用工具 ---


def smooth_noise(w, h, cells, seed, octaves=1):
    """低频噪声：随机小网格 → 双三次放大。返回 [0,1] 的 float 数组。

    刻意不做高频噪点：`cells` 越小结构越大（底板 8×5 → 大块斑驳）。
    """
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    c = cells
    for _ in range(octaves):
        small = rng.random((max(2, int(c)), max(2, int(c * h / w)))).astype(np.float32)
        big = Image.fromarray((small * 255).astype(np.uint8), "L")
        big = big.resize((w, h), Image.BICUBIC)
        acc += np.asarray(big, dtype=np.float32) / 255.0 * amp
        total += amp
        amp *= 0.5
        c *= 2
    acc /= max(total, 1e-6)
    lo, hi = float(acc.min()), float(acc.max())
    if hi - lo < 1e-6:
        return np.full((h, w), 0.5, dtype=np.float32)
    return ((acc - lo) / (hi - lo)).astype(np.float32)


def clamp8(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def tint(arr, mul, add=0.0):
    """按比例调亮/调暗一张 float RGB 数组。"""
    return arr * mul + add


def save(img, path, label):
    img.save(path, optimize=True)
    print("%-26s %4dx%-4d %7d 字节" % (label, img.width, img.height,
                                       os.path.getsize(path)))


def chamfer_mask(w, h, cut):
    """切角八边形掩码（45° 斜切的钢板轮廓）。"""
    m = Image.new("L", (w, h), 255)
    px = m.load()
    for y in range(h):
        for x in range(w):
            dx = min(x, w - 1 - x)
            dy = min(y, h - 1 - y)
            if dx < cut and dy < cut and (cut - dx) + (cut - dy) > cut:
                px[x, y] = 0
    return m


def inside(mask, x, y):
    """(x,y) 是否在轮廓内侧至少 1 像素（越界也算外面）。"""
    w, h = mask.size
    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if nx < 0 or ny < 0 or nx >= w or ny >= h:
            return False
        if mask.getpixel((nx, ny)) == 0:
            return False
    return True


def bevel_masks(w, h, width):
    """上/左沿的亮边与下/右沿的暗边。"""
    top = Image.new("L", (w, h), 0)
    bot = Image.new("L", (w, h), 0)
    tp, bp = top.load(), bot.load()
    for y in range(h):
        for x in range(w):
            if min(y, x) < width:
                tp[x, y] = 255
            if min(h - 1 - y, w - 1 - x) < width:
                bp[x, y] = 255
    return top, bot


# ------------------------------------------------------------- 底板 ------

def bake_board(w=960, h=540):
    """工坊石台：**不规则条石** + 缝隙 + 烟熏/油渍（低频结构，不用高频噪点）。

    条石的行高与块宽都带随机，且每行错缝——规则网格会读成"瓷砖"，
    错缝的粗石板才像一张被用旧的工坊台面。
    """
    img = Image.new("RGB", (w, h), IRON_DEEP)
    d = ImageDraw.Draw(img)
    rnd = random.Random(20261021)
    y = -rnd.randint(0, 40)
    while y < h:
        row_h = rnd.choice([84, 96, 108, 120])
        x = -rnd.randint(0, 120)
        while x < w:
            seg_w = rnd.randint(150, 270)
            x0 = x + rnd.randint(1, 3)
            y0 = y + rnd.randint(1, 3)
            x1 = min(w - 1, x + seg_w - rnd.randint(1, 3))
            y1 = min(h - 1, y + row_h - rnd.randint(1, 3))
            if x1 > x0 and y1 > y0:
                tone = rnd.randint(-11, 11)
                body = tuple(max(0, min(255, c + tone)) for c in IRON_BODY)
                d.rectangle([x0, y0, x1, y1], fill=body)
                hi = tuple(min(255, c + 20) for c in body)
                lo = tuple(max(0, c - 20) for c in body)
                d.rectangle([x0, y0, x1, y0 + 1], fill=hi)
                d.rectangle([x0, y0, x0 + 1, y1], fill=hi)
                d.rectangle([x0, y1 - 1, x1, y1], fill=lo)
                d.rectangle([x1 - 1, y0, x1, y1], fill=lo)
            x += seg_w
        y += row_h

    # 低频斑驳：8×5 的噪声场放大到整幅（不是逐像素噪点）。
    n = smooth_noise(w, h, 8, 7717, octaves=2)
    arr = np.asarray(img, dtype=np.float32)
    arr *= (0.90 + 0.20 * n)[:, :, None]
    img = Image.fromarray(clamp8(arr), "RGB")

    # 烟熏与油渍：几块大而柔的暗斑（大半径、中等透明度，要看得见）。
    stain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rnd = random.Random(4242)
    for i in range(8):
        rw = rnd.randint(160, 340)
        rh = rnd.randint(110, 240)
        rx = rnd.randint(-60, w - 60)
        ry = rnd.randint(-60, h - 60)
        grad = Image.radial_gradient("L").resize((rw, rh), Image.BICUBIC)
        grad = Image.eval(grad, lambda v: 255 - v)
        grad = grad.filter(ImageFilter.GaussianBlur(radius=max(4, rw // 12)))
        alpha = int(rnd.randint(70, 130))
        if i % 3 == 0:  # 油渍：更黑更暖
            col = (16, 12, 9, alpha)
        else:           # 烟熏：冷灰
            col = (22, 21, 20, alpha)
        patch = Image.new("RGBA", (rw, rh), col)
        patch.putalpha(grad.point(lambda v: int(v * alpha / 255)))
        stain.alpha_composite(patch, (rx, ry))
    img = Image.alpha_composite(img.convert("RGBA"), stain).convert("RGB")

    # 四边暗角：把注意力收回网格区（要轻，别把台面压成黑）。
    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d2 = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vign = np.clip(1.04 - 0.16 * np.clip(d2, 0, 1.6), 0.80, 1.0)
    arr *= vign[:, :, None]
    return Image.fromarray(clamp8(arr), "RGB")


# --------------------------------------------------------- 格子贴图 ------

def _finish(arr, alpha=None):
    if alpha is None:
        return Image.fromarray(clamp8(arr), "RGB")
    out = np.dstack([clamp8(arr), clamp8(alpha * 255.0)])
    return Image.fromarray(out, "RGBA")


def bake_sand():
    """沙：暖金底 + 细颗粒 + 轻微暗边（低对比，避免平铺出格）。"""
    n = smooth_noise(TILE, TILE, 5, 11)
    g = smooth_noise(TILE, TILE, 9, 12)
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    base = np.array(SAND, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            v = 0.90 + 0.16 * n[y, x] + 0.07 * g[y, x]
            arr[y, x] = base * v
    # 上左略亮、下右略暗：颗粒堆的体积感。
    for y in range(TILE):
        for x in range(TILE):
            k = ((x / (TILE - 1.0)) + (y / (TILE - 1.0))) * 0.5
            arr[y, x] *= 1.10 - 0.20 * k
    # 几粒深色粗砂。
    rnd = random.Random(303)
    d = ImageDraw.Draw(Image.fromarray(clamp8(arr)))
    px = Image.fromarray(clamp8(arr)).load()
    for _ in range(14):
        x = rnd.randrange(TILE)
        y = rnd.randrange(TILE)
        c = tuple(max(0, int(v * 0.78)) for v in px[x, y][:3])
        px[x, y] = c + (255,)
    del d
    return _finish(arr)


def bake_wood():
    """木：横向木纹 + 结疤 + 上下明暗（竖着看是一根圆木）。"""
    n = smooth_noise(TILE, TILE, 4, 21)
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    base = np.array(WOOD, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            grain = 0.5 + 0.5 * np.sin((y * 1.7 + n[y, x] * 7.0) * 1.5)
            v = 0.84 + 0.26 * grain + 0.10 * n[y, x]
            arr[y, x] = base * v
    # 结疤：一个深色小环。
    cx, cy = 7, 15
    for y in range(TILE):
        for x in range(TILE):
            d = np.hypot(x - cx, y - cy)
            if d < 3.2:
                arr[y, x] *= 0.62 + 0.12 * d
            elif d < 4.2:
                arr[y, x] *= 0.86
    # 上下明暗：贴到 6px 高的一条木梁上时，读作一根圆木而不是一块平板。
    for y in range(TILE):
        k = y / (TILE - 1.0)
        shade = 1.16 - 0.34 * k
        for x in range(TILE):
            arr[y, x] *= shade
    return _finish(arr)


def bake_wall():
    """石：整块石头 + 低频斑驳 + 上下明暗。

    不画砖缝：格子只有 6px，砖缝缩到不足 1px 会变成噪点（上一版的墙柱
    就是这么糊成一片虚线的）。整块石头 + 柔和明暗，缩到 6px 依然读得出
    是一块石头。
    """
    n = smooth_noise(TILE, TILE, 4, 33)
    g = smooth_noise(TILE, TILE, 7, 34)
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    base = np.array(STONE, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            v = 0.86 + 0.20 * n[y, x] + 0.12 * g[y, x]
            arr[y, x] = base * v
    for y in range(TILE):
        k = y / (TILE - 1.0)
        shade = 1.14 - 0.30 * k
        for x in range(TILE):
            arr[y, x] *= shade
    # 左沿一线亮边（石头接缝处的反光）。
    for y in range(TILE):
        arr[y, 0] *= 1.16
        arr[y, 1] *= 1.06
    return _finish(arr)


def bake_ash():
    """灰：细粉 + 上沿微亮。"""
    n = smooth_noise(TILE, TILE, 6, 55)
    g = smooth_noise(TILE, TILE, 12, 56)
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    base = np.array(ASH, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            v = 0.84 + 0.20 * n[y, x] + 0.12 * g[y, x]
            arr[y, x] = base * v
    for y in range(TILE):
        for x in range(TILE):
            k = y / (TILE - 1.0)
            arr[y, x] *= 1.08 - 0.18 * k
    return _finish(arr)


def _blob_alpha(w, h, cx, cy, rx, ry, feather=2.0):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip((1.0 - d) * (rx / max(feather, 0.01)), 0.0, 1.0)
    return a


def bake_water(frame=0):
    """水：圆润水滴 + 高光 + 波光带（两帧交替 → 流动的水面）。"""
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    alpha = np.zeros((TILE, TILE), dtype=np.float32)
    base = np.array(WATER, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            alpha[y, x] = _blob_alpha(TILE, TILE, 12, 13, 8.5, 9.5, 2.2)[y, x]
    # 上缘的亮边（水面反光）。
    yy, xx = np.mgrid[0:TILE, 0:TILE]
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            k = 1.0 - (y / float(TILE)) * 0.55
            arr[y, x] = base * k
    # 高光：左上一点亮斑。
    hx = 8.5 + frame * 1.6
    hy = 8.0 + frame * 0.8
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            d = np.hypot(x - hx, y - hy)
            if d < 3.4:
                t = 1.0 - d / 3.4
                arr[y, x] = arr[y, x] * (1 - t) + np.array(WATER_BRIGHT, np.float32) * t
    # 波光带：一条斜向的亮纹，位置随帧移动。
    band = (xx + yy * 0.6 + frame * 3.0) % 9.0
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            if band[y, x] < 1.2:
                arr[y, x] = arr[y, x] * 0.86 + np.array(WATER_BRIGHT, np.float32) * 0.14
    return _finish(arr, alpha)


def bake_oil():
    """油：暗橄榄油滴 + 边缘反光（亮弧）+ 更暗的核。"""
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    alpha = np.zeros((TILE, TILE), dtype=np.float32)
    base = np.array(OIL, dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            alpha[y, x] = _blob_alpha(TILE, TILE, 12, 12, 9.0, 8.0, 2.0)[y, x]
            arr[y, x] = base
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            # 中心更暗（厚），边缘反光：连续衰减，不留硬边。
            d = np.hypot(x - 12, y - 12)
            arr[y, x] *= 0.72 + 0.28 * min(1.0, d / 5.5)
            d2 = np.hypot(x - 8.5, y - 8.0)
            if d2 < 3.2:
                t = 1.0 - d2 / 3.2
                arr[y, x] = arr[y, x] * (1 - t) + np.array(OIL_BRIGHT, np.float32) * t
            d3 = np.hypot(x - 15.0, y - 15.5)
            if d3 < 2.6:
                t = 1.0 - d3 / 2.6
                arr[y, x] = arr[y, x] * (1 - t * 0.5) + np.array(OIL_BRIGHT, np.float32) * (t * 0.5)
    return _finish(arr, alpha)


def _flame(tall=False):
    """火苗：泪滴形（上尖下胖）+ 黄芯 + 软边。两帧高度不同 → 跳动。"""
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    alpha = np.zeros((TILE, TILE), dtype=np.float32)
    tip_y = 2.0 if tall else 4.0
    base_y = 22.0
    for y in range(TILE):
        t = (y - tip_y) / (base_y - tip_y)          # 0=尖 1=底
        if t < 0.0 or t > 1.0:
            continue
        half = 8.6 * (t ** 0.62) * (1.0 - 0.30 * (t ** 4))
        if half < 0.35:
            continue
        cx = 12.0 + 1.6 * np.sin(t * 5.0) * (1.0 - t)
        for x in range(TILE):
            d = abs(x - cx)
            if d > half:
                continue
            edge = (half - d) / 1.6
            a = min(1.0, max(0.0, edge))
            alpha[y, x] = max(alpha[y, x], a)
            if t < 0.34:
                col = np.array(FIRE_TIP, np.float32)
            elif t < 0.68:
                k = (t - 0.34) / 0.34
                col = np.array(FIRE_TIP, np.float32) * (1 - k) + np.array(FIRE_MID, np.float32) * k
            else:
                k = (t - 0.68) / 0.32
                col = np.array(FIRE_MID, np.float32) * (1 - k) + np.array(FIRE_CORE, np.float32) * k
            arr[y, x] = col
    # 内芯：下半部一小团更亮。
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            d = np.hypot((x - 12) / 3.2, (y - 18) / 4.4)
            if d < 1.0:
                t = (1.0 - d) * alpha[y, x]
                arr[y, x] = arr[y, x] * (1 - t) + np.array(FIRE_CORE, np.float32) * t
    return _finish(arr, alpha)


def bake_smoke():
    """烟：软圆烟团，**向上渐隐**（上缘 alpha 趋 0，像在飘散）。"""
    arr = np.zeros((TILE, TILE, 3), dtype=np.float32)
    alpha = np.zeros((TILE, TILE), dtype=np.float32)
    for y in range(TILE):
        for x in range(TILE):
            a = _blob_alpha(TILE, TILE, 12, 14, 8.0, 8.0, 2.6)[y, x]
            fade = 1.0 - (y / float(TILE)) * 0.95   # 越往上越淡
            alpha[y, x] = a * max(0.0, fade)
    n = smooth_noise(TILE, TILE, 4, 77)
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            v = 0.80 + 0.34 * n[y, x]
            arr[y, x] = np.array(SMOKE, np.float32) * v
    # 左上受光。
    for y in range(TILE):
        for x in range(TILE):
            if alpha[y, x] <= 0:
                continue
            d = np.hypot(x - 9, y - 15)
            if d < 4.0:
                t = (1.0 - d / 4.0) * 0.45
                arr[y, x] = arr[y, x] * (1 - t) + np.array((232, 234, 236), np.float32) * t
    return _finish(arr, alpha)


# ---------------------------------------------------------- UI 底板 ------

def draw_plate(w, h, cut, body, top, bottom, edge, width=2):
    """切角钢板：底色 + 上/左亮边 + 下/右暗边 + 描边。"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    mask = chamfer_mask(w, h, cut)
    mp = mask.load()
    hi, lo = bevel_masks(w, h, width + 1)
    hp, lp = hi.load(), lo.load()
    for y in range(h):
        for x in range(w):
            if mp[x, y] == 0:
                continue
            if hp[x, y]:
                col = top
            elif lp[x, y]:
                col = bottom
            else:
                col = body
            if not inside(mask, x, y):
                col = edge
            px[x, y] = col + (255,)
    return img


def draw_panel(w, h, cut):
    """面板底板：深钢底 + 黄铜框 + 四角托架（细节都在角上，中间平滑可拉伸）。"""
    body = (34, 30, 26)
    inner = (44, 39, 33)
    edge = BRASS
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    mask = chamfer_mask(w, h, cut)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            if mp[x, y] == 0:
                continue
            border = not inside(mask, x, y)
            cx = min(x, w - 1 - x)
            cy = min(y, h - 1 - y)
            bracket = cx < 12 and cy < 12 and (
                cx < 3 or cy < 3 or (abs(cx - cy) < 3 and cx > 3))
            if border or bracket:
                col = edge
            elif y < 2:
                col = inner
            else:
                col = body
            px[x, y] = col + (255,)
    return img


def draw_slot(w, h, selected):
    """材料槽：未选=凹陷（内阴影），选中=抬起 + 炉火橙描边 + 内发光。"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    cut = 8
    mask = chamfer_mask(w, h, cut)
    mp = mask.load()
    body = (52, 38, 22) if selected else (26, 23, 20)
    edge = EMBER if selected else (62, 55, 46)
    for y in range(h):
        for x in range(w):
            if mp[x, y] == 0:
                continue
            if not inside(mask, x, y):
                col = edge
            elif selected:
                col = body
            else:
                # 凹槽：上沿暗、下沿微亮。
                col = body if y > 3 else (14, 12, 11)
            px[x, y] = col + (255,)
    if selected:
        # 内发光：靠边一圈暖光。
        for y in range(h):
            for x in range(w):
                if mp[x, y] == 0:
                    continue
                d = min(min(x, w - 1 - x), min(y, h - 1 - y))
                if d < 6:
                    t = (6 - d) / 6.0
                    r, g, b, a = px[x, y]
                    px[x, y] = (int(r + (EMBER_BRIGHT[0] - r) * t * 0.5),
                                int(g + (EMBER_BRIGHT[1] - g) * t * 0.5),
                                int(b + (EMBER_BRIGHT[2] - b) * t * 0.5), a)
    return img


def draw_rail(w, h):
    """进度条导轨：金属槽（上沿黄铜唇口 + 底部一线亮边 + 深色内槽）。"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        for x in range(w):
            if y < 3:
                col = BRASS
            elif y < 4:
                col = (120, 92, 44)
            elif y >= h - 2:
                col = (74, 66, 55)
            else:
                col = (20, 18, 16)
            px[x, y] = col + (255,)
    # 两端的铆钉（角上）。
    for cx in (3, w - 4):
        for y in range(h):
            for x in range(w):
                d = np.hypot(x - cx, y - h / 2.0)
                if d < 2.0:
                    px[x, y] = BRASS_BRIGHT + (255,)
    return img


def draw_strip(w, h):
    """底部工具条：深钢台面 + 顶部黄铜唇线 + 角上铆钉（中间平滑可横拉）。"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        for x in range(w):
            if y < 2:
                col = BRASS
            elif y < 4:
                col = (110, 84, 40)
            elif y < 7:
                col = (58, 52, 45)
            else:
                # 台面向下渐暗（中间区域纵向可拉伸）。
                k = (y - 7) / float(max(1, h - 7))
                base = 42 - 16 * k
                col = (int(base + 6), int(base + 2), int(base - 3))
            px[x, y] = col + (255,)
    # 四角的铆钉。
    for cx, cy in ((4, 11), (w - 5, 11)):
        for y in range(h):
            for x in range(w):
                d = np.hypot(x - cx, y - cy)
                if d < 2.2:
                    px[x, y] = (150, 138, 120, 255)
                elif d < 2.8:
                    px[x, y] = (72, 64, 54, 255)
    return img


# ---------------------------------------------------------------- main ---

PLATES = {
    # 名称: (body, top, bottom, edge)
    "ui_plate": ((54, 48, 41), (94, 84, 70), (28, 25, 22), (110, 95, 72)),
    "ui_plate_hi": ((74, 66, 56), (124, 110, 90), (38, 34, 29), BRASS_BRIGHT),
    "ui_plate_down": ((26, 23, 21), (16, 15, 14), (62, 55, 46), (128, 102, 54)),
    "ui_plate_primary": (EMBER, EMBER_BRIGHT, EMBER_DEEP, BRASS_BRIGHT),
    "ui_plate_primary_hi": (EMBER_BRIGHT, (255, 208, 150), (196, 96, 26),
                            (255, 232, 190)),
    "ui_plate_primary_down": (EMBER_DEEP, (96, 46, 12), EMBER, (214, 130, 44)),
}


def main():
    ap = argparse.ArgumentParser()
    root = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    ap.add_argument("--assets", default=os.path.join(root, "client", "assets"))
    args = ap.parse_args()
    assets = args.assets
    os.makedirs(assets, exist_ok=True)

    def out(name):
        return os.path.join(assets, name)

    save(bake_board(), out("bg_board.png"), "bg_board.png")
    save(bake_sand(), out("sand.png"), "sand.png")
    save(bake_wood(), out("wood.png"), "wood.png")
    save(bake_wall(), out("wall.png"), "wall.png")
    save(bake_ash(), out("ash.png"), "ash.png")
    save(bake_water(0), out("water.png"), "water.png")
    save(bake_water(1), out("water2.png"), "water2.png")
    save(bake_oil(), out("oil.png"), "oil.png")
    save(_flame(False), out("fire.png"), "fire.png")
    save(_flame(True), out("fire2.png"), "fire2.png")
    save(bake_smoke(), out("smoke.png"), "smoke.png")

    for name, spec in PLATES.items():
        img = draw_plate(48, 36, 6, spec[0], spec[1], spec[2], spec[3])
        save(img, out(name + ".png"), name + ".png")
    save(draw_panel(64, 64, 10), out("ui_panel.png"), "ui_panel.png")
    save(draw_slot(64, 48, False), out("ui_slot.png"), "ui_slot.png")
    save(draw_slot(64, 48, True), out("ui_slot_on.png"), "ui_slot_on.png")
    save(draw_rail(48, 16), out("ui_rail.png"), "ui_rail.png")
    save(draw_strip(64, 80), out("ui_strip.png"), "ui_strip.png")


if __name__ == "__main__":
    main()
