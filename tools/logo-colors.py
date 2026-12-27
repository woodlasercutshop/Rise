# Перекраска плакатов в цвета логотипа. Запуск из корня проекта: python3 tools/logo-colors.py
# Нужны Pillow и numpy. Исходные цвета перечислены в POSTER.
import glob
import numpy as np
from PIL import Image

rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]

POSTER = {'#d99f63': '#35d770', '#b87c42': '#144a31', '#a4794d': '#26a455', '#bc8955': '#2bb45e', '#1f49c9': '#396650', '#143389': '#144a31',
          '#5d7bd8': '#6f9583', '#1a3fae': '#2d5241', '#2c3034': '#123b28', '#26292d': '#0c2b1c', '#66696c': '#557565', '#43494e': '#2b5a43',
          '#1c1a17': '#0c2b1c', '#222528': '#0c2b1c', '#f1ece4': '#eef6f0', '#b7b4af': '#b3c4ba', '#d0ccc5': '#cfddd4'}
KEEP = ['#ffffff', '#f7f5f2', '#bcd3dc', '#dfe1e2', '#f4eee6', '#e4eff3', '#a8482f', '#d8d5d0', '#e6bd8a', '#b98a2f', '#f2c14e', '#c6c2bc']

def posters():
    src = np.array([rgb(h) for h in [*POSTER, *KEEP]], float)
    dst = np.array([rgb(h) for h in [*POSTER.values(), *KEEP]], float)
    for f in glob.glob('posters/*.png'):
        a = np.asarray(Image.open(f).convert('RGB')).reshape(-1, 3)
        key = a.astype(np.uint32) @ np.array([65536, 256, 1], np.uint32)
        _, first, inv = np.unique(key, return_index=True, return_inverse=True)
        c = a[first].astype(float)
        # Цвет сглаженного края лежит между двумя цветами фигур: ищем эту пару.
        best, res = np.full(len(c), 1e9), np.zeros_like(c)
        for i in range(len(src)):
            for j in range(i, len(src)):
                d = src[j] - src[i]
                t = np.clip((c - src[i]) @ d / max(d @ d, 1), 0, 1)[:, None]
                e = ((c - src[i] - t * d) ** 2).sum(1) + (0 if i == j else 6)
                m = e < best
                best[m] = e[m]; res[m] = (dst[i] + t * (dst[j] - dst[i]))[m]
        w, h = Image.open(f).size
        Image.fromarray(res.round().astype('uint8')[inv.reshape(-1)].reshape(h, w, 3)).quantize(256, dither=0).save(f, optimize=True)

posters()
