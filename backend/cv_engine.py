import cv2
import numpy as np
import os
import base64
from typing import Dict, Any, Tuple

class PCBVisionEngine:
    def __init__(self):
        # Initialize ORB detector for feature alignment
        self.orb = cv2.ORB_create(nfeatures=2000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    def align_images(self, test_img: np.ndarray, golden_img: np.ndarray) -> np.ndarray:
        """
        Aligns the test PCB image to match the perspective and scale of the Golden PCB.
        Uses ORB Feature Detection & Homography Transformation.
        """
        try:
            gray_test = cv2.cvtColor(test_img, cv2.COLOR_BGR2GRAY)
            gray_golden = cv2.cvtColor(golden_img, cv2.COLOR_BGR2GRAY)

            # Find keypoints and descriptors
            kp1, des1 = self.orb.detectAndCompute(gray_test, None)
            kp2, des2 = self.orb.detectAndCompute(gray_golden, None)

            if des1 is None or des2 is None or len(des1) < 10 or len(des2) < 10:
                return cv2.resize(test_img, (golden_img.shape[1], golden_img.shape[0]))

            # Match descriptors
            matches = self.matcher.match(des1, des2)
            matches = sorted(matches, key=lambda x: x.distance)

            num_good_matches = int(len(matches) * 0.3)
            good_matches = matches[:max(num_good_matches, 10)]

            src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

            H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)

            if H is None:
                return cv2.resize(test_img, (golden_img.shape[1], golden_img.shape[0]))

            height, width = golden_img.shape[:2]
            aligned_test = cv2.warpPerspective(test_img, H, (width, height))
            return aligned_test
        except Exception as e:
            print(f"[CV Engine] Alignment fallback: {e}")
            return cv2.resize(test_img, (golden_img.shape[1], golden_img.shape[0]))

    def analyze_pcb(self, test_img_path: str, golden_img_path: str) -> Dict[str, Any]:
        """
        Compares Test PCB against Golden Spec PCB.
        Detects added wires, extra ICs, missing parts, or trace modifications.
        Returns detailed anomaly results, bounding box annotated image, and heatmap.
        """
        if not os.path.exists(test_img_path) or not os.path.exists(golden_img_path):
            raise FileNotFoundError("Golden or Test image file not found.")

        golden = cv2.imread(golden_img_path)
        test = cv2.imread(test_img_path)

        if golden is None or test is None:
            raise ValueError("Could not decode Golden or Test image.")

        # Ensure same size
        if golden.shape != test.shape:
            test = cv2.resize(test, (golden.shape[1], golden.shape[0]))

        # 1. Align test image to Golden template
        aligned_test = self.align_images(test, golden)

        # 2. Convert to Grayscale & apply slight Gaussian Blur
        gray_golden = cv2.cvtColor(golden, cv2.COLOR_BGR2GRAY)
        gray_test = cv2.cvtColor(aligned_test, cv2.COLOR_BGR2GRAY)

        blur_golden = cv2.GaussianBlur(gray_golden, (5, 5), 0)
        blur_test = cv2.GaussianBlur(gray_test, (5, 5), 0)

        # 3. Absolute Difference calculation
        diff = cv2.absdiff(blur_golden, blur_test)

        # 4. Thresholding to isolate significant anomalies
        _, thresh = cv2.threshold(diff, 35, 255, cv2.THRESH_BINARY)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        thresh = cv2.dilate(thresh, kernel, iterations=2)

        # 5. Generate Heatmap
        heatmap = cv2.applyColorMap(diff, cv2.COLORMAP_JET)
        heatmap_overlay = cv2.addWeighted(aligned_test, 0.6, heatmap, 0.4, 0)

        # 6. Find contours of anomalies
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        annotated_test = aligned_test.copy()
        anomalies = []

        total_area = golden.shape[0] * golden.shape[1]
        tampered_area = 0

        min_anomaly_area = 120  # Minimum pixel size to filter out noise

        for i, cnt in enumerate(contours):
            area = cv2.contourArea(cnt)
            if area > min_anomaly_area:
                tampered_area += area
                x, y, w, h = cv2.boundingRect(cnt)

                # Draw bounding box & alert text on image (Bright Red Bounding Box)
                cv2.rectangle(annotated_test, (x, y), (x + w, y + h), (0, 0, 255), 3)
                cv2.rectangle(annotated_test, (x, max(y - 25, 0)), (x + 110, max(y, 25)), (0, 0, 255), -1)
                cv2.putText(annotated_test, f"IMPLANT #{i+1}", (x + 5, max(y - 7, 18)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)

                anomalies.append({
                    "id": i + 1,
                    "bbox": [x, y, w, h],
                    "area_pixels": int(area),
                    "description": "Suspicious component / added wire / altered trace"
                })

        # Calculate threat score (0 to 100%)
        anomaly_ratio = (tampered_area / total_area) * 100
        if len(anomalies) == 0:
            threat_score = 0.0
            status = "PASS (CLEAN)"
        elif anomaly_ratio < 1.0:
            threat_score = round(min(anomaly_ratio * 40 + len(anomalies) * 15, 60.0), 2)
            status = "SUSPECTED (LOW TAMPERING)"
        else:
            threat_score = round(min(anomaly_ratio * 50 + len(anomalies) * 20, 100.0), 2)
            status = "FAIL (CRITICAL IMPLANT DETECTED)"

        # Encode resulting images to Base64
        _, buffer_annotated = cv2.imencode('.jpg', annotated_test)
        _, buffer_heatmap = cv2.imencode('.jpg', heatmap_overlay)

        annotated_b64 = base64.b64encode(buffer_annotated).decode('utf-8')
        heatmap_b64 = base64.b64encode(buffer_heatmap).decode('utf-8')

        return {
            "status": status,
            "threat_score": threat_score,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
            "annotated_image_b64": f"data:image/jpeg;base64,{annotated_b64}",
            "heatmap_image_b64": f"data:image/jpeg;base64,{heatmap_b64}"
        }

if __name__ == "__main__":
    print("[CV Engine] Ready.")
