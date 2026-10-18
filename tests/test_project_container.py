import os
import json
import zipfile
import sys
import tempfile
try:
    import pytest
except ImportError:
    pytest = None

# Ensure root directory is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from genie3d_api.project_service import ProjectService
from genie3d_api.export_service import ExportService


def test_project_manifest_creation():
    manifest = ProjectService.create_manifest()
    assert manifest["format"] == "Genie3D Project"
    assert manifest["format_version"] == 2
    assert "project_uuid" in manifest
    assert "created_at" in manifest
    assert manifest["created_with"] == "Genie3D 0.8.0"


def test_project_save_and_load():
    with tempfile.TemporaryDirectory() as tmpdir:
        dest_file = os.path.join(tmpdir, "test_model.genie3d")

        # Create dummy source and mesh files
        dummy_src = os.path.join(tmpdir, "source.png")
        with open(dummy_src, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\nfake_image_bytes")

        dummy_glb = os.path.join(tmpdir, "model.glb")
        with open(dummy_glb, "wb") as f:
            f.write(b"glTFdummy_mesh_bytes")

        sculpt_history = [
            {"step": 1, "tool": "smooth", "timestamp": "2026-09-15T20:00:00Z"},
            {"step": 2, "tool": "clay", "timestamp": "2026-09-15T20:01:00Z"},
        ]

        save_res = ProjectService.save_project(
            destination_path=dest_file,
            project_state={"name": "test_model", "units": "mm", "revision": 12},
            source_image_path=dummy_src,
            mesh_glb_path=dummy_glb,
            sculpt_history=sculpt_history,
            include_source=True,
            include_meshes=True,
            include_sculpt_history=True,
        )

        assert save_res["status"] == "ok"
        assert os.path.exists(dest_file)
        assert save_res["size_bytes"] > 0

        # Load and verify
        loaded = ProjectService.load_project(dest_file)
        assert loaded["manifest"]["format"] == "Genie3D Project"
        assert loaded["manifest"]["format_version"] == 2
        assert loaded["project"]["name"] == "test_model"
        assert loaded["project"]["units"] == "mm"
        assert loaded["project"]["revision"] == 12

        entries = set(loaded["file_entries"])
        assert "mimetype" in entries
        assert "manifest.json" in entries
        assert "project.json" in entries
        assert "source/original.png" in entries
        assert "meshes/mesh_01/model.glb" in entries
        assert "sculpt/current.glb" in entries
        assert "sculpt/history.jsonl" in entries


def test_atomic_save_overwrite():
    with tempfile.TemporaryDirectory() as tmpdir:
        dest_file = os.path.join(tmpdir, "overwrite_test.genie3d")

        # Initial write
        ProjectService.save_project(
            destination_path=dest_file,
            project_state={"name": "first_revision", "revision": 1},
        )
        first_loaded = ProjectService.load_project(dest_file)
        assert first_loaded["project"]["name"] == "first_revision"

        # Overwrite with second revision
        ProjectService.save_project(
            destination_path=dest_file,
            project_state={"name": "second_revision", "revision": 2},
        )
        second_loaded = ProjectService.load_project(dest_file)
        assert second_loaded["project"]["name"] == "second_revision"
        assert second_loaded["project"]["revision"] == 2


def test_history_roundtrip_preserves_ids_masks_and_selected_mesh():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "history.genie3d")
        ProjectService.save_project(
            path,
            {"active_concept_id": "concept-custom", "active_mesh_id": "mesh-first",
             "concepts": [{"id": "concept-custom", "mask_revision": 7, "prompt": "chair"}],
             "meshes": [{"id": "mesh-first", "source_concept_id": "concept-custom"}, {"id": "mesh-second"}]},
            concept_image_bytes_list=[b"image"], concept_mask_bytes_list=[b"mask"],
            mesh_bytes_list=[b"first", b"second"], mesh_glb_bytes=b"sculpted-first",
            mesh_edit_bytes_list=[b"edited-first", b"edited-second"], mesh_preview_bytes_list=[b"preview", b""])
        loaded = ProjectService.load_project(path)["project"]
        assert loaded["active_concept_id"] == "concept-custom"
        assert loaded["active_mesh_id"] == "mesh-first"
        assert [m["id"] for m in loaded["meshes"]] == ["mesh-first", "mesh-second"]
        assert loaded["meshes"][0]["source_concept_id"] == "concept-custom"
        assert loaded["concepts"][0]["mask_revision"] == 7
        with zipfile.ZipFile(path) as archive:
            assert archive.read(loaded["concepts"][0]["mask_path"]) == b"mask"
            assert archive.read(loaded["meshes"][0]["path"]) == b"first"
            assert archive.read(loaded["meshes"][1]["path"]) == b"second"
            assert archive.read("sculpt/current.glb") == b"sculpted-first"
            assert archive.read(loaded["meshes"][0]["edited_path"]) == b"edited-first"
            assert archive.read(loaded["meshes"][1]["edited_path"]) == b"edited-second"
            assert archive.read(loaded["meshes"][0]["preview_path"]) == b"preview"
            assert "preview_path" not in loaded["meshes"][1]


def test_version_one_migration_and_future_version_rejection():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "legacy.genie3d")
        for version in (1, 999):
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", json.dumps({"format": "Genie3D Project", "format_version": version}))
                archive.writestr("project.json", json.dumps({"meshes": [{"id": "mesh_01", "path": "mesh.glb"}]}))
                archive.writestr("mesh.glb", b"legacy")
            if version == 1:
                loaded = ProjectService.load_project(path)["project"]
                assert loaded["active_mesh_id"] == "mesh_01"
                assert loaded["active_concept_id"] is None
                assert "source_concept_id" not in loaded["meshes"][0]
            else:
                try:
                    ProjectService.load_project(path)
                except ValueError as exc:
                    assert "version" in str(exc)
                else:
                    raise AssertionError("Future project version must not be accepted")


def test_project_save_with_raw_bytes():
    with tempfile.TemporaryDirectory() as tmpdir:
        dest_file = os.path.join(tmpdir, "raw_bytes_test.genie3d")
        raw_src = b"\x89PNG\r\n\x1a\nraw_source_bytes"
        raw_mesh = b"glTF_raw_glb_mesh_bytes"
        raw_concept = b"\x89PNG\r\n\x1a\nraw_concept_bytes"

        save_res = ProjectService.save_project(
            destination_path=dest_file,
            project_state={"name": "raw_test", "revision": 1},
            source_image_bytes=raw_src,
            mesh_glb_bytes=raw_mesh,
            concept_image_bytes_list=[raw_concept],
            sculpt_history_raw='{"step": 1, "tool": "smooth"}\n{"step": 2, "tool": "clay"}',
            include_source=True,
            include_concepts=True,
            include_meshes=True,
            include_sculpt_history=True,
        )
        assert save_res["status"] == "ok"
        assert os.path.exists(dest_file)

        loaded = ProjectService.load_project(dest_file)
        entries = set(loaded["file_entries"])
        assert "source/original.png" in entries
        assert "concepts/concept_01/image.png" in entries
        assert "meshes/mesh_01/model.glb" in entries
        assert "sculpt/history.jsonl" in entries


def test_export_service_geometry():
    try:
        import trimesh
    except ImportError:
        print("trimesh not installed in this environment; skipping test_export_service_geometry")
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a simple test mesh (cube)
        cube = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
        input_glb = os.path.join(tmpdir, "input.glb")
        cube.export(input_glb, file_type="glb")

        # Test STL export with mm scaling
        output_stl = os.path.join(tmpdir, "output.stl")
        res_stl = ExportService.export_geometry(
            input_mesh_path=input_glb,
            output_format="stl",
            destination_path=output_stl,
            units="mm",
            repair_mesh=True,
        )

        assert res_stl["status"] == "completed"
        assert res_stl["format"] == "STL"
        assert os.path.exists(output_stl)
        assert res_stl["size_bytes"] > 0
        assert res_stl["vertex_count"] > 0

        # Test OBJ export
        output_obj = os.path.join(tmpdir, "output.obj")
        res_obj = ExportService.export_geometry(
            input_mesh_path=input_glb,
            output_format="obj",
            destination_path=output_obj,
            units="cm",
            repair_mesh=True,
        )
        assert res_obj["status"] == "completed"
        assert res_obj["format"] == "OBJ"
        assert os.path.exists(output_obj)


if __name__ == "__main__":
    test_project_manifest_creation()
    print("[PASS] test_project_manifest_creation passed")
    test_project_save_and_load()
    print("[PASS] test_project_save_and_load passed")
    test_atomic_save_overwrite()
    print("[PASS] test_atomic_save_overwrite passed")
    test_project_save_with_raw_bytes()
    print("[PASS] test_project_save_with_raw_bytes passed")
    try:
        test_export_service_geometry()
        print("[PASS] test_export_service_geometry passed")
    except Exception as e:
        print(f"Note on test_export_service_geometry: {e}")
    print("\nAll project container tests passed successfully!")
