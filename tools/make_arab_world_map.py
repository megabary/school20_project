""" Draw the blank map of the Arab world shipped by smart_school.

Usage: python3 -I make_arab_world_map.py <dir with the GeoJSON files> <out.png>

The GeoJSON files come from Natural Earth (public domain), 1:50m:
https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/
ne_50m_admin_0_countries, ne_50m_rivers_lake_centerlines, ne_50m_lakes and
ne_50m_geography_regions_polys.

The projection is equirectangular over BOUNDS, which smart_school/sample_content.py uses to
place the spots: keep both in sync. The map has no names and no internal borders.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BOUNDS = (-18, 60, -5, 40)  # lon min, lon max, lat min, lat max
WIDTH = 1024
SCALE = 3  # drawn larger, then reduced, to smooth the lines

# the members of the Arab League, with the territories drawn in the same colour
ARAB_REGION = {
    'DZA', 'BHR', 'COM', 'DJI', 'EGY', 'IRQ', 'JOR', 'KWT', 'LBN', 'LBY', 'MRT', 'MAR', 'OMN',
    'PSX', 'QAT', 'SAU', 'SOM', 'SDN', 'SYR', 'TUN', 'ARE', 'YEM', 'ISR', 'SAH', 'SOL',
}
SEA = (170, 211, 236)
ARAB_LAND = (243, 226, 183)
OTHER_LAND = (222, 222, 216)
MOUNTAINS = (176, 132, 84, 110)
RIVER = (40, 120, 200)
COAST = (120, 110, 95)


def project(lon, lat, height):
    lon_min, lon_max, lat_min, lat_max = BOUNDS
    x = (lon - lon_min) / (lon_max - lon_min) * WIDTH * SCALE
    y = (lat_max - lat) / (lat_max - lat_min) * height * SCALE
    return x, y


def polygons(geometry):
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiPolygon':
        return geometry['coordinates']
    return []


def lines(geometry):
    if geometry['type'] == 'LineString':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiLineString':
        return geometry['coordinates']
    return []


def load(directory, name):
    return json.loads((directory / f'{name}.geojson').read_text())['features']


def main(directory, output):
    directory = Path(directory)
    lon_min, lon_max, lat_min, lat_max = BOUNDS
    height = round(WIDTH * (lat_max - lat_min) / (lon_max - lon_min))
    image = Image.new('RGB', (WIDTH * SCALE, height * SCALE), SEA)
    draw = ImageDraw.Draw(image, 'RGBA')

    def fill(geometry, colour, outline=None, width=0):
        for polygon in polygons(geometry):
            points = [project(lon, lat, height) for lon, lat, *_ in polygon[0]]
            draw.polygon(points, fill=colour, outline=outline, width=width)

    countries = load(directory, 'ne_50m_admin_0_countries')
    for country in countries:
        fill(country['geometry'], OTHER_LAND, COAST, SCALE)
    for country in countries:
        if country['properties']['ADM0_A3'] in ARAB_REGION:
            fill(country['geometry'], ARAB_LAND)
    for region in load(directory, 'ne_50m_geography_regions_polys'):
        if region['properties'].get('FEATURECLA') == 'Range/mtn':
            fill(region['geometry'], MOUNTAINS)
    for lake in load(directory, 'ne_50m_lakes'):
        fill(lake['geometry'], SEA, RIVER, SCALE)
    for river in load(directory, 'ne_50m_rivers_lake_centerlines'):
        if river['properties'].get('scalerank', 10) <= 6:
            for line in lines(river['geometry']):
                draw.line([project(lon, lat, height) for lon, lat, *_ in line],
                          fill=RIVER, width=2 * SCALE, joint='curve')

    image.resize((WIDTH, height), Image.LANCZOS).save(output, optimize=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
