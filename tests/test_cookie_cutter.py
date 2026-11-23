import io
import unittest
from contextlib import contextmanager
from unittest.mock import patch
from PIL import Image, ImageDraw
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.cookie_cutter import read_image, trace_drawing, thin, clean_chain, sharp_corners, is_clean_drawing
from genie3d_api.cookie_cutter_routes import router
import numpy as np


def drawing():
    image = Image.new("RGB", (256, 256), "white")
    draw = ImageDraw.Draw(image)
    draw.ellipse((24, 24, 232, 232), outline="black", width=4)
    draw.ellipse((65, 75, 95, 105), outline="black", width=3)
    draw.ellipse((160, 75, 190, 105), outline="black", width=3)
    draw.line([(65, 145), (100, 175), (155, 175), (190, 145)], fill="black", width=3)
    return image


def png(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class CookieDrawingTests(unittest.TestCase):
    def test_drawing_preserves_outer_and_isolated_closed_and_open_features(self):
        result = trace_drawing(drawing())
        self.assertEqual(len(result["paths"]), 3)
        self.assertEqual(sum(p["closed"] for p in result["paths"]), 2)
        self.assertLess(len(result["points"]), 100)
        for path in result["paths"]:
            for x, y in path["points"]:
                self.assertTrue(80 <= x <= 920 and 80 <= y <= 920)
        self.assertEqual(result, trace_drawing(drawing()))

    def test_white_and_silhouette_do_not_claim_interior_features(self):
        for image in [Image.new("RGB", (64, 64), "white"), Image.new("RGB", (64, 64), "black")]:
            with self.assertRaises(ValueError):
                trace_drawing(image)
        image = Image.new("RGB", (64, 64), "white")
        ImageDraw.Draw(image).rectangle((10, 10, 50, 50), fill="black")
        # A filled silhouette is not a clean drawing: its skeleton may have
        # branches, but cannot provide semantic facial features.
        with self.assertRaises(ValueError):
            trace_drawing(image)

    def test_bounded_decode_alpha_and_invalid_parameters(self):
        image = Image.new("RGBA", (1200, 1200), (0, 0, 0, 0))
        decoded = read_image(png(image))
        self.assertEqual(decoded.size, (768, 768))
        self.assertEqual(decoded.getpixel((0, 0)), (255, 255, 255))
        for payload in [b"", b"garbage", b"x" * (20 * 1024 * 1024 + 1)]:
            with self.assertRaises((ValueError, OSError)):
                read_image(payload)
        with self.assertRaises(ValueError):
            trace_drawing(drawing(), threshold=0)

    def test_thinning_retains_single_pixel_loop(self):
        mask = np.zeros((12, 12), dtype=np.uint8)
        mask[2, 2:10] = mask[9, 2:10] = 1
        mask[2:10, 2] = mask[2:10, 9] = 1
        self.assertTrue(np.array_equal(thin(mask), mask))

    def test_raster_noise_is_removed_without_rounding_a_real_corner(self):
        straight = [[x, 30 + (x % 2)] for x in range(12, 110)]
        result = clean_chain(straight, False)
        self.assertEqual(len(result), 2)
        self.assertTrue(np.max(np.abs(result[:, 1] - 30.5)) <= .5)
        corner = [[x, 20] for x in range(10, 51)] + [[50, y] for y in range(21, 71)]
        result = clean_chain(corner, False)
        self.assertEqual(len(result), 3)
        self.assertLess(np.linalg.norm(result[1] - [50, 20]), 1.5)
        self.assertEqual(sharp_corners(result, False), [1])

    def test_flat_cartoon_fills_do_not_become_spurious_impression_branches(self):
        image = Image.new('RGB', (256, 256), 'white')
        draw = ImageDraw.Draw(image)
        draw.rectangle((24, 24, 232, 232), fill=(80, 140, 210), outline='black', width=4)
        draw.line((60, 80, 195, 80), fill='black', width=3)
        draw.ellipse((80, 130, 175, 195), outline='black', width=3)
        self.assertTrue(is_clean_drawing(image))
        result = trace_drawing(image)
        self.assertEqual(len(result['paths']), 2)
        self.assertEqual(sum(path['closed'] for path in result['paths']), 1)
        line = next(path for path in result['paths'] if not path['closed'])
        self.assertEqual(len(line['points']), 2)
        self.assertLess(abs(line['points'][0][1] - line['points'][1][1]), 1)

    def test_transparent_cartoon_uses_opacity_for_outline_and_black_ink_for_details(self):
        image = Image.new('RGBA', (256, 256), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((24, 24, 232, 232), fill='white', outline='black', width=3)
        draw.rectangle((20, 120, 30, 130), fill=(255, 255, 255, 0))
        draw.line((65, 95, 190, 95), fill='black', width=3)
        decoded = read_image(png(image))
        result = trace_drawing(decoded)
        self.assertEqual(len(result['paths']), 1)
        xs, ys = np.array(result['points']).T
        self.assertLess(xs.min(), 90)
        self.assertGreater(xs.max(), 910)
        self.assertGreater(ys.max() - ys.min(), 820)

    def test_routes_separate_cpu_trace_from_reference_aware_ai(self):
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        payload = png(drawing())
        with patch("genie3d_api.orchestrator.model_orchestrator.get_orchestrator") as getter:
            response = client.post("/cookie-cutter/trace", files={"image": ("drawing.png", payload)})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertFalse(response.json()["ai"])
            getter.assert_not_called()
            getter.return_value.generate_cookie_lineart.return_value = payload
            response = client.post("/cookie-cutter/lineart", files={"image": ("drawing.png", payload)})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()['method'], 'direct')
            self.assertFalse(response.json()['ai'])
            getter.assert_not_called()
            photo = Image.fromarray(np.stack((*np.meshgrid(np.arange(256, dtype=np.uint8), np.arange(256, dtype=np.uint8)), np.full((256, 256), 90, dtype=np.uint8)), axis=-1))
            self.assertFalse(is_clean_drawing(photo))
            photo_payload = png(photo)
            response = client.post("/cookie-cutter/lineart", files={"image": ("photo.png", photo_payload)})
            self.assertEqual(response.status_code, 200, response.text)
            source = getter.return_value.generate_cookie_lineart.call_args.args[0]
            self.assertEqual(source.getpixel((10, 10)), photo.getpixel((10, 10)))
            self.assertEqual(response.json()["model_id"], "flux2-klein-4b")
            response = client.post("/cookie-cutter/lineart", files={"image": ("photo.png", photo_payload)}, data={"description": "friendly fox"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(getter.return_value.generate_cookie_lineart.call_args.kwargs["description"], "friendly fox")
            getter.return_value.generate_cookie_lineart.side_effect = RuntimeError("Another generation is running.")
            response = client.post("/cookie-cutter/lineart", files={"image": ("photo.png", photo_payload)})
            self.assertEqual(response.status_code, 409)
        response = client.post("/cookie-cutter/trace", files={"image": ("bad.png", b"bad")})
        self.assertEqual(response.status_code, 400)

    def test_orchestrator_passes_reference_and_releases_on_success_and_failure(self):
        from genie3d_api.orchestrator.model_orchestrator import ModelOrchestrator
        instance = ModelOrchestrator()
        ownership = []

        @contextmanager
        def reservation():
            ownership.append("acquire")
            try:
                yield
            finally:
                ownership.append("release")

        image = drawing()
        with patch.object(instance, "_hardware_reservation", reservation), patch.object(instance, "purge_gpu_memory") as purge, patch.object(instance, "_get_or_load_adapter_for_model") as load:
            load.return_value.generate.return_value = b"png"
            self.assertEqual(instance.generate_cookie_lineart(image), b"png")
            request = load.return_value.generate.call_args.args[0]
            self.assertIs(request["image"], image)
            self.assertIn("eyes", request["prompt"])
            self.assertFalse(instance.is_busy())
            purge.assert_called_once()
            instance.generate_cookie_lineart(image, description="friendly fox")
            self.assertIn("friendly fox", load.return_value.generate.call_args.args[0]["prompt"])
            load.side_effect = RuntimeError("load failed")
            with self.assertRaisesRegex(RuntimeError, "load failed"):
                instance.generate_cookie_lineart(image)
            self.assertEqual(purge.call_count, 3)
            self.assertFalse(instance.is_busy())
        self.assertEqual(ownership, ["acquire", "release"] * 3)

    def test_diffusers_adapter_forwards_reference_and_refuses_incompatible_models(self):
        from types import SimpleNamespace
        from genie3d_api.orchestrator.diffusers_adapter import DiffusersAdapter
        from genie3d_api.orchestrator.base_adapter import RuntimeState
        from unittest.mock import Mock
        image = drawing()
        adapter = DiffusersAdapter("test", {"capabilities": {"image_editing": True}})
        adapter.pipeline = Mock(return_value=SimpleNamespace(images=[image]))
        adapter._set_state(RuntimeState.READY)
        with patch("genie3d_api.orchestrator.diffusers_adapter.torch") as torch:
            torch.cuda.is_available.return_value = False
            result = adapter.generate({"prompt": "line drawing", "image": image})
            self.assertEqual(read_image(result).size, image.size)
            self.assertIs(adapter.pipeline.call_args.kwargs["image"], image)
            adapter.manifest["capabilities"]["image_editing"] = False
            with self.assertRaisesRegex(ValueError, "reference image editing"):
                adapter.generate({"prompt": "line drawing", "image": image})


if __name__ == "__main__":
    unittest.main()
