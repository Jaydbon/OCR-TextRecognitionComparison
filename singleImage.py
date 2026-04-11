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

def calculate_similarity(a, b):
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() * 100

def get_ground_truth(image_path):
    base_path = os.path.splitext(image_path)[0]
    txt_path = base_path + ".txt"
    if os.path.exists(txt_path):
        with open(txt_path, 'r', encoding='utf-8') as f:
            return " ".join(f.read().split()).strip().lower()
    return None

def process_folder(folder_path):
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.JPG']
    image_files = []
    for ext in extensions:
        image_files.extend(glob.glob(os.path.join(folder_path, ext)))

    if not image_files:
        print(f"No images found in {folder_path}")
        return 0, 0, 0, 0, 0

    total_files = 0
    sum_tess_acc = 0.0
    sum_crnn_acc = 0.0
    sum_tess_time = 0.0
    sum_crnn_time = 0.0

    for img_path in image_files:
        filename = os.path.basename(img_path)
        ground_truth = get_ground_truth(img_path)

        if ground_truth is None:
            continue

        img = cv2.imread(img_path)
        if img is None:
            continue

        # For visualization
        display_img = img.copy()

        # Text detection using CRAFT
        height, width, _ = img.shape
        detection_results = reader.detect(img)
        bboxes = detection_results[0][0]

        all_tess_found = []
        all_crnn_found = []

        if bboxes:
            for i, box in enumerate(bboxes):
                x_min, x_max, y_min, y_max = map(int, box)
                pad = 5 
                x_min, y_min = max(0, x_min - pad), max(0, y_min - pad)
                x_max, y_max = min(width, x_max + pad), min(height, y_max + pad)

                cropped = img[y_min:y_max, x_min:x_max]
                if cropped.size == 0:
                    continue

                # --- PREPROCESSING ---
                resized = cv2.resize(cropped, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
                gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
                _, binary = cv2.threshold(cv2.GaussianBlur(gray, (3,3), 0), 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

                if (int(binary[0,0]) + int(binary[0,-1]) + int(binary[-1,0]) + int(binary[-1,-1])) < 510:
                    binary = cv2.bitwise_not(binary)

                tess_input = cv2.copyMakeBorder(binary, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=[255, 255, 255])

                # --- VISUALIZATION: SHOW PREPROCESSED CROP ---
                cv2.imshow(f"Tess Input - Crop {i}", tess_input)

                # --- RECOGNITION ---
                t_start = time.time()
                t_raw = pytesseract.image_to_string(tess_input, lang='eng', config='--oem 3 --psm 7').strip()
                sum_tess_time += (time.time() - t_start)

                c_start = time.time()
                c_results = reader.readtext(resized, detail=1)
                sum_crnn_time += (time.time() - c_start)

                # Filter and Store Tesseract
                if t_raw:
                    ratio = sum(c.isalnum() for c in t_raw) / len(t_raw)
                    if ratio >= 0.75 and not re.search(r'[bcdfghjklmnpqrstvwxyz]{5,}', t_raw, re.I):
                        all_tess_found.append(t_raw.lower())

                # Filter and Store CRNN
                for (_, text, prob) in c_results:
                    if prob > 0.65:
                        ratio_c = sum(c.isalnum() for c in text) / len(text)
                        if ratio_c >= 0.75 and not re.search(r'[bcdfghjklmnpqrstvwxyz]{5,}', text, re.I):
                            all_crnn_found.append(text.lower())
                
                # Draw box on display image
                cv2.rectangle(display_img, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)

        # Show the main detection window
        cv2.imshow("CRAFT Detection Boxes", display_img)
        
        # Results calculation
        final_tess = " ".join(all_tess_found).strip()
        final_crnn = " ".join(all_crnn_found).strip()
        tess_acc = calculate_similarity(final_tess, ground_truth)
        crnn_acc = calculate_similarity(final_crnn, ground_truth)

        total_files += 1
        sum_tess_acc += tess_acc
        sum_crnn_acc += crnn_acc

        # --- PRINTING INDIVIDUAL FILE OUTPUT ---
        print(f"\n{'-'*40}")
        print(f"FILE: {filename}")
        print(f"Ground Truth:  '{ground_truth}'")
        print(f"Tess String:   '{final_tess if final_tess else '[Nothing]'}' ({tess_acc:.1f}%)")
        print(f"CRNN String:   '{final_crnn if final_crnn else '[Nothing]'}' ({crnn_acc:.1f}%)")
        print(f"{'-'*40}")
        
        # Pause until key press, then close windows for next file
        print("Press any key to move to the next image...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return total_files, sum_tess_acc/total_files, sum_crnn_acc/total_files, sum_tess_time, sum_crnn_time

# Run
test_path = r'C:\Users\jayde\OneDrive\Desktop\ComputerVision\project\OCR-TextRecognitionComparison\data\test'
results = {"Test": process_folder(test_path)}

# Final Summary Table
print("\n\n" + "="*90)
print(f"{'Dataset':<10} | {'Files':<6} | {'Tess %':<10} | {'CRNN %':<10} | {'Tess Time':<10} | {'CRNN Time':<10}")
print("-" * 90)
for name, (count, tess, crnn, t_time, c_time) in results.items():
    print(f"{name:<10} | {count:<6} | {tess:<10.2f} | {crnn:<10.2f} | {t_time:<10.2f} | {c_time:<10.2f}")