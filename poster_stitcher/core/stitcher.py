from PIL import Image

DIR_VERTICAL = "vertical"
DIR_HORIZONTAL = "horizontal"
ALIGN_UNIFORM_WIDTH = "uniform_width"
ALIGN_UNIFORM_SCALE = "uniform_scale"
ALIGN_ORIGINAL_SIZE = "original_size"


def resize_to_width(img: Image.Image, target_width: int) -> Image.Image:
    ratio = target_width / img.width
    new_height = int(img.height * ratio)
    return img.resize((target_width, new_height), Image.Resampling.LANCZOS)


def resize_to_height(img: Image.Image, target_height: int) -> Image.Image:
    ratio = target_height / img.height
    new_width = int(img.width * ratio)
    return img.resize((new_width, target_height), Image.Resampling.LANCZOS)


def _composite(img: Image.Image, bg_color: str) -> Image.Image:
    if img.mode == "RGBA":
        bg = img.mode
        layer = Image.new("RGB", img.size, bg_color)
        layer.paste(img, mask=img.split()[3])
        return layer
    return img


def stitch(images: list[Image.Image], settings: dict) -> Image.Image:
    direction = settings.get("direction", DIR_VERTICAL)
    alignment = settings.get("alignment", ALIGN_UNIFORM_WIDTH)
    target_width = settings.get("target_width", 0)
    scale_factor = settings.get("scale_factor", 1.0)
    gap = settings.get("gap", 0)
    padding = settings.get("padding", 0)
    bg_color = settings.get("bg_color", "#FFFFFF")

    # Step 1: scale images
    processed = []
    if alignment == ALIGN_UNIFORM_WIDTH:
        if direction == DIR_HORIZONTAL:
            # Horizontal stitching: unify height so all images match in height
            target_height = target_width or max(img.height for img in images)
            for img in images:
                processed.append(resize_to_height(img, target_height))
        else:
            if not target_width:
                target_width = max(img.width for img in images)
            for img in images:
                processed.append(resize_to_width(img, target_width))
    elif alignment == ALIGN_UNIFORM_SCALE:
        for img in images:
            w = int(img.width * scale_factor)
            processed.append(resize_to_width(img, w))
    else:
        processed = list(images)

    # Step 2: composite RGBA images onto bg_color
    processed = [_composite(img, bg_color) for img in processed]

    # Step 3: stitch based on direction
    if direction == DIR_HORIZONTAL:
        canvas_w = sum(img.width for img in processed) + gap * max(0, len(processed) - 1) + padding * 2
        canvas_h = max(img.height for img in processed) + padding * 2
        canvas = Image.new("RGB", (canvas_w, canvas_h), bg_color)
        x = padding
        for img in processed:
            y_offset = padding + (canvas_h - padding * 2 - img.height) // 2
            canvas.paste(img, (x, y_offset))
            x += img.width + gap
    else:
        canvas_w = max(img.width for img in processed) + padding * 2
        canvas_h = sum(img.height for img in processed) + gap * max(0, len(processed) - 1) + padding * 2
        canvas = Image.new("RGB", (canvas_w, canvas_h), bg_color)
        y = padding
        for img in processed:
            x_offset = padding + (canvas_w - padding * 2 - img.width) // 2
            canvas.paste(img, (x_offset, y))
            y += img.height + gap

    return canvas


def generate_preview(result: Image.Image, max_size: tuple = (800, 600)) -> Image.Image:
    result = result.copy()
    result.thumbnail(max_size, Image.Resampling.LANCZOS)
    return result
