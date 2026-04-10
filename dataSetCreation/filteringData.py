import os
import shutil
from PIL import Image

# Setup folders
input_dir = 'C:\\Users\\jayde\\OneDrive\\Desktop\\ComputerVision\\project\\data\\medium\\Challenge2_Training_Task12_Images'
output_dir = 'C:\\Users\\jayde\\OneDrive\\Desktop\\ComputerVision\\project\\data\\medium'

if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Loop through every file in the input folder
for filename in os.listdir(input_dir):
    if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
        filepath = os.path.join(input_dir, filename)
        
        # 1. Open and show the image
        img = Image.open(filepath)
        img.show()
        
        # 2. Ask what to do
        choice = input(f"Keep '{filename}'? (y/n): ").lower()
        
        if choice == 'y':
            # 3. Get the text
            text_content = input("Enter the text in this image: ")
            
            # 4. Copy image to output
            shutil.copy(filepath, os.path.join(output_dir, filename))
            
            # 5. Create the text file
            txt_name = os.path.splitext(filename)[0] + ".txt"
            with open(os.path.join(output_dir, txt_name), "w") as f:
                f.write(text_content)
            
            print("Saved.")
        else:
            print("Discarded.")
            
        # Close the image before moving to the next
        img.close()

print("All done!")