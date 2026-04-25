from PIL import Image, ImageDraw, ImageFont
import os
width, height = 1080, 720
img = Image.new('RGB', (width, height), color=(20, 20, 40))
draw = ImageDraw.Draw(img)
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 48)
font_s = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 28)
title = "DeepSeek为何冷漠?"
subtitle = "AI冷暴力背后的算法真相"
tags = "#deepseek #ai #人工智能"
bbox = draw.textbbox((0, 0), title, font=font)
draw.text(((width - (bbox[2]-bbox[0])) / 2, 250), title, fill=(255,255,255), font=font)
bbox2 = draw.textbbox((0, 0), subtitle, font=font_s)
draw.text(((width - (bbox2[2]-bbox2[0])) / 2, 330), subtitle, fill=(180,180,220), font=font_s)
bbox3 = draw.textbbox((0, 0), tags, font=font_s)
draw.text(((width - (bbox3[2]-bbox3[0])) / 2, 420), tags, fill=(100,200,255), font=font_s)
draw.line([(200, 310), (880, 310)], fill=(100,200,255), width=2)
out_dir = r"D:\douyin\douyin-agent-master\backend\uploads"
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "cover_deepseek.jpg")
img.save(out_path, "JPEG", quality=90)
print(f"Cover saved: {out_path} ({os.path.getsize(out_path)} bytes)")
