"""End-to-end verification for Genie3D Dual Material Intelligence Integration:
- Toggle A: Advanced PBR (SUPRA-Tex)
- Toggle B: Semantic Materials (MaterialSeg3D)
- Test A: Car (Painted Metal, Glass, Rubber, Metal)
- Test B: Dog (Fur, Skin)
- Single toggles, combined toggles, unobserved face completion, and GLB multi-slot export.
"""

from __future__ import annotations

import os
import tempfile
import numpy as np
from PIL import Image, ImageDraw
import unittest
from unittest.mock import patch
import pygltflib
import trimesh

from genie3d_api.materials import (
    get_material_capabilities,
    run_material_intelligence_pipeline,
)


def _create_car_mesh_and_reference(tmp_dir: str) -> tuple[trimesh.Trimesh, str]:
    """Build a multi-part 3D car mesh (body, cabin, 4 wheels) and matching RGBA reference photo."""
    body = trimesh.creation.box(extents=[2.2, 0.55, 1.1])
    body.apply_translation([0.0, 0.42, 0.0])

    cabin = trimesh.creation.box(extents=[1.2, 0.48, 0.92])
    cabin.apply_translation([0.0, 0.88, 0.0])

    wheels = []
    for wx in (-0.72, 0.72):
        for wz in (-0.52, 0.52):
            wheel = trimesh.creation.cylinder(radius=0.26, height=0.22, sections=20)
            # Rotate cylinder axis along Z
            rot = trimesh.transformations.rotation_matrix(np.pi / 2.0, [1.0, 0.0, 0.0])
            wheel.apply_transform(rot)
            wheel.apply_translation([wx, 0.22, wz])
            wheels.append(wheel)

    car_mesh = trimesh.util.concatenate([body, cabin, *wheels])
    car_mesh = car_mesh.subdivide()

    # Create 512x512 RGBA reference image of a red sports car with glass cabin, dark rubber tires, chrome hubs
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Red painted metal car body (middle)
    draw.rounded_rectangle([60, 210, 452, 360], radius=24, fill=(215, 28, 38, 255))
    # Red roof cap (top edge of cabin)
    draw.rounded_rectangle([135, 115, 375, 145], radius=10, fill=(210, 25, 35, 255))
    # Cool blue-grey tinted glass cabin windows (upper middle)
    draw.polygon([(145, 142), (365, 142), (400, 215), (112, 215)], fill=(125, 165, 195, 255))
    # Metallic front grille / trim
    draw.rectangle([215, 275, 297, 320], fill=(210, 215, 222, 255))

    # Front & rear dark matte rubber tires
    draw.ellipse([95, 305, 205, 415], fill=(32, 34, 38, 255))
    draw.ellipse([307, 305, 417, 415], fill=(32, 34, 38, 255))

    # Metallic alloy wheel rims inside tires
    draw.ellipse([125, 335, 175, 385], fill=(205, 210, 218, 255))
    draw.ellipse([337, 335, 387, 385], fill=(205, 210, 218, 255))

    ref_path = os.path.join(tmp_dir, "car_reference.png")
    img.save(ref_path)
    return car_mesh, ref_path


