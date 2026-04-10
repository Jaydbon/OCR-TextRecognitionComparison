import cv2
import pytesseract
import easyocr
import numpy as np
import re
import os
import glob
import time
from difflib import SequenceMatcher

# Sets up tesseract and CRAFT
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'
print("Loading CRAFT Text Detector (CPU Mode)...")
reader = easyocr.Reader(['en'], gpu=False)

# Used for calculating similarity using Levenshtein
def calculate_similarity(a, b):
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() * 100

# Gets the ground truth of the image
def get_ground_truth(image_path):
    base_path = os.path.splitext(image_path)[0]
    txt_path = base_path + ".txt"
    if os.path.exists(txt_path):
        with open(txt_path, 'r', encoding='utf-8') as f:
            return " ".join(f.read().split()).strip().lower()
    return None

# Processes the images with Tesseract and CRNN calculates the times and efficiency
def process_folder(folder_path):
    # --------------------------------------------------------------- LOADING IMAGES AND TEXT FILES --------------------------------------
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.JPG']
    image_files = []
    for ext in extensions:
        image_files.extend(glob.glob(os.path.join(folder_path, ext)))

    # Return nothing if no images are found
    if not image_files:
        print(f"No images found in {folder_path}")
        return 0, 0, 0, 0, 0

    # For final values
    total_files = 0
    sum_tess_acc = 0.0
    sum_crnn_acc = 0.0
    sum_tess_time = 0.0
    sum_crnn_time = 0.0

    print(f"\n{'='*70}")
    print(f"Processing: {folder_path}")
    print(f"{'='*70}")

    # Iterate through all the files
    for img_path in image_files:
        filename = os.path.basename(img_path)
        ground_truth = get_ground_truth(img_path)

        # Skip if ground truth or image dont have a match
        if ground_truth is None:
            continue

        img = cv2.imread(img_path)
        if img is None:
            continue

        # Text detection using CRAFT
        height, width, _ = img.shape
        detection_results = reader.detect(img)
        bboxes = detection_results[0][0]

        # Setup lists for findings for each section of text per reader
        all_tess_found = []
        all_crnn_found = []

        # Make new images for each block of text and iterate through them
        if bboxes:
            for box in bboxes:
                x_min, x_max, y_min, y_max = map(int, box)
                pad = 5 # Increases output correctness on both models
                x_min, y_min = max(0, x_min - pad), max(0, y_min - pad)
                x_max, y_max = min(width, x_max + pad), min(height, y_max + pad)

                # Incase CRAFT detects text smaller than needed skip
                cropped = img[y_min:y_max, x_min:x_max]
                if cropped.size == 0:
                    continue

# -------------------------------------------------------------------------------------- TESSERACT PREPROCESSING FOR EFFICIENCY -----------------------------------------------
                resized = cv2.resize(cropped, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC) # Upscaling
                gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY) # Grayscaling
                _, binary = cv2.threshold(cv2.GaussianBlur(gray, (3,3), 0), 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU) # Removing noise & OTSU binarization

                # Was built in order for tesseract to have black text and a white background checks the corners to see if dark or light background
                if (int(binary[0,0]) + int(binary[0,-1]) + int(binary[-1,0]) + int(binary[-1,-1])) < 510:
                    binary = cv2.bitwise_not(binary)

                # Add padding to increase efficiency of tesseract
                tess_input = cv2.copyMakeBorder(binary, 20, 20, 20, 20,cv2.BORDER_CONSTANT, value=[255, 255, 255])

                # Calculating times
                t_start = time.time()
# -------------------------------------------------------------- RUNNING TESSERACT --------------------------------------------------------------
                t_raw = pytesseract.image_to_string(tess_input, lang='eng', config='--oem 3 --psm 7').strip()
                tess_time = time.time() - t_start

                c_start = time.time()
# ------------------------------------------------------------- RUNNING CRNN ---------------------------------------------------------------------
                c_results = reader.readtext(resized, detail=1)
                crnn_time = time.time() - c_start

                sum_tess_time += tess_time
                sum_crnn_time += crnn_time

                # Filter out gibberish and non latin characters
                if t_raw:
                    ratio = sum(c.isalnum() for c in t_raw) / len(t_raw)
                    if ratio >= 0.75 and not re.search(r'[bcdfghjklmnpqrstvwxyz]{5,}', t_raw, re.I):
                        all_tess_found.append(t_raw.lower())

                for (_, text, prob) in c_results:
                    if prob > 0.65:
                        ratio_c = sum(c.isalnum() for c in text) / len(text)
                        if ratio_c >= 0.75 and not re.search(r'[bcdfghjklmnpqrstvwxyz]{5,}', text, re.I):
                            all_crnn_found.append(text.lower())

        # final strings for output
        final_tess = " ".join(all_tess_found).strip()
        final_crnn = " ".join(all_crnn_found).strip()

        # Calculate score to ground truth
        tess_acc = calculate_similarity(final_tess, ground_truth)
        crnn_acc = calculate_similarity(final_crnn, ground_truth)

        total_files += 1
        sum_tess_acc += tess_acc
        sum_crnn_acc += crnn_acc

        # Print output so user knows what step program is at
        print(f"\nFILE: {filename}")
        print(f"  GT: {ground_truth}")
        print(f"  Tesseract: {final_tess if final_tess else '[Nothing]'} -> {tess_acc:.1f}%")
        print(f"  CRNN:      {final_crnn if final_crnn else '[Nothing]'} -> {crnn_acc:.1f}%")

    # Return if files dont exist
    if total_files == 0:
        return 0, 0, 0, 0, 0

    # Calculate averages
    avg_tess = sum_tess_acc / total_files
    avg_crnn = sum_crnn_acc / total_files

    # Print final output for section
    print(f"\nSUMMARY for {folder_path}")
    print(f"  Avg Tesseract: {avg_tess:.2f}%")
    print(f"  Avg CRNN:      {avg_crnn:.2f}%")
    print(f"  Total Tesseract Time: {sum_tess_time:.2f}s")
    print(f"  Total CRNN Time:      {sum_crnn_time:.2f}s")

    return total_files, avg_tess, avg_crnn, sum_tess_time, sum_crnn_time



# Dataset locations
hard = r'C:\Users\jayde\OneDrive\Desktop\ComputerVision\project\data\hard'
medium = r'C:\Users\jayde\OneDrive\Desktop\ComputerVision\project\data\medium'
easy = r'C:\Users\jayde\OneDrive\Desktop\ComputerVision\project\data\easy'

# Run each folder
results = {
    "Easy":   process_folder(easy),
    "Medium": process_folder(medium),
    "Hard":   process_folder(hard)
}

# Print final output *Generated using gemini*
print("\n\n" + "="*90)
print("FINAL OCR ACCURACY + TIMING TABLE")
print("="*90)
print(f"{'Dataset':<10} | {'Files':<6} | {'Tess %':<10} | {'CRNN %':<10} | {'Tess Time (s)':<14} | {'CRNN Time (s)':<14}")
print("-"*90)

for name, (count, tess, crnn, t_time, c_time) in results.items():
    print(f"{name:<10} | {count:<6} | {tess:<10.2f} | {crnn:<10.2f} | {t_time:<14.2f} | {c_time:<14.2f}")

print("="*90)