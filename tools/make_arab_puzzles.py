""" Draw the country puzzles shipped by smart_school: for each puzzle a background map whose
countries are blank outlines, one PNG per piece, and puzzles.json with the place of each piece.

Usage: python3 -I make_arab_puzzles.py <dir with the GeoJSON files> <output dir>

The GeoJSON comes from Natural Earth (public domain), 1:50m: ne_50m_admin_0_countries, see
make_arab_world_map.py. Borders follow the school textbook: Israel and Palestine make one
piece named Palestine, Somaliland is part of Somalia, Western Sahara is drawn with a dashed
line and is no piece, Comoros is shown in an inset box.

puzzles.json: {key: {"name", "map", "pieces": [{"label", "file", "x", "y", "width"}]}}, x and y
being the centre of the piece's box and width its width, in percent of the map.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SCALE = 3  # drawn larger, then reduced, to smooth the lines
MAX_SIZE = 1024
COMOROS_BOUNDS = (43.1, 44.7, -12.55, -11.25)

# Natural Earth's Morocco covers part of Western Sahara: the textbook draws the border on the
# parallel 27°40' N, south of which the whole territory is Western Sahara
MOROCCO_SOUTH = 27.666

COUNTRIES = {
    'MAR': ("المغرب", ['MAR'], MOROCCO_SOUTH), 'DZA': ("الجزائر", ['DZA']), 'TUN': ("تونس", ['TUN']),
    'LBY': ("ليبيا", ['LBY']), 'MRT': ("موريتانيا", ['MRT']), 'EGY': ("مصر", ['EGY']),
    'SDN': ("السودان", ['SDN']), 'SOM': ("الصومال", ['SOM', 'SOL']),
    'DJI': ("جيبوتي", ['DJI']), 'COM': ("جزر القمر", ['COM']), 'LBN': ("لبنان", ['LBN']),
    'SYR': ("سوريا", ['SYR']), 'PSE': ("فلسطين", ['ISR', 'PSX']), 'JOR': ("الأردن", ['JOR']),
    'IRQ': ("العراق", ['IRQ']), 'SAU': ("السعودية", ['SAU']), 'KWT': ("الكويت", ['KWT']),
    'BHR': ("البحرين", ['BHR']), 'QAT': ("قطر", ['QAT']), 'ARE': ("الإمارات", ['ARE']),
    'OMN': ("عُمان", ['OMN']), 'YEM': ("اليمن", ['YEM']),
}
WESTERN_SAHARA = ['MAR', 'SAH']
SMALL = ['BHR', 'QAT', 'LBN', 'PSE', 'KWT', 'DJI', 'COM']

# key: (Arabic name, lon min, lon max, lat min, lat max, pieces, drawn in place)
PUZZLES = {
    'maghreb': ("المغرب العربي", -18, 26, 14, 38.5, ['MAR', 'DZA', 'TUN', 'LBY', 'MRT'], []),
    'nile': ("وادي النيل والقرن الإفريقي", 21, 52.5, -3, 32.5,
             ['EGY', 'SDN', 'SOM', 'DJI', 'COM'], []),
    'levant': ("الشام والعراق", 33, 49.5, 28.5, 38, ['LBN', 'SYR', 'PSE', 'JOR', 'IRQ'], []),
    'peninsula': ("شبه الجزيرة العربية", 34, 60.5, 11.5, 32.5,
                  ['SAU', 'KWT', 'BHR', 'QAT', 'ARE', 'OMN', 'YEM'], []),
    'full': ("الوطن العربي", -18, 60, -5, 40,
             [code for code in COUNTRIES if code not in SMALL], SMALL),
}

SEA = (170, 211, 236)
OTHER_LAND = (222, 222, 216)
ARAB_LAND = (243, 236, 214)
SLOT = (255, 255, 255)
LINE = (90, 90, 90)
COAST = (120, 110, 95)
COLOURS = [(239, 154, 154), (144, 202, 249), (165, 214, 167), (255, 224, 130),
           (206, 147, 216), (255, 183, 77), (128, 222, 234), (188, 170, 164)]


def polygons(geometry):
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiPolygon':
        return geometry['coordinates']
    return []


class Frame:
    """ Projection of a puzzle: equirectangular, the longitudes shrunk by the cosine of the
    middle latitude so that the shapes keep their look; Comoros in an inset box. """

    def __init__(self, lon_min, lon_max, lat_min, lat_max):
        self.bounds = (lon_min, lon_max, lat_min, lat_max)
        ratio = math.cos(math.radians((lat_min + lat_max) / 2))
        width, height = (lon_max - lon_min) * ratio, lat_max - lat_min
        factor = MAX_SIZE / max(width, height)
        self.size = (round(width * factor), round(height * factor))
        self.inset = None

    def add_inset(self):
        width, height = self.size
        box_w = round(width * 0.14)
        box_h = round(box_w * 0.8)
        self.inset = (width - box_w - 12, height - box_h - 12, width - 12, height - 12)

    def project(self, lon, lat, inset=False):
        if inset:
            lon_min, lon_max, lat_min, lat_max = COMOROS_BOUNDS
            left, top, right, bottom = self.inset
        else:
            lon_min, lon_max, lat_min, lat_max = self.bounds
            left, top, (right, bottom) = 0, 0, self.size
        x = left + (lon - lon_min) / (lon_max - lon_min) * (right - left)
        y = top + (lat_max - lat) / (lat_max - lat_min) * (bottom - top)
        return x * SCALE, y * SCALE

    def latitude_y(self, lat):
        return self.project(self.bounds[0], lat)[1]

    def mask(self, features, inset=False, north_of=None, south_of=None):
        mask = Image.new('L', (self.size[0] * SCALE, self.size[1] * SCALE), 0)
        draw = ImageDraw.Draw(mask)
        for feature in features:
            for polygon in polygons(feature['geometry']):
                draw.polygon([self.project(lon, lat, inset) for lon, lat, *_ in polygon[0]],
                             fill=255)
                for hole in polygon[1:]:
                    draw.polygon([self.project(lon, lat, inset) for lon, lat, *_ in hole],
                                 fill=0)
        if north_of is not None:
            ImageDraw.Draw(mask).rectangle(
                [0, self.latitude_y(north_of), mask.size[0], mask.size[1]], fill=0)
        if south_of is not None:
            ImageDraw.Draw(mask).rectangle([0, 0, mask.size[0], self.latitude_y(south_of)], fill=0)
        return mask


def edge(mask, width=SCALE * 2 + 1):
    return ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(width)))


def dashed(mask, step=8 * SCALE):
    pattern = Image.new('L', mask.size, 0)
    draw = ImageDraw.Draw(pattern)
    for x in range(0, mask.size[0], step * 2):
        draw.rectangle([x, 0, x + step - 1, mask.size[1]], fill=255)
    for y in range(0, mask.size[1], step * 2):
        draw.rectangle([0, y, mask.size[0], y + step - 1], fill=0)
    return ImageChops.multiply(mask, pattern)


def paint(image, mask, colour):
    image.paste(Image.new('RGB', image.size, colour), (0, 0), mask)


def main(directory, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    features = json.loads(
        (Path(directory) / 'ne_50m_admin_0_countries.geojson').read_text())['features']
    by_code = {}
    for feature in features:
        by_code.setdefault(feature['properties']['ADM0_A3'], []).append(feature)

    def of(codes):
        return [feature for code in codes for feature in by_code[code]]

    arab_codes = [code for _name, codes, *_clip in COUNTRIES.values() for code in codes]
    index = {}
    for key, (name, lon_min, lon_max, lat_min, lat_max, pieces, placed) in PUZZLES.items():
        frame = Frame(lon_min, lon_max, lat_min, lat_max)
        if 'COM' in pieces + placed:
            frame.add_inset()
        width, height = frame.size
        big = (width * SCALE, height * SCALE)
        image = Image.new('RGB', big, SEA)
        land = frame.mask(features)
        paint(image, land, OTHER_LAND)
        paint(image, frame.mask(of(arab_codes + WESTERN_SAHARA)), ARAB_LAND)
        if frame.inset:
            left, top, right, bottom = (value * SCALE for value in frame.inset)
            ImageDraw.Draw(image).rectangle([left, top, right, bottom], fill=SEA,
                                            outline=LINE, width=SCALE)

        def country_mask(code):
            _name, codes, *clip = COUNTRIES[code]
            return frame.mask(of(codes), inset=code == 'COM', north_of=clip[0] if clip else None)

        slots = {code: country_mask(code) for code in pieces + placed}
        for number, code in enumerate(pieces + placed):
            colour = SLOT if code in pieces else COLOURS[number % len(COLOURS)]
            paint(image, slots[code], colour)
        western_sahara = frame.mask(of(WESTERN_SAHARA), south_of=MOROCCO_SOUTH)
        paint(image, western_sahara, ARAB_LAND)
        paint(image, dashed(edge(western_sahara)), LINE)
        paint(image, edge(land), COAST)
        for code in pieces + placed:
            paint(image, edge(slots[code]), LINE)
        for code in pieces:
            # a ring shows where the slot of a tiny country is
            left, top, right, bottom = slots[code].getbbox()
            if right - left < big[0] * 0.025:
                x, y, radius = (left + right) / 2, (top + bottom) / 2, 16 * SCALE
                ImageDraw.Draw(image).ellipse([x - radius, y - radius, x + radius, y + radius],
                                              outline=LINE, width=SCALE)
        image.resize((width, height), Image.LANCZOS).save(output / f'{key}.png', optimize=True)

        entries = []
        for number, code in enumerate(pieces):
            mask = slots[code]
            left, top, right, bottom = mask.getbbox()
            pad = 2 * SCALE
            box = (max(left - pad, 0), max(top - pad, 0),
                   min(right + pad, big[0]), min(bottom + pad, big[1]))
            piece = Image.new('RGBA', big, (0, 0, 0, 0))
            piece.paste(Image.new('RGBA', big, COLOURS[number % len(COLOURS)] + (255,)),
                        (0, 0), mask)
            piece.paste(Image.new('RGBA', big, LINE + (255,)), (0, 0), edge(mask))
            crop = piece.crop(box)
            size = (max(round(crop.width / SCALE), 1), max(round(crop.height / SCALE), 1))
            file = f'{key}_{code.lower()}.png'
            crop.resize(size, Image.LANCZOS).save(output / file, optimize=True)
            entries.append({
                'label': COUNTRIES[code][0],
                'file': file,
                'x': round((box[0] + box[2]) / 2 / big[0] * 100, 2),
                'y': round((box[1] + box[3]) / 2 / big[1] * 100, 2),
                'width': round((box[2] - box[0]) / big[0] * 100, 2),
            })
        index[key] = {'name': name, 'map': f'{key}.png', 'pieces': entries}
    (output / 'puzzles.json').write_text(json.dumps(index, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