def _create_dog_mesh_and_reference(tmp_dir: str) -> tuple[trimesh.Trimesh, str]:
    """Build a 3D organic dog mesh (body, head, snout, ears, paws) and textured golden-fur RGBA photo."""
    torso = trimesh.creation.icosphere(subdivisions=2, radius=0.55)
    torso.apply_scale([1.1, 0.85, 1.35])
    torso.apply_translation([0.0, 0.55, 0.0])

    head = trimesh.creation.icosphere(subdivisions=2, radius=0.38)
    head.apply_translation([0.0, 1.02, 0.48])

    snout = trimesh.creation.icosphere(subdivisions=2, radius=0.18)
    snout.apply_scale([0.85, 0.75, 1.35])
    snout.apply_translation([0.0, 0.96, 0.84])

    paws = []
    for px in (-0.32, 0.32):
        for pz in (-0.42, 0.42):
            paw = trimesh.creation.icosphere(subdivisions=1, radius=0.16)
            paw.apply_translation([px, 0.08, pz])
            paws.append(paw)

    dog_mesh = trimesh.util.concatenate([torso, head, snout, *paws])

    # Synthesize 512x512 RGBA image of a golden-brown furry dog with high-frequency coat strands + dark nose + pink tongue
    rng = np.random.default_rng(42)
    rgba = np.zeros((512, 512, 4), dtype=np.uint8)

    yy, xx = np.meshgrid(np.arange(512), np.arange(512), indexing="ij")
    # Body + head silhouette
    in_body = ((xx - 256) / 145.0) ** 2 + ((yy - 310) / 140.0) ** 2 <= 1.0
    in_head = ((xx - 256) / 105.0) ** 2 + ((yy - 165) / 95.0) ** 2 <= 1.0
    fg = in_body | in_head

    # Golden-brown fur with high-frequency directional strand modulation
    strands = (
        np.sin(xx * 0.65 + yy * 0.25) * 28.0
        + np.cos(xx * 0.35 - yy * 0.85) * 24.0
        + rng.normal(0.0, 18.0, size=(512, 512))
    )
    r_fur = np.clip(182.0 + strands, 75, 240).astype(np.uint8)
    g_fur = np.clip(132.0 + strands * 0.78, 50, 205).astype(np.uint8)
    b_fur = np.clip(72.0 + strands * 0.45, 25, 145).astype(np.uint8)

    rgba[fg, 0] = r_fur[fg]
    rgba[fg, 1] = g_fur[fg]
    rgba[fg, 2] = b_fur[fg]
    rgba[fg, 3] = 255

    # Smooth dark nose & eyes (skin/keratin)
    in_nose = ((xx - 256) / 28.0) ** 2 + ((yy - 182) / 20.0) ** 2 <= 1.0
    in_left_eye = ((xx - 216) / 12.0) ** 2 + ((yy - 142) / 12.0) ** 2 <= 1.0
    in_right_eye = ((xx - 296) / 12.0) ** 2 + ((yy - 142) / 12.0) ** 2 <= 1.0
    skin_dark = in_nose | in_left_eye | in_right_eye
    rgba[skin_dark, 0] = 28
    rgba[skin_dark, 1] = 24
    rgba[skin_dark, 2] = 26

    # Smooth pink tongue / muzzle skin below nose
    in_tongue = ((xx - 256) / 22.0) ** 2 + ((yy - 222) / 26.0) ** 2 <= 1.0
    rgba[in_tongue, 0] = 225
    rgba[in_tongue, 1] = 128
    rgba[in_tongue, 2] = 142

    ref_path = os.path.join(tmp_dir, "dog_reference.png")
    Image.fromarray(rgba, mode="RGBA").save(ref_path)
    return dog_mesh, ref_path


def test_capabilities_report_truthfully():
    caps = get_material_capabilities()
    assert "advanced_pbr" in caps
    assert "semantic_materials" in caps
    assert caps["advanced_pbr"]["available"] is True
    assert caps["semantic_materials"]["available"] is True
    assert caps["semantic_materials"]["experimental"] is True


