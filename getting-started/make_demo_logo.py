"""Draws the fictional demo logo (a plain wide PNG) uploaded to Business Settings in the capture. usage: python3 make_demo_logo.py out.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (480, 140), "#FFFFFF"); d = ImageDraw.Draw(im)
d.rounded_rectangle((10, 20, 110, 120), 22, fill="#0F766E"); f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", 52)
d.text((60, 70), "DT", font=f, fill="#FFFFFF", anchor="mm")
f2 = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 38); d.text((130, 38), "Demo Trading", font=f2, fill="#134E4A"); d.text((130, 82), "Company", font=f2, fill="#0F766E")
im.save(sys.argv[1])
