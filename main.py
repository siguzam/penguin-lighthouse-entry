import struct
import zlib
import os


WIDTH = 1024
HEIGHT = 1024


FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    " ": ("00000",) * 7,
}


class Canvas:
    def __init__(self, width, height, color=(0, 0, 0)):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for py in range(max(0, y), min(self.height, y + h)):
            start = (py * self.width + max(0, x)) * 3
            end = (py * self.width + min(self.width, x + w)) * 3
            if end > start:
                self.pixels[start:end] = bytes(color) * ((end - start) // 3)

    def circle(self, cx, cy, radius, color):
        self.ellipse(cx, cy, radius, radius, color)

    def ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, cy - ry), min(self.height, cy + ry + 1)):
            dy = (y - cy) / ry
            span = int(rx * max(0.0, 1 - dy * dy) ** 0.5)
            self.rect(cx - span, y, span * 2 + 1, 1, color)

    def line(self, x1, y1, x2, y2, color, thickness=1):
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx - dy
        while True:
            self.circle(x1, y1, max(0, thickness // 2), color)
            if x1 == x2 and y1 == y2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x1 += sx
            if e2 < dx:
                err += dx
                y1 += sy

    def polygon(self, points, color):
        ymin = max(0, min(y for _, y in points))
        ymax = min(self.height - 1, max(y for _, y in points))
        for y in range(ymin, ymax + 1):
            crossings = []
            for i, (x1, y1) in enumerate(points):
                x2, y2 = points[(i + 1) % len(points)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    crossings.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                self.rect(crossings[i], y, crossings[i + 1] - crossings[i] + 1, 1, color)

    def text(self, x, y, value, color, scale=1):
        cursor = x
        for char in value.upper():
            glyph = FONT.get(char, FONT[" "])
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(cursor + col * scale, y + row * scale, scale, scale, color)
            cursor += 6 * scale

    def png_bytes(self):
        raw = b"".join(b"\x00" + bytes(self.pixels[y * self.width * 3:(y + 1) * self.width * 3])
                       for y in range(self.height))

        def chunk(kind, data):
            body = kind + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)

        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
                chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def draw_scene(c):
    navy = (10, 20, 47)
    c.rect(0, 0, 1024, 1024, navy)

    # Small, quiet stars and a clean crescent.
    for x, y, r in [(83, 93, 3), (174, 182, 2), (290, 81, 3), (421, 140, 2),
                    (557, 72, 3), (666, 167, 2), (783, 92, 3), (921, 166, 2),
                    (974, 82, 2), (119, 306, 2), (330, 248, 2), (867, 286, 3),
                    (725, 251, 2), (484, 225, 2), (41, 238, 2), (967, 354, 2)]:
        c.circle(x, y, r, (227, 226, 195))
    c.circle(824, 161, 57, (255, 226, 144))
    c.circle(846, 142, 52, navy)
    c.circle(755, 196, 3, (255, 239, 190))

    # Distant low cloud shapes.
    for x, y, w in [(145, 364, 125), (422, 333, 96), (729, 382, 119), (900, 329, 87)]:
        c.ellipse(x, y, w // 2, 13, (18, 38, 66))
        c.ellipse(x - 26, y - 5, 31, 14, (18, 38, 66))

    # Sea with a subdued horizon.
    c.rect(0, 518, 1024, 506, (10, 53, 66))
    c.rect(0, 518, 1024, 11, (16, 66, 76))
    for y, x, w in [(562, 44, 104), (591, 190, 83), (548, 331, 92), (608, 470, 111),
                    (554, 698, 74), (590, 842, 128), (645, 60, 81), (678, 217, 105),
                    (637, 390, 72), (691, 572, 94), (651, 775, 111), (716, 913, 68),
                    (766, 103, 96), (741, 324, 75), (789, 509, 119), (756, 709, 78),
                    (808, 886, 107), (866, 184, 116), (843, 420, 88), (902, 655, 109)]:
        c.line(x, y, x + w, y, (30, 91, 94), 3)
        c.line(x + w // 3, y + 5, x + w, y + 5, (20, 76, 82), 2)

    # Lamp sweep: wide, soft-edged golden bands, aimed at the boats.
    c.polygon([(442, 354), (472, 354), (907, 692), (791, 728)], (79, 83, 65))
    c.polygon([(447, 358), (466, 358), (861, 676), (819, 690)], (126, 112, 67))
    c.polygon([(451, 360), (462, 360), (839, 662), (828, 668)], (182, 145, 76))

    # Island and rocks.
    c.ellipse(354, 755, 260, 89, (23, 42, 53))
    c.polygon([(116, 759), (177, 707), (226, 720), (272, 672), (332, 704),
               (386, 681), (432, 714), (496, 695), (550, 737), (604, 756),
               (580, 798), (147, 806)], (32, 51, 59))
    c.polygon([(144, 762), (185, 724), (228, 737), (276, 689), (315, 719),
               (281, 744), (237, 753), (205, 781)], (43, 65, 67))
    for x, y, r in [(173, 768, 16), (220, 777, 10), (315, 750, 12), (475, 765, 17), (532, 772, 9)]:
        c.circle(x, y, r, (44, 59, 62))

    # Lighthouse body, broad alternating bands and trim.
    c.polygon([(346, 361), (450, 361), (468, 709), (327, 709)], (237, 223, 190))
    c.polygon([(339, 492), (456, 492), (464, 625), (333, 625)], (177, 55, 55))
    c.polygon([(331, 626), (464, 626), (468, 709), (327, 709)], (237, 223, 190))
    c.polygon([(347, 362), (450, 362), (456, 495), (339, 495)], (177, 55, 55))
    c.rect(330, 704, 139, 17, (225, 208, 171))
    c.rect(340, 386, 16, 42, (20, 42, 54))
    c.rect(388, 386, 17, 42, (20, 42, 54))
    c.rect(433, 386, 14, 42, (20, 42, 54))
    c.rect(368, 544, 18, 47, (35, 48, 55))
    c.rect(417, 544, 18, 47, (35, 48, 55))
    c.rect(371, 642, 51, 67, (29, 42, 50))
    c.ellipse(396, 364, 72, 18, (28, 44, 54))
    c.rect(337, 346, 118, 21, (215, 201, 167))

    # Lantern housing and warm glass.
    c.rect(333, 286, 127, 61, (30, 43, 52))
    c.rect(347, 297, 99, 42, (255, 198, 83))
    c.rect(355, 302, 84, 32, (255, 231, 153))
    c.rect(333, 283, 127, 8, (213, 199, 166))
    c.rect(333, 344, 127, 8, (213, 199, 166))
    c.rect(338, 291, 8, 51, (30, 43, 52))
    c.rect(450, 291, 8, 51, (30, 43, 52))
    c.polygon([(326, 285), (396, 248), (467, 285)], (40, 49, 55))
    c.rect(381, 241, 30, 9, (194, 174, 139))
    c.circle(396, 234, 8, (227, 195, 139))
    c.line(321, 355, 472, 355, (226, 208, 170), 6)
    for x in range(330, 471, 14):
        c.line(x, 354, x, 376, (226, 208, 170), 4)

    # Penguin: round silhouette, white tummy, little proud posture.
    c.ellipse(391, 274, 56, 68, (22, 29, 39))
    c.ellipse(396, 294, 35, 48, (242, 236, 215))
    c.ellipse(370, 263, 13, 7, (246, 241, 219))
    c.ellipse(413, 263, 13, 7, (246, 241, 219))
    # sleepy eyes and small orange beak
    c.line(371, 272, 383, 274, (28, 33, 39), 3)
    c.line(401, 274, 413, 272, (28, 33, 39), 3)
    c.polygon([(385, 280), (398, 280), (392, 290)], (235, 132, 46))
    # scarf wraps neck; knitted fringe
    c.rect(366, 313, 48, 10, (178, 57, 67))
    c.polygon([(402, 318), (414, 318), (418, 340), (409, 340)], (178, 57, 67))
    for x in (371, 379, 387, 395, 403):
        c.line(x, 314, x, 322, (235, 164, 132), 2)
    # flipper polishing lamp, cloth visible at glass edge
    c.line(350, 301, 333, 316, (22, 29, 39), 12)
    c.rect(325, 309, 19, 14, (242, 236, 215))
    c.line(431, 306, 455, 293, (22, 29, 39), 12)
    c.line(451, 291, 460, 289, (235, 132, 46), 4)
    # mug in raised flipper
    c.rect(460, 274, 19, 20, (143, 76, 56))
    c.rect(462, 271, 15, 5, (217, 196, 158))
    c.circle(481, 282, 6, (143, 76, 56))
    c.circle(481, 282, 3, (30, 43, 52))
    c.line(378, 338, 386, 338, (230, 137, 48), 6)
    c.line(402, 338, 410, 338, (230, 137, 48), 6)

    # Thermos and alarm clock at the penguin's feet on the gallery.
    c.rect(485, 330, 16, 27, (41, 101, 105))
    c.rect(488, 324, 10, 8, (194, 174, 139))
    c.line(484, 357, 502, 357, (20, 37, 44), 3)
    c.circle(317, 339, 15, (47, 57, 59))
    c.circle(317, 339, 10, (232, 216, 181))
    c.line(317, 339, 317, 332, (46, 54, 54), 2)
    c.line(317, 339, 323, 341, (46, 54, 54), 2)
    c.line(306, 325, 302, 319, (47, 57, 59), 3)
    c.line(328, 325, 332, 319, (47, 57, 59), 3)

    # Two sleepy boats, each with a drooping sail and crescent eyelids.
    def boat(x, y, scale=1):
        s = scale
        c.polygon([(x, y), (x + 132 * s, y), (x + 112 * s, y + 36 * s),
                   (x + 22 * s, y + 36 * s)], (62, 72, 72))
        c.line(x + 66 * s, y - 7 * s, x + 66 * s, y - 105 * s, (222, 205, 170), max(2, int(4 * s)))
        c.polygon([(x + 62 * s, y - 97 * s), (x + 10 * s, y - 51 * s),
                   (x + 62 * s, y - 31 * s)], (217, 203, 174))
        c.polygon([(x + 70 * s, y - 91 * s), (x + 117 * s, y - 59 * s),
                   (x + 70 * s, y - 35 * s)], (185, 175, 154))
        # closed-eye crescent marks painted on the hull
        c.line(x + 45 * s, y + 14 * s, x + 58 * s, y + 17 * s, (235, 218, 183), max(2, int(3 * s)))
        c.line(x + 74 * s, y + 17 * s, x + 87 * s, y + 14 * s, (235, 218, 183), max(2, int(3 * s)))
        c.polygon([(x + 8 * s, y + 37 * s), (x + 124 * s, y + 37 * s),
                   (x + 104 * s, y + 48 * s), (x + 29 * s, y + 48 * s)], (31, 57, 62))

    boat(680, 679, 1)
    boat(841, 753, 1)

    # Foreground wave crests frame the boats without obscuring the island.
    for x, y, w in [(42, 941, 127), (234, 908, 108), (418, 959, 151),
                    (650, 915, 117), (823, 956, 138)]:
        c.line(x, y, x + w // 3, y - 5, (37, 102, 101), 3)
        c.line(x + w // 3, y - 5, x + w, y, (37, 102, 101), 3)


def main():
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    canvas = Canvas(WIDTH, HEIGHT, (10, 20, 47))
    draw_scene(canvas)
    with open(os.path.join(output_dir, "entry.png"), "wb") as image_file:
        image_file.write(canvas.png_bytes())


if __name__ == "__main__":
    main()
