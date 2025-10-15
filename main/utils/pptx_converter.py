import os
from pptx import Presentation
from PIL import Image, ImageDraw, ImageFont
from django.conf import settings
from uuid import uuid4

def convert_pptx_to_images(pptx_path, output_subdir=None):
    prs = Presentation(pptx_path)
    base_dir = output_subdir or os.path.join(settings.MEDIA_ROOT, 'flashcards', 'slides')
    os.makedirs(base_dir, exist_ok=True)
    slide_paths = []

    for i, _slide in enumerate(prs.slides, start=1):
        filename = f"slide_{uuid4().hex}_{i}.png"
        full_path = os.path.join(base_dir, filename)
        img = Image.new('RGB', (1280, 720), color='white')
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 48)
        except Exception:
            font = ImageFont.load_default()

        text = f"Slide {i}"
        w, h = draw.textsize(text, font=font)
        draw.text(((1280-w)/2, (720-h)/2), text, fill='black', font=font)

        img.save(full_path, format='PNG')
        slide_paths.append(full_path)

    return slide_paths
