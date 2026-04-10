# This file was generated using google gemini

from PIL import Image, ImageDraw, ImageFont
import os
import random

# --- CONFIGURATION ---
OUTPUT_DIR = r'C:\Users\jayde\OneDrive\Desktop\ComputerVision\project\data\easy'
FONT_PATH = "C:\\Windows\\Fonts\\arial.ttf"
IMAGE_SIZE = (1000, 600)

# 50 Random Words
word_list = [
    "APPLE", "BREEZE", "COFFEE", "DRAGON", "ECHO", "FLIGHT", "GARDEN", "HONEY", 
    "ISLAND", "JACKET", "KETTLE", "LEMON", "MIRROR", "NATURE", "OCEAN", "PENCIL", 
    "QUARTZ", "RIVER", "SILVER", "TIGER", "UMBRELLA", "VALLEY", "WINDOW", "XYLOPHONE", 
    "YELLOW", "ZEBRA", "BOTTLE", "CANDLE", "DESERT", "ENERGY", "FOREST", "GUITAR", 
    "HAMMER", "INDIGO", "JUNGLE", "KNIGHT", "LAPTOP", "MOUNTAIN", "NOTEBOOK", "ORANGE", 
    "PLANET", "QUIET", "ROCKET", "SHADOW", "TICKET", "UPWARD", "VORTEX", "WIZARD", 
    "YOGURT", "ZENITH"
]

# Define Color Palettes (Name: (R, G, B))
COLORS = {
    "WHITE": (255, 255, 255),
    "BLACK": (0, 0, 0),
    "RED": (200, 0, 0),
    "GREEN": (0, 150, 0),
    "BLUE": (0, 0, 200),
    "YELLOW": (255, 255, 0),
    "PURPLE": (128, 0, 128),
    "ORANGE": (255, 165, 0),
    "CYAN": (0, 255, 255),
    "GRAY": (100, 100, 100)
}

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def generate_colored_word(text, index):
    # 1. Pick Background Color
    bg_name, bg_rgb = random.choice(list(COLORS.items()))
    
    # 2. Pick Text Color (must be different from background)
    # To be safe, we filter out the chosen background color
    available_text_colors = {name: rgb for name, rgb in COLORS.items() if name != bg_name}
    
    # Extra check: If background is YELLOW, don't pick WHITE (bad contrast)
    if bg_name == "YELLOW":
        available_text_colors.pop("WHITE", None)
        available_text_colors.pop("CYAN", None)
    if bg_name == "WHITE":
        available_text_colors.pop("YELLOW", None)
        available_text_colors.pop("CYAN", None)

    txt_name, txt_rgb = random.choice(list(available_text_colors.items()))

    # 3. Create Image
    img = Image.new('RGB', IMAGE_SIZE, color=bg_rgb)
    draw = ImageDraw.Draw(img)
    
    # Random font size
    current_font_size = random.randint(60, 140)
    try:
        font = ImageFont.truetype(FONT_PATH, current_font_size)
    except:
        font = ImageFont.load_default()

    # Get dimensions and random position
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    
    rand_x = random.randint(20, max(21, IMAGE_SIZE[0] - w - 40))
    rand_y = random.randint(20, max(21, IMAGE_SIZE[1] - h - 40))

    # 4. Draw text in randomized casing
    display_text = random.choice([text.upper(), text.lower(), text.capitalize()])
    draw.text((rand_x, rand_y), display_text, fill=txt_rgb, font=font)
    
    # 5. Save Files
    base_name = f"easy_{index:03d}"
    img.save(os.path.join(OUTPUT_DIR, f"{base_name}.png"))
    with open(os.path.join(OUTPUT_DIR, f"{base_name}.txt"), 'w') as f:
        f.write(display_text)

    print(f"[{index}] BG: {bg_name} | TXT: {txt_name} | Word: {display_text}")

# Shuffle and Run
random.shuffle(word_list)
for i, word in enumerate(word_list):
    generate_colored_word(word, i)

print(f"\nCreated 50 colorful test images in: {OUTPUT_DIR}")

# This file was generated using google gemini