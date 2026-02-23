import requests
import cv2
import base64
import json
from typing import Optional

class BifocalAPIClient:
    """Client for interacting with the Bifocal Lens API"""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url.rstrip('/')
    
    def health_check(self) -> dict:
        """Check if API is running"""
        response = requests.get(f"{self.base_url}/health")
        return response.json()
    
    def get_bifocal_types(self) -> dict:
        """Get supported bifocal types"""
        response = requests.get(f"{self.base_url}/api/bifocal-types")
        return response.json()
    
    def process_image(self, image_path: str, bifocal_type: str = "flat_top", 
                     draw_landmarks: bool = True) -> dict:
        """
        Process an image file
        
        Args:
            image_path: Path to image file
            bifocal_type: "flat_top" or "round_segment"
            draw_landmarks: Whether to draw pupil markers
        """
        # Read and encode image
        img = cv2.imread(image_path)
        _, buffer = cv2.imencode('.jpg', img)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        # Send request
        response = requests.post(
            f"{self.base_url}/api/process-image",
            json={
                "image": f"data:image/jpeg;base64,{img_base64}",
                "bifocal_type": bifocal_type,
                "draw_landmarks": draw_landmarks
            }
        )
        
        return response.json()
    
    def process_frame_from_camera(self, bifocal_type: str = "flat_top") -> Optional[dict]:
        """
        Capture and process a single frame from webcam
        
        Args:
            bifocal_type: "flat_top" or "round_segment"
        """
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return None
        
        _, buffer = cv2.imencode('.jpg', frame)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        response = requests.post(
            f"{self.base_url}/api/process-video-frame",
            json={
                "image": f"data:image/jpeg;base64,{img_base64}",
                "bifocal_type": bifocal_type
            }
        )
        
        return response.json()
    
    def get_config(self) -> dict:
        """Get current configuration"""
        response = requests.get(f"{self.base_url}/api/get-config")
        return response.json()
    
    def update_config(self, bifocal_type: str, eye: str, config: dict) -> dict:
        """
        Update bifocal configuration
        
        Args:
            bifocal_type: "flat_top" or "round_segment"
            eye: "left" or "right"
            config: Configuration dictionary
        """
        response = requests.post(
            f"{self.base_url}/api/update-config",
            json={
                "bifocal_type": bifocal_type,
                "eye": eye,
                "config": config
            }
        )
        return response.json()
    
    def save_config(self, filename: str = "bifocal_config.json") -> dict:
        """Save configuration to file"""
        response = requests.post(
            f"{self.base_url}/api/save-config",
            json={"filename": filename}
        )
        return response.json()
    
    def load_config(self, filename: str = "bifocal_config.json") -> dict:
        """Load configuration from file"""
        response = requests.post(
            f"{self.base_url}/api/load-config",
            json={"filename": filename}
        )
        return response.json()


def decode_base64_to_image(base64_string: str):
    """Decode base64 image string to OpenCV image"""
    if ',' in base64_string:
        base64_string = base64_string.split(',')[1]
    
    img_data = base64.b64decode(base64_string)
    nparr = np.frombuffer(img_data, np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)


def test_basic_functionality():
    """Test basic API functionality"""
    client = BifocalAPIClient()
    
    print("=" * 60)
    print("Testing Bifocal Lens API")
    print("=" * 60)
    
    # Test 1: Health check
    print("\n1. Health Check:")
    health = client.health_check()
    print(f"   Status: {health.get('status')}")
    print(f"   Message: {health.get('message')}")
    
    # Test 2: Get bifocal types
    print("\n2. Available Bifocal Types:")
    types_response = client.get_bifocal_types()
    for btype in types_response.get('bifocal_types', []):
        print(f"   - {btype['name']} ({btype['id']})")
        print(f"     {btype['description']}")
    
    # Test 3: Get configuration
    print("\n3. Current Configuration:")
    config = client.get_config()
    print(json.dumps(config.get('config'), indent=2))
    
    # Test 4: Process frame from camera
    print("\n4. Processing camera frame...")
    result = client.process_frame_from_camera("flat_top")
    if result and result.get('success'):
        print(f"   Face detected: {result.get('face_detected')}")
        print(f"   Processing successful!")
    else:
        print(f"   Error: {result.get('error', 'Unknown error')}")
    
    print("\n" + "=" * 60)


def test_realtime_video():
    """Test real-time video processing"""
    import numpy as np
    
    client = BifocalAPIClient()
    cap = cv2.VideoCapture(0)
    
    print("\nStarting real-time video test...")
    print("Press 't' to toggle bifocal type")
    print("Press 'q' to quit")
    
    bifocal_type = "flat_top"
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Encode frame
        _, buffer = cv2.imencode('.jpg', frame)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        try:
            # Send to API
            response = requests.post(
                f"{client.base_url}/api/process-video-frame",
                json={
                    "image": f"data:image/jpeg;base64,{img_base64}",
                    "bifocal_type": bifocal_type
                },
                timeout=1.0
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Decode processed image
                if result.get('success') and 'processed_image' in result:
                    processed_base64 = result['processed_image']
                    if ',' in processed_base64:
                        processed_base64 = processed_base64.split(',')[1]
                    
                    img_data = base64.b64decode(processed_base64)
                    nparr = np.frombuffer(img_data, np.uint8)
                    processed_frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    
                    cv2.imshow("Bifocal Overlay (API)", processed_frame)
        
        except Exception as e:
            print(f"Error: {e}")
            cv2.imshow("Bifocal Overlay (API)", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('t'):
            bifocal_type = "round_segment" if bifocal_type == "flat_top" else "flat_top"
            print(f"Switched to {bifocal_type}")
    
    cap.release()
    cv2.destroyAllWindows()


def test_configuration_update():
    """Test configuration update"""
    client = BifocalAPIClient()
    
    print("\nTesting configuration update...")
    
    # Update flat top config
    new_config = {
        "segment_height_mm": 10.0,
        "segment_width_mm": 30.0,
        "y_offset_mm": 15.0,
        "x_offset_mm": 0.0
    }
    
    result = client.update_config("flat_top", "left", new_config)
    print(f"Update result: {result}")
    
    # Get updated config
    config = client.get_config()
    print("\nUpdated configuration:")
    print(json.dumps(config.get('config', {}).get('flat_top', {}).get('left'), indent=2))
    
    # Save configuration
    save_result = client.save_config("test_config.json")
    print(f"\nSave result: {save_result}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        
        if test_type == "basic":
            test_basic_functionality()
        elif test_type == "video":
            test_realtime_video()
        elif test_type == "config":
            test_configuration_update()
        else:
            print("Unknown test type. Use: basic, video, or config")
    else:
        print("Usage: python test_client.py [basic|video|config]")
        print("\nRunning basic tests by default...")
        test_basic_functionality()
