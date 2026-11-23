"""One local, reference-aware Klein edit; keeps private images out of source/docs."""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--http", action="store_true", help="Use the refreshed managed API, avoiding a second Torch process")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    with urllib.request.urlopen("http://127.0.0.1:8765/health", timeout=5) as response:
        health = json.load(response)
    if health.get("lifecycle_state") != "IDLE":
        raise RuntimeError("Existing API must be idle for this isolated model diagnostic.")
    from PIL import Image, ImageOps
    with Image.open(args.image) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        image.thumbnail((768, 768))
    started = time.monotonic()
    if args.http:
        import base64
        import io
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        boundary = "GenieCookieDrawingDiagnostic"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"reference.png\"\r\nContent-Type: image/png\r\n\r\n".encode()
                + buffer.getvalue() + f"\r\n--{boundary}--\r\n".encode())
        request = urllib.request.Request("http://127.0.0.1:8765/cookie-cutter/lineart", data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(request, timeout=600) as response:
            drawing = json.load(response)
        (output / "lineart.png").write_bytes(base64.b64decode(drawing.pop("png_b64")))
        (output / "drawing.json").write_text(json.dumps(drawing))
        with urllib.request.urlopen("http://127.0.0.1:8765/health", timeout=5) as response:
            health = json.load(response)
        report = {"seconds": time.monotonic() - started, "strokes": len(drawing["paths"]),
                  "outline_points": len(drawing["points"]), "health": health, "transport": "managed-api"}
        (output / "report.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report))
        return
    from genie3d_api.orchestrator.model_orchestrator import get_orchestrator
    orchestrator = get_orchestrator()
    result = orchestrator.generate_cookie_lineart(image)
    (output / "lineart.png").write_bytes(result)
    from genie3d_api.cookie_cutter import read_image, trace_drawing
    drawing = trace_drawing(read_image(result))
    (output / "drawing.json").write_text(json.dumps(drawing))
    report = {"seconds": time.monotonic() - started, "bytes": len(result),
              "adapter_released": orchestrator._active_adapter is None,
              "busy_released": not orchestrator.is_busy(),
              "strokes": len(drawing["paths"]), "outline_points": len(drawing["points"])}
    (output / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
