import cv2
import mediapipe as mp
import numpy as np
import math
from collections import deque
from typing import Dict, Tuple, Optional, List
import json

# =====================================================
# Optical Constants
# =====================================================

IRIS_REAL_MM = 11.7
SMOOTH_FRAMES = 8

# Default bifocal segment parameters (in MM relative to pupil)
DEFAULT_FLAT_TOP_CONFIG = {
    "segment_height_mm": 10.0,     # Height of the D-shape (vertical extent)
    "segment_width_mm": 25.0,      # Width of the flat top line
    "y_offset_mm": 12.0,           # Distance below pupil to flat top line
    "x_offset_mm": 0.0,            # Horizontal offset from pupil
}

DEFAULT_ROUND_SEGMENT_CONFIG = {
    "segment_radius_mm": 7.5,     # Radius of the semi-circular segment
    "y_offset_mm": 12.0,           # Distance from pupil to top edge of semi-circle
    "x_offset_mm": 0.0,            # Horizontal offset from pupil
}

# =====================================================
# MediaPipe Setup
# =====================================================

class BifocalProcessor:
    def __init__(self):
        self.mp_face = mp.solutions.face_mesh
        self.face_mesh = self.mp_face.FaceMesh(
            refine_landmarks=True,
            max_num_faces=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        self.left_iris_hist = deque(maxlen=SMOOTH_FRAMES)
        self.right_iris_hist = deque(maxlen=SMOOTH_FRAMES)
        
        # Store configurations for both eyes
        self.flat_top_config = {
            "left": DEFAULT_FLAT_TOP_CONFIG.copy(),
            "right": DEFAULT_FLAT_TOP_CONFIG.copy()
        }
        
        self.round_segment_config = {
            "left": DEFAULT_ROUND_SEGMENT_CONFIG.copy(),
            "right": DEFAULT_ROUND_SEGMENT_CONFIG.copy()
        }
        
    def calculate_px_per_mm(self, landmarks, w: int, h: int) -> Optional[float]:
        """Calculate pixel to millimeter ratio using iris diameter"""
        # Left iris diameter
        left_iris = self._distance(
            (landmarks[469].x * w, landmarks[469].y * h),
            (landmarks[471].x * w, landmarks[471].y * h)
        )
        
        # Right iris diameter
        right_iris = self._distance(
            (landmarks[474].x * w, landmarks[474].y * h),
            (landmarks[476].x * w, landmarks[476].y * h)
        )
        
        if left_iris > 0:
            self.left_iris_hist.append(left_iris)
        if right_iris > 0:
            self.right_iris_hist.append(right_iris)
        
        iris_vals = []
        if self.left_iris_hist:
            iris_vals.append(np.median(self.left_iris_hist))
        if self.right_iris_hist:
            iris_vals.append(np.median(self.right_iris_hist))
        
        if iris_vals:
            return (sum(iris_vals) / len(iris_vals)) / IRIS_REAL_MM
        
        return None
    
    def get_pupil_positions(self, landmarks, w: int, h: int) -> Dict[str, Tuple[int, int]]:
        """Extract pupil positions for both eyes"""
        return {
            "left": (int(landmarks[468].x * w), int(landmarks[468].y * h)),
            "right": (int(landmarks[473].x * w), int(landmarks[473].y * h))
        }
    
    def draw_flat_top_bifocal(self, frame: np.ndarray, pupil: Tuple[int, int], 
                              eye: str, px_per_mm: float, 
                              color: Tuple[int, int, int] = (0, 165, 255),
                              thickness: int = 2) -> np.ndarray:
        """Draw flat top bifocal segment - D-shape with flat horizontal line at TOP"""
        config = self.flat_top_config[eye]
        px, py = pupil
        
        # Calculate segment dimensions in pixels
        width_px = int(config["segment_width_mm"] * px_per_mm)
        height_px = int(config["segment_height_mm"] * px_per_mm)
        y_offset_px = int(config["y_offset_mm"] * px_per_mm)
        x_offset_px = int(config["x_offset_mm"] * px_per_mm)
        
        # Center point of the flat top line
        center_x = px + x_offset_px
        center_y = py + y_offset_px
        
        # Draw the FLAT TOP line (horizontal line at the top of segment)
        cv2.line(frame, 
                (center_x - width_px // 2, center_y), 
                (center_x + width_px // 2, center_y), 
                color, thickness)
        
        # Draw the D-shaped bottom (semi-ellipse below the flat line)
        # This creates the curved bottom portion
        cv2.ellipse(frame, 
                   (center_x, center_y),
                   (width_px // 2, height_px),
                   0, 0, 180, color, thickness)
        
        # Optional: Draw guide line from pupil to segment center
        cv2.line(frame, pupil, 
                (center_x, center_y), 
                (0, 255, 0), 1)
        
        return frame
    
    def draw_round_segment_bifocal(self, frame: np.ndarray, pupil: Tuple[int, int],
                               eye: str, px_per_mm: float,
                               color: Tuple[int, int, int] = (0, 165, 255),
                               thickness: int = 2) -> np.ndarray:
        """
        Draw a Kryptok-style round segment bifocal with a nasal tilt.
        """
        config = self.round_segment_config[eye]
        px, py = pupil
        
        # Calculate segment parameters in pixels
        radius_px = int(config["segment_radius_mm"] * px_per_mm)
        y_offset_px = int(config["y_offset_mm"] * px_per_mm)
        x_offset_px = int(config["x_offset_mm"] * px_per_mm)
        
        # Calculate the center of the circular segment
        center_x = px + x_offset_px
        center_y = py + y_offset_px
        
        # Kryptok Geometry: > 180 degrees
        start_angle = 160 
        end_angle = 380
        
        # Nasal Tilt: 
        # To match the image, we tilt the top of the segment toward the nose.
        # Left eye (user's right) tilts clockwise, Right eye (user's left) tilts counter-clockwise.
        # Adjust tilt_angle (5-10 degrees) to match your visual preference.
        tilt_angle = -15 
        rotation = tilt_angle if eye == "left" else -tilt_angle
        
        # Draw the curved arc with rotation
        cv2.ellipse(frame, 
                (center_x, center_y),
                (radius_px, radius_px), 
                rotation,      # Rotation of the major/minor axes
                start_angle, 
                end_angle,      
                color, 
                thickness)
        
        # Optional: Draw the chord (the 'flat' part of the Kryptok)
        # We must account for rotation when calculating chord endpoints
        def get_rot_pt(angle_deg):
            # Combined angle (arc angle + shape rotation)
            total_rad = math.radians(angle_deg + rotation)
            rx = int(center_x + radius_px * math.cos(total_rad))
            ry = int(center_y + radius_px * math.sin(total_rad))
            return (rx, ry)

        #pt1 = get_rot_pt(start_angle)
        #pt2 = get_rot_pt(end_angle)
        #cv2.line(frame, pt1, pt2, color, thickness)

        # Guide line from pupil to segment center
        cv2.line(frame, pupil, (center_x, center_y), (0, 255, 0), 1)
        
        return frame
        
    def process_frame(self, frame: np.ndarray, bifocal_type: str = "flat_top",
                     draw_landmarks: bool = True) -> Tuple[np.ndarray, Dict]:
        """
        Process a frame and overlay bifocal segments
        
        Args:
            frame: Input BGR image
            bifocal_type: "flat_top" or "round_segment"
            draw_landmarks: Whether to draw pupil markers
            
        Returns:
            Processed frame and metadata dict
        """
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)
        
        metadata = {
            "face_detected": False,
            "pupils": None,
            "px_per_mm": None,
            "bifocal_type": bifocal_type
        }
        
        if not results.multi_face_landmarks:
            return frame, metadata
        
        landmarks = results.multi_face_landmarks[0].landmark
        
        # Get pupil positions
        pupils = self.get_pupil_positions(landmarks, w, h)
        px_per_mm = self.calculate_px_per_mm(landmarks, w, h)
        
        if px_per_mm is None:
            return frame, metadata
        
        metadata["face_detected"] = True
        metadata["pupils"] = pupils
        metadata["px_per_mm"] = px_per_mm
        
        # Draw pupil markers if requested
        if draw_landmarks:
            for eye, (px, py) in pupils.items():
                cv2.drawMarker(frame, (px, py), (255, 0, 0), 
                             cv2.MARKER_CROSS, 10, 2)
        
        # Draw bifocal segments based on type
        if bifocal_type == "flat_top":
            for eye, pupil in pupils.items():
                self.draw_flat_top_bifocal(frame, pupil, eye, px_per_mm)
        elif bifocal_type == "round_segment":
            for eye, pupil in pupils.items():
                self.draw_round_segment_bifocal(frame, pupil, eye, px_per_mm)
        else:
            raise ValueError(f"Unknown bifocal type: {bifocal_type}")
        
        # Add info text
        cv2.putText(frame, f"Bifocal: {bifocal_type}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Scale: {px_per_mm:.2f} px/mm", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        return frame, metadata
    
    def update_flat_top_config(self, eye: str, config: Dict):
        """Update flat top bifocal configuration"""
        self.flat_top_config[eye].update(config)
    
    def update_round_segment_config(self, eye: str, config: Dict):
        """Update round segment bifocal configuration"""
        self.round_segment_config[eye].update(config)
    
    def load_config_from_json(self, filepath: str):
        """Load bifocal configurations from JSON file"""
        with open(filepath, 'r') as f:
            config = json.load(f)
        
        if "flat_top" in config:
            for eye in ["left", "right"]:
                if eye in config["flat_top"]:
                    self.flat_top_config[eye].update(config["flat_top"][eye])
        
        if "round_segment" in config:
            for eye in ["left", "right"]:
                if eye in config["round_segment"]:
                    self.round_segment_config[eye].update(config["round_segment"][eye])
    
    def save_config_to_json(self, filepath: str):
        """Save bifocal configurations to JSON file"""
        config = {
            "flat_top": self.flat_top_config,
            "round_segment": self.round_segment_config
        }
        
        with open(filepath, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"Configuration saved to {filepath}")
    
    @staticmethod
    def _distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
        """Calculate Euclidean distance between two points"""
        return math.hypot(p1[0] - p2[0], p1[1] - p2[1])
    
    def __del__(self):
        """Cleanup"""
        if hasattr(self, 'face_mesh'):
            self.face_mesh.close()


# =====================================================
# Standalone Testing Function
# =====================================================

def test_bifocal_overlay(bifocal_type: str = "flat_top"):
    """
    Test the bifocal overlay with webcam
    
    Args:
        bifocal_type: "flat_top" or "round_segment"
    """
    processor = BifocalProcessor()
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        raise RuntimeError("Camera not accessible")
    
    print(f"Testing {bifocal_type} bifocal overlay")
    print("Press 't' to toggle bifocal type")
    print("Press 's' to save configuration")
    print("Press 'ESC' to exit")
    
    current_type = bifocal_type
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        processed_frame, metadata = processor.process_frame(frame, current_type)
        
        cv2.imshow("Bifocal Overlay Test", processed_frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == 27:  # ESC
            break
        elif key == ord('t'):  # Toggle type
            current_type = "round_segment" if current_type == "flat_top" else "flat_top"
            print(f"Switched to {current_type}")
        elif key == ord('s'):  # Save config
            processor.save_config_to_json("bifocal_config.json")
    
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    # Test with flat top bifocal by default
    test_bifocal_overlay("flat_top")