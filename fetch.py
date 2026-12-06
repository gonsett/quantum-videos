"""Baja de Poly Haven (CC0) las texturas, modelos y el cielo que usa la escena.
Corre en la máquina de la nube antes de Blender: python3 fetch.py assets/"""
import json, os, sys, urllib.request, concurrent.futures as cf

OUT = sys.argv[1] if len(sys.argv) > 1 else 'assets'
TEX = ['leafy_grass', 'asphalt_02', 'concrete_pavement', 'rectangular_paving', 'white_plaster_02',
       'white_sandstone_blocks_02', 'white_oak_veneer', 'herringbone_parquet', 'smooth_concrete_floor',
       'wood_floor_deck', 'grey_roof_tiles', 'concrete_tile_facade', 'exterior_wall_cladding',
       'stacked_stone_wall', 'rough_linen', 'wool_boucle', 'large_grey_tiles', 'brown_mud_leaves_01',
       'american_walnut_veneer', 'grey_oak_veneer_01', 'oak_veneer_01', 'marble_01', 'brown_leather',
       'long_white_tiles', 'marble_tiles', 'grey_tiles', 'velour_velvet']
MOD = ['island_tree_01', 'island_tree_02', 'island_tree_03', 'jacaranda_tree', 'tree_small_02',
       'shrub_01', 'shrub_02', 'shrub_03', 'shrub_04', 'potted_plant_01', 'potted_plant_02', 'potted_plant_04',
       'planter_box_01', 'street_lamp_01', 'outdoor_table_chair_set_01', 'modular_street_seating',
       'sofa_03', 'sofa_02', 'modern_arm_chair_01', 'modern_coffee_table_01', 'modern_coffee_table_02',
       'dining_table', 'dining_chair_02', 'modern_ceiling_lamp_01', 'modern_wooden_cabinet',
       'side_table_01', 'throw_pillows_01', 'mid_century_lounge_chair', 'ceramic_vase_03',
       'standing_picture_frame_01', 'pachira_aquatica_01', 'covered_car', 'painted_wooden_bench',
       'ceramic_vase_01', 'ceramic_vase_02', 'ceramic_vase_04', 'coffee_table_round_01',
       'standing_picture_frame_02', 'wicker_basket_02', 'Ottoman_01', 'hanging_picture_frame_01']
HDRI = 'qwantani_late_afternoon_puresky'
MAPS = {'Diffuse': 'diff', 'nor_gl': 'nor', 'Rough': 'rough', 'AO': 'ao', 'Displacement': 'disp'}


def api(i):
    with urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{i}',
                                headers={'User-Agent': 'cornisa-render'})) as r:
        return json.load(r)


def baja(url, dst):
    if os.path.exists(dst):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'cornisa-render'})
    with urllib.request.urlopen(req) as r, open(dst + '.tmp', 'wb') as f:
        f.write(r.read())
    os.replace(dst + '.tmp', dst)


trabajos = []
for t in TEX:
    d = api(t)
    for k, n in MAPS.items():
        if k in d:
            trabajos.append((d[k]['2k']['jpg']['url'], f'{OUT}/tex/{t}/{n}.jpg'))
for m in MOD:
    d = api(m)
    if '1k' not in d.get('gltf', {}):
        print('sin gltf 1k, se saltea', m); continue
    g = d['gltf']['1k']['gltf']
    trabajos.append((g['url'], f'{OUT}/mod/{m}/{m}.gltf'))
    for rel, v in g['include'].items():
        trabajos.append((v['url'], f'{OUT}/mod/{m}/{rel}'))
h = api(HDRI)
trabajos.append((h['hdri']['4k']['exr']['url'], f'{OUT}/cielo.exr'))

with cf.ThreadPoolExecutor(16) as ex:
    list(ex.map(lambda a: baja(*a), trabajos))
print('assets listos', len(trabajos))
