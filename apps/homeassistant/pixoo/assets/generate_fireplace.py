"""Generate an original 64x64 pixel fireplace GIF; no external image dependencies."""
from pathlib import Path
import math
from PIL import Image, ImageDraw


def frame(index, count=24):
    phase = index * 2 * math.pi / count
    im = Image.new('RGB', (64, 64), (67, 29, 23))
    d = ImageDraw.Draw(im)
    # Brick surround, timber mantel and a warm hearth.
    for y in range(0, 64, 8):
        offset = 0 if y % 16 else -8
        for x in range(offset, 64, 16):
            c = (119 + ((x + y) % 4) * 7, 61, 43)
            d.rectangle((x+1, y+1, x+14, y+6), fill=c)
    d.rectangle((3, 5, 60, 10), fill=(169, 97, 54))
    d.rectangle((1, 3, 62, 5), fill=(214, 146, 77))
    d.rectangle((8, 11, 55, 55), fill=(43, 22, 24))
    # Amber glow behind the flames.
    for yy in range(14, 55):
        for xx in range(10, 54):
            glow = max(0, 1 - math.hypot((xx-32)/27, (yy-44)/34))
            pulse = .9 + .1 * math.sin(phase*2)
            im.putpixel((xx, yy), (int(43+95*glow*pulse), int(22+25*glow), 22))
    for x, height, shift in [(19, 25, .6), (31, 36, 2), (43, 24, 4)]:
        tip = 52-height+round(3*math.sin(phase+shift))
        bend = round(3*math.sin(phase*2+shift))
        points=[(x-10,52),(x-8,43),(x-4,38),(x-2,tip+9),(x+3+bend,tip),(x+1+bend,tip+12),(x+7,37),(x+9,47),(x+7,52)]
        d.polygon(points, fill=(244,76,15))
        d.polygon([(x-7,52),(x-5,43),(x,tip+12),(x+3,tip+19),(x+5,45),(x+6,52)], fill=(255,169,30))
        d.polygon([(x-3,52),(x-2,46),(x+1,tip+24),(x+3,47),(x+3,52)], fill=(255,238,133))
    # Logs and a lively bed of embers.
    d.line([(13,49),(46,56)], fill=(69,29,18), width=5)
    d.line([(18,56),(49,49)], fill=(93,39,20), width=5)
    d.line([(15,49),(44,55)], fill=(211,91,28), width=1)
    d.line([(20,55),(48,49)], fill=(231,106,32), width=1)
    for j in range(13):
        x=12+j*3
        d.rectangle((x,56,x+1,57),fill=(255,130+int(70*math.sin(phase+j)),25))
    d.rectangle((4,59,59,62),fill=(181,107,61))
    d.line([(2,58),(61,58)],fill=(242,172,92),width=1)
    return im


def generate(path):
    frames=[frame(i).quantize(colors=96) for i in range(24)]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2,optimize=False)


if __name__ == '__main__':
    generate(Path(__file__).with_name('fireplace.gif'))
