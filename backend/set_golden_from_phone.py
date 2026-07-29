import os
import shutil
import tkinter as tk
from tkinter import filedialog

def select_and_save_golden():
    # Hide root window
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)

    print("\n=======================================================")
    print(" 📱 أداة تحديد صورة بوردة TP-Link القياسية من الهاتف")
    print("=======================================================\n")
    print("يرجى اختيار صورة بوردة راوتر TP-Link السليمة التي التقطتها بهاتفك...")

    file_path = filedialog.askopenfilename(
        title="اختر صورة بوردة راوتر TP-Link السليمة التي التقطتها بالهاتف",
        filetypes=[("Image Files", "*.jpg;*.jpeg;*.png;*.bmp;*.webp")]
    )

    if not file_path:
        print("[set_golden] لم يتم اختيار أي صورة.")
        return False

    target_dir = "data/golden_specs"
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, "golden_default.jpg")

    try:
        # Convert or copy image to target path
        import cv2
        img = cv2.imread(file_path)
        if img is None:
            print("[set_golden] ERROR: Could not read image file.")
            return False

        cv2.imwrite(target_path, img)
        print(f"\n✅ تم بنجاح حفظ صورة هاتفك كـ (البصمة القياسية السليمة 100%):")
        print(f" 📂 {os.path.abspath(target_path)}\n")
        return True
    except Exception as e:
        print(f"[set_golden] ERROR: {e}")
        return False

if __name__ == "__main__":
    select_and_save_golden()
