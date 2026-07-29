import os
import json
import asyncio
import base64
import numpy as np
import cv2
from fastapi import FastAPI, File, UploadFile, Form, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from cv_engine import PCBVisionEngine
from rf_engine import RFSpectrumAnalyzer
from report_generator import SecurityReportGenerator
from database import DatabaseManager

app = FastAPI(title="AI_HWSec Inspection Platform", version="1.0.0")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Core Modules
cv_engine = PCBVisionEngine()
rf_analyzer = RFSpectrumAnalyzer()
report_gen = SecurityReportGenerator(output_dir="data/reports")
db = DatabaseManager()

# Ensure directories exist
os.makedirs("data/golden_specs", exist_ok=True)
os.makedirs("data/uploads", exist_ok=True)

DEFAULT_GOLDEN_PATH = "data/golden_specs/golden_default.jpg"
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

# API Endpoint to Set Golden Spec Baseline Image
@app.post("/api/set_golden")
async def set_golden_spec(file: UploadFile = File(None)):
    """
    Saves the clean TP-Link router PCB image as the official Golden Spec Baseline.
    """
    try:
        if file:
            contents = await file.read()
            with open(DEFAULT_GOLDEN_PATH, "wb") as f:
                f.write(contents)
            return {"success": True, "message": "Golden Spec PCB baseline saved successfully from uploaded image!"}

        # Try reading live frame from webcam
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            cap = cv2.VideoCapture(1)

        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                cv2.imwrite(DEFAULT_GOLDEN_PATH, frame)
                return {"success": True, "message": "Golden Spec PCB captured live and saved successfully!"}

        return {"success": False, "message": "Please select a photo file or start live camera feed."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/shipments")
def get_shipments():
    return db.list_shipments()

class ShipmentCreate(BaseModel):
    tracking_number: str
    origin: str
    manufacturer: str
    item_name: str

@app.post("/api/shipments")
def create_shipment(shipment: ShipmentCreate):
    shipment_id = db.add_shipment(
        shipment.tracking_number,
        shipment.origin,
        shipment.manufacturer,
        shipment.item_name
    )
    return {"message": "Shipment registered successfully", "id": shipment_id}

@app.post("/api/inspect")
async def run_inspection(
    shipment_id: int = Form(...),
    simulate_rf_threat: bool = Form(False),
    file: UploadFile = File(None)
):
    try:
        test_img_path = f"data/uploads/test_shipment_{shipment_id}.jpg"

        if file:
            contents = await file.read()
            with open(test_img_path, "wb") as f:
                f.write(contents)
        else:
            # If no file uploaded, grab frame from webcam if available
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                cap = cv2.VideoCapture(1)

            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    cv2.imwrite(test_img_path, frame)
                else:
                    if os.path.exists(DEFAULT_GOLDEN_PATH):
                        shutil.copy(DEFAULT_GOLDEN_PATH, test_img_path)
            else:
                if os.path.exists(DEFAULT_GOLDEN_PATH):
                    golden_img = cv2.imread(DEFAULT_GOLDEN_PATH)
                    tampered_img = golden_img.copy()
                    # Add rogue wire implant
                    cv2.line(tampered_img, (100, 100), (350, 300), (0, 0, 255), 4)
                    cv2.rectangle(tampered_img, (450, 200), (490, 240), (10, 10, 10), -1)
                    cv2.imwrite(test_img_path, tampered_img)

        if not os.path.exists(DEFAULT_GOLDEN_PATH):
            if os.path.exists(test_img_path):
                import shutil
                shutil.copy(test_img_path, DEFAULT_GOLDEN_PATH)

        # 1. Computer Vision Anomaly Analysis
        cv_results = cv_engine.analyze_pcb(test_img_path, DEFAULT_GOLDEN_PATH)

        # 2. RF Spectrum Scan
        rf_results = rf_analyzer.scan_spectrum(simulate_threat=simulate_rf_threat)

        # 3. Fetch Shipment Metadata
        shipments = db.list_shipments()
        target_shipment = next((s for s in shipments if s["id"] == shipment_id), {
            "tracking_number": f"SHIP-{shipment_id}",
            "origin": "International",
            "manufacturer": "OEM Supplier"
        })

        # 4. Generate Security Report PDF
        pdf_path = report_gen.generate_pdf_report(target_shipment, cv_results, rf_results)
        pdf_filename = os.path.basename(pdf_path)

        # 5. Record Inspection in SQLite DB
        db.record_inspection(
            shipment_id=shipment_id,
            threat_score=cv_results["threat_score"],
            cv_status=cv_results["status"],
            rf_status=rf_results["rf_status"],
            anomalies_count=cv_results["anomaly_count"],
            report_path=pdf_filename
        )

        return {
            "success": True,
            "shipment_id": shipment_id,
            "cv_results": cv_results,
            "rf_results": rf_results,
            "pdf_report_url": f"/api/reports/{pdf_filename}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reports/{filename}")
def download_report(filename: str):
    file_path = os.path.join("data/reports", filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/pdf", filename=filename)
    raise HTTPException(status_code=404, detail="Report file not found")

# Serve golden default image directly if requested
@app.get("/data/golden_specs/golden_default.jpg")
def get_golden_image():
    if os.path.exists(DEFAULT_GOLDEN_PATH):
        return FileResponse(DEFAULT_GOLDEN_PATH)
    raise HTTPException(status_code=404, detail="Golden image not found")

# WebSocket for Real-time RF & Live Feed Stream
@app.websocket("/ws/live_scan")
async def websocket_live_scan(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            scan_data = rf_analyzer.scan_spectrum(simulate_threat=False)
            await websocket.send_json({
                "type": "rf_stream",
                "data": scan_data
            })
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass

# Mount Frontend static files directly to root
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
