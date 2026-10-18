"""CPU contact sheet for exported GLB geometry and baked color; no model inference."""
from pathlib import Path
import argparse
import sys
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from numba import njit
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_evidence import project
from scripts.diagnostics.fusion_benchmark import camera


@njit(cache=True)
def raster(uv, z, faces, tex_uv, texture, normals, size, textured):
    depth = np.full((size, size), np.inf)
    output = np.full((size, size, 3), 24, np.uint8)
    for fi, face in enumerate(faces):
        a, b, c = uv[face[0]], uv[face[1]], uv[face[2]]
        zz = z[face]
        if np.min(zz) <= 0:
            continue
        x0, x1 = max(0, int(np.floor(min(a[0], b[0], c[0])))), min(size-1, int(np.ceil(max(a[0], b[0], c[0]))))
        y0, y1 = max(0, int(np.floor(min(a[1], b[1], c[1])))), min(size-1, int(np.ceil(max(a[1], b[1], c[1]))))
        den = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den) < 1e-8:
            continue
        light = .3+.7*abs(normals[fi, 2])
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                wa = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
                wb = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
                wc = 1-wa-wb
                if min(wa, wb, wc) < 0:
                    continue
                inv = wa/zz[0]+wb/zz[1]+wc/zz[2]
                distance = 1/inv
                if distance >= depth[y, x]:
                    continue
                depth[y, x] = distance
                if textured:
                    t = (tex_uv[face[0]]*wa/zz[0]+tex_uv[face[1]]*wb/zz[1]+tex_uv[face[2]]*wc/zz[2])/inv
                    tx = min(texture.shape[1]-1, max(0, int(t[0]*(texture.shape[1]-1))))
                    ty = min(texture.shape[0]-1, max(0, int((1-t[1])*(texture.shape[0]-1))))
                    for channel in range(3):
                        output[y, x, channel] = int(texture[ty, tx, channel]*light)
                else:
                    for channel in range(3):
                        output[y, x, channel] = int(220*light)
    return output


def inspect(path, output):
    mesh = trimesh.load(path, force='mesh', process=False)
    vertices = (mesh.vertices-mesh.bounds.mean(0))/max(mesh.extents)
    tex_uv = getattr(mesh.visual, 'uv', np.zeros((len(vertices), 2)))
    if tex_uv is None:
        tex_uv = np.zeros((len(vertices), 2))
    material = getattr(mesh.visual, 'material', None)
    texture = getattr(material, 'baseColorTexture', None)
    has_texture = texture is not None
    if texture is None:
        texture = Image.new('RGB', (1, 1), (180, 180, 180))
    texture = np.asarray(texture.convert('RGB'))
    size = 320
    sheet = Image.new('RGB', (size*4, (size+28)*2), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    k = np.array([[size*1.4, 0, size/2], [0, size*1.4, size/2], [0, 0, 1.]])
    for row, textured in enumerate((False, True)):
        for column, angle in enumerate(np.deg2rad([35, 125, 215, 305])):
            e = camera(angle, 2.0)
            uv, z = project(vertices, k, e)
            rgb = raster(uv, z, mesh.faces, tex_uv, texture, mesh.face_normals@e[:3, :3].T, size, textured)
            sheet.paste(Image.fromarray(rgb), (column*size, row*(size+28)+28))
            label = ('Baked color' if has_texture else 'Neutral material') if textured else 'Geometry'
            draw.text((column*size+8, row*(size+28)+8), f'{label} / orbit {column+1}', fill='white')
    sheet.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mesh')
    parser.add_argument('output')
    args = parser.parse_args()
    inspect(args.mesh, args.output)
