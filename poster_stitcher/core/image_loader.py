import os
from PIL import Image, ImageOps
from poster_stitcher.utils.helpers import is_supported_image


def load(path: str) -> tuple[Image.Image, dict]:
    metadata = get_metadata(path)
    if metadata.get("error"):
        return None, metadata
    try:
        img = Image.open(path)
        img = ImageOps.exif_transpose(img) or img
        if img.mode == "RGBA":
            pass
        elif img.mode != "RGB":
            img = img.convert("RGB")
        return img, metadata
    except Exception as e:
        return None, {"path": path, "error": str(e)}


def get_metadata(path: str) -> dict:
    base = {
        "path": path,
        "filename": os.path.basename(os.path.normpath(path)),
        "width": 0,
        "height": 0,
        "format": "",
        "file_size": 0,
        "error": None,
    }
    if not os.path.isfile(path):
        base["error"] = "文件不存在"
        return base
    if not is_supported_image(path):
        base["error"] = "不支持的图片格式"
        return base
    try:
        file_size = os.path.getsize(path)
        base["file_size"] = file_size
        with Image.open(path) as img:
            base["width"] = img.width
            base["height"] = img.height
            base["format"] = img.format or ""
        return base
    except Exception as e:
        base["error"] = str(e)
        return base


def load_thumbnail(path: str, max_size: tuple = (120, 120)) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img) or img
    img.thumbnail(max_size, Image.Resampling.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    return img
