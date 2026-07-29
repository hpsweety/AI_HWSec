import cv2
import os

def capture_golden_pcb(camera_index=0, save_path="data/golden_specs/golden_default.jpg"):
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    
    print(f"[Golden Capture Tool] Opening webcam (index={camera_index})...")
    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        print("[Golden Capture Tool] ERROR: Could not open camera. Checking fallback camera index 1...")
        cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        print("[Golden Capture Tool] ERROR: No camera detected!")
        return False

    print("\n=======================================================")
    print(" 📷 أداة التقاط الصورة القياسية لبوردة TP-Link")
    print(" 1. اضبطي موقع بوردة الراوتر أمام الكاميرا تحت إضاءة جيدة.")
    print(" 2. اضغطي زر [SPACE / المسطرة] في الكيبورد لالتقاط وحفظ الصورة آلياً.")
    print(" 3. اضغطي زر [ESC] أو [q] للإلغاء.")
    print("=======================================================\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[Golden Capture Tool] Failed to grab frame.")
            break

        # Display preview overlay text
        display_frame = frame.copy()
        cv2.putText(display_frame, "AI_HWSec Golden PCB Capture", (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 215, 255), 2)
        cv2.putText(display_frame, "Press [SPACE] to Save Golden Template", (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow("Golden Spec PCB Capture - AI_HWSec", display_frame)

        key = cv2.waitKey(1) & 0xFF
        if key == 32:  # SPACEBAR pressed
            cv2.imwrite(save_path, frame)
            print(f"\n✅ SUCCESS: Golden Spec PCB image saved automatically to: {save_path}\n")
            # Draw green success text
            cv2.putText(display_frame, "SAVED SUCCESSFULLY!", (20, 120),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 3)
            cv2.imshow("Golden Spec PCB Capture - AI_HWSec", display_frame)
            cv2.waitKey(1500)
            break
        elif key == 27 or key == ord('q'):  # ESC or q
            print("[Golden Capture Tool] Cancelled by user.")
            break

    cap.release()
    cv2.destroyAllWindows()
    return True

if __name__ == "__main__":
    capture_golden_pcb()
