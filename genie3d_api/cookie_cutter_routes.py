import asyncio
import base64
import io
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image
from genie3d_api.cookie_cutter import MAX_IMAGE_BYTES, read_image, trace_drawing, is_clean_drawing

router = APIRouter(prefix="/cookie-cutter", tags=["cookie-cutter"])


async def drawing_request(image, threshold, minimum_length, ai, description=""):
    payload = await image.read(MAX_IMAGE_BYTES + 1)
    try:
        source = await asyncio.to_thread(read_image, payload)
        generated = ai and not await asyncio.to_thread(is_clean_drawing, source)
        if generated:
            from genie3d_api.orchestrator.model_orchestrator import get_orchestrator
            # The synchronous orchestrator retains admission until inference and
            # actual model-owner cleanup finish, even if the HTTP client closes.
            png = await asyncio.to_thread(get_orchestrator().generate_cookie_lineart, source, description=description)
            source = read_image(png)
        else:
            buffer = io.BytesIO()
            encoded = source
            if '_cutter_alpha' in source.info:
                encoded = source.convert('RGBA')
                encoded.putalpha(Image.frombytes('L', source.size, source.info['_cutter_alpha']))
            encoded.save(buffer, format="PNG")
            png = buffer.getvalue()
        result = await asyncio.to_thread(trace_drawing, source, threshold, minimum_length)
        return {**result, "png_b64": base64.b64encode(png).decode("ascii"), "ai": generated,
                "method": "generated" if generated else "direct",
                "model_id": "flux2-klein-4b" if generated else None}
    except MemoryError as error:
        raise HTTPException(409, "Not enough memory to prepare the drawing. Close memory-heavy apps and retry.") from error
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error)) from error
    except RuntimeError as error:
        raise HTTPException(409, str(error)) from error


def _validate_drawing_params(threshold: int, minimum_length: int) -> None:
    if not 40 <= threshold <= 220 or not 3 <= minimum_length <= 40:
        raise HTTPException(400, "Invalid drawing threshold or minimum detail length.")


@router.post("/lineart")
async def prepare_lineart(image: UploadFile = File(...), threshold: int = Form(160), minimum_length: int = Form(8), description: str = Form("", max_length=2000)):
    _validate_drawing_params(threshold, minimum_length)
    return await drawing_request(image, threshold, minimum_length, True, description)


@router.post("/trace")
async def trace_lineart(image: UploadFile = File(...), threshold: int = Form(160), minimum_length: int = Form(8)):
    _validate_drawing_params(threshold, minimum_length)
    return await drawing_request(image, threshold, minimum_length, False)