def test_car_dual_material_intelligence():
    """Test A — Car: Verify Toggle A (SUPRA-Tex), Toggle B (MaterialSeg3D), and Combined."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        car_mesh, ref_path = _create_car_mesh_and_reference(tmp_dir)

        # 1. Toggle A only: Advanced PBR (SUPRA-Tex)
        pbr_obj, pbr_report = run_material_intelligence_pipeline(
            car_mesh,
            reference_image_path=ref_path,
            advanced_pbr=True,
            semantic_materials=False,
            work_dir=os.path.join(tmp_dir, "car_pbr"),
        )
        assert pbr_report["advanced_pbr"]["applied"] is True
        assert isinstance(pbr_obj, trimesh.Trimesh)
        assert pbr_obj.visual.uv is not None
        assert len(pbr_obj.visual.uv) == len(pbr_obj.vertices)
        mat = pbr_obj.visual.material
        assert mat.baseColorTexture is not None
        assert mat.metallicRoughnessTexture is not None
        assert mat.normalTexture is not None

        # Verify unobserved/back-side UV texels are completed (not black/empty)
        albedo_arr = np.asarray(mat.baseColorTexture)
        assert float(np.mean(albedo_arr)) > 40.0

        # 2. Toggle B only: Semantic Materials (MaterialSeg3D)
        sem_obj, sem_report = run_material_intelligence_pipeline(
            car_mesh,
            reference_image_path=ref_path,
            advanced_pbr=False,
            semantic_materials=True,
            work_dir=os.path.join(tmp_dir, "car_sem"),
        )
        assert sem_report["semantic_materials"]["applied"] is True
        assert sem_report["semantic_materials"]["metadata"]["domain"] == "vehicle"
        slot_names = set(sem_report["semantic_materials"]["metadata"]["slot_names"])
        assert "Mat_Painted_Metal" in slot_names
        assert "Mat_Glass" in slot_names
        assert "Mat_Rubber" in slot_names

        # Export multi-slot GLB and inspect glTF materials with pygltflib
        glb_path = os.path.join(tmp_dir, "car_semantic.glb")
        sem_obj.export(glb_path)
        gltf = pygltflib.GLTF2().load(glb_path)
        exported_mat_names = {m.name for m in gltf.materials if m.name}
        assert "Mat_Painted_Metal" in exported_mat_names
        assert "Mat_Glass" in exported_mat_names
        assert "Mat_Rubber" in exported_mat_names

        # Verify physical roughness/metallic values match MIO/MIO++ specs
        by_name = {m.name: m for m in gltf.materials if m.name}
        painted_pbr = by_name["Mat_Painted_Metal"].pbrMetallicRoughness
        glass_pbr = by_name["Mat_Glass"].pbrMetallicRoughness
        rubber_pbr = by_name["Mat_Rubber"].pbrMetallicRoughness
        assert abs(painted_pbr.metallicFactor - 0.80) < 0.05
        assert abs(painted_pbr.roughnessFactor - 0.20) < 0.05
        assert abs(glass_pbr.roughnessFactor - 0.00) < 0.05
        assert abs(rubber_pbr.roughnessFactor - 0.90) < 0.05

        # 3. Combined: Both Advanced PBR + Semantic Materials ON
        both_obj, both_report = run_material_intelligence_pipeline(
            car_mesh,
            reference_image_path=ref_path,
            advanced_pbr=True,
            semantic_materials=True,
            work_dir=os.path.join(tmp_dir, "car_both"),
        )
        assert both_report["advanced_pbr"]["applied"] is True
        assert both_report["semantic_materials"]["applied"] is True
        assert isinstance(both_obj, trimesh.Scene)
        for geom in both_obj.geometry.values():
            assert geom.visual.material.baseColorTexture is not None
            assert geom.visual.material.metallicRoughnessTexture is not None
            assert geom.visual.material.normalTexture is not None


def test_dog_dual_material_intelligence():
    """Test B — Dog: Verify organic Fur/Skin segmentation and SUPRA-Tex coat detail preservation."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        dog_mesh, ref_path = _create_dog_mesh_and_reference(tmp_dir)

        both_obj, report = run_material_intelligence_pipeline(
            dog_mesh,
            reference_image_path=ref_path,
            advanced_pbr=True,
            semantic_materials=True,
            work_dir=os.path.join(tmp_dir, "dog_both"),
        )
        assert report["advanced_pbr"]["applied"] is True
        assert report["semantic_materials"]["applied"] is True
        assert report["semantic_materials"]["metadata"]["domain"] == "organic"
        assert report["semantic_materials"]["metadata"]["topology_rebuilt"] is True
        slot_names = set(report["semantic_materials"]["metadata"]["slot_names"])
        assert "Mat_Fur" in slot_names
        assert "Mat_Skin" in slot_names
        assert sum(geom.faces.shape[0] for geom in both_obj.geometry.values()) == len(dog_mesh.faces)

        # Check GLB export preserves Mat_Fur and Mat_Skin
        glb_path = os.path.join(tmp_dir, "dog_both.glb")
        both_obj.export(glb_path)
        gltf = pygltflib.GLTF2().load(glb_path)
        exported_mat_names = {m.name for m in gltf.materials if m.name}
        assert "Mat_Fur" in exported_mat_names
        assert "Mat_Skin" in exported_mat_names


class DualMaterialIntelligenceTests(unittest.TestCase):
    def setUp(self):
        # These fixtures qualify the local heuristic, separately from real
        # inference qualification. Installed models must not change the suite.
        from genie3d_api.materials.material_seg3d_provider import MaterialSeg3DProvider
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        provider = MaterialSeg3DProvider(weights_dir=directory.name)
        override = patch('genie3d_api.materials.get_material_seg3d_provider', return_value=provider)
        override.start()
        self.addCleanup(override.stop)
        from genie3d_api.materials.supra_tex_provider import SupraTexMaterialProvider
        pbr_override = patch('genie3d_api.materials.get_supra_tex_provider',
                             return_value=SupraTexMaterialProvider(allow_local_heuristic=True))
        pbr_override.start()
        self.addCleanup(pbr_override.stop)

    def test_capabilities(self):
        test_capabilities_report_truthfully()

    def test_car_pipeline(self):
        test_car_dual_material_intelligence()

    def test_dog_pipeline(self):
        test_dog_dual_material_intelligence()


if __name__ == "__main__":
    unittest.main()
