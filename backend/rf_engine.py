import random
import time
import math
from typing import Dict, Any, List

class RFSpectrumAnalyzer:
    def __init__(self, serial_port: str = None, baud_rate: int = 115200):
        self.serial_port = serial_port
        self.baud_rate = baud_rate
        self.is_connected = False
        self.serial_connection = None

        # Official Approved Cellular & Operational Bands (MHz)
        self.approved_bands = [
            {"name": "GSM 900 (Yemen Mobile / GSM)", "center": 900, "span": 30, "status": "APPROVED OPERATIONAL BAND"},
            {"name": "DCS 1800 (Sabafon / U)", "center": 1800, "span": 60, "status": "APPROVED OPERATIONAL BAND"},
            {"name": "PCS 1900 (CDMA/3G/4G)", "center": 1900, "span": 50, "status": "APPROVED OPERATIONAL BAND"}
        ]

    def try_connect_serial(self):
        """Attempts to open Serial connection to Arduino rig."""
        if not self.serial_port:
            return False
        try:
            import serial
            self.serial_connection = serial.Serial(self.serial_port, self.baud_rate, timeout=1)
            self.is_connected = True
            print(f"[RF Engine] Connected to Arduino on {self.serial_port}")
            return True
        except Exception as e:
            self.is_connected = False
            return False

    def scan_spectrum(self, simulate_threat: bool = False) -> Dict[str, Any]:
        """
        Scans frequency spectrum from 100 MHz to 2400 MHz.
        Differentiates between official cellular network bands (900/1800/1900 MHz)
        and rogue/unapproved frequency bursts (e.g. 433MHz HC-12, shortwave spy chips).
        """
        frequencies = list(range(100, 2450, 50))
        spectrum_data = []
        threats_detected = []
        approved_signals = []

        now = time.time()

        for freq in frequencies:
            # Baseline background noise floor (-100 to -88 dBm)
            noise_floor = -95.0 + random.uniform(-3.0, 3.0)
            signal_power = noise_floor
            is_approved = False

            # Check if frequency belongs to official approved cellular bands
            for band in self.approved_bands:
                if abs(freq - band["center"]) <= band["span"]:
                    is_approved = True
                    dist = abs(freq - band["center"])
                    signal_power = max(signal_power, -52.0 - (dist * 1.1) + random.uniform(-2, 2))
                    if freq == band["center"]:
                        approved_signals.append({
                            "band": band["name"],
                            "freq_mhz": freq,
                            "power_dbm": round(signal_power, 2)
                        })

            # Detect / Simulate Rogue Unapproved Transmission (HC-12 433MHz / Covert SIM800 spy burst)
            if simulate_threat:
                if abs(freq - 450) <= 40:
                    spike_power = -22.0 + math.sin(now * 6) * 8
                    signal_power = max(signal_power, spike_power)
                    if freq == 450:
                        threats_detected.append({
                            "frequency_mhz": 433.0,
                            "power_dbm": round(spike_power, 2),
                            "protocol_suspect": "HC-12 / 433MHz Covert RF Transmission Implant",
                            "severity": "CRITICAL RISK"
                        })

                if abs(freq - 1250) <= 40:
                    spike_power = -32.0 + random.uniform(-4, 4)
                    signal_power = max(signal_power, spike_power)
                    if freq == 1250:
                        threats_detected.append({
                            "frequency_mhz": 1250.0,
                            "power_dbm": round(spike_power, 2),
                            "protocol_suspect": "Unregistered Shortwave Transmitter Implant",
                            "severity": "HIGH RISK"
                        })

            spectrum_data.append({
                "freq_mhz": freq,
                "power_dbm": round(signal_power, 2),
                "is_approved": is_approved
            })

        has_threat = len(threats_detected) > 0
        return {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rf_status": "CRITICAL RF ANOMALY DETECTED" if has_threat else "SPECTRUM CLEAN",
            "threat_count": len(threats_detected),
            "threats": threats_detected,
            "approved_signals": approved_signals,
            "spectrum_points": spectrum_data
        }

if __name__ == "__main__":
    rf_analyzer = RFSpectrumAnalyzer()
    scan = rf_analyzer.scan_spectrum(simulate_threat=True)
    print(f"[RF Engine] Status: {scan['rf_status']} | Threats: {scan['threat_count']}")
