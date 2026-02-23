from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import cv2
import numpy as np
import base64
import io
from bifocal_processor import BifocalProcessor
import os
from typing import Dict, Any
import traceback

app = Flask(__name__)
CORS(app)  # Enable CORS for Flutter app

# Initialize processor
processor = BifocalProcessor()

# Configuration
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# =====================================================
# Helper Functions
# =====================================================

def decode_base64_image(base64_string: str) -> np.ndarray:
    """Decode base64 string to OpenCV image"""
    try:
        # Remove header if present
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        img_data = base64.b64decode(base64_string)
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        raise ValueError(f"Failed to decode image: {str(e)}")

def encode_image_to_base64(image: np.ndarray) -> str:
    """Encode OpenCV image to base64 string"""
    try:
        _, buffer = cv2.imencode('.jpg', image)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        return f"data:image/jpeg;base64,{img_base64}"
    except Exception as e:
        raise ValueError(f"Failed to encode image: {str(e)}")

def create_error_response(message: str, status_code: int = 400) -> tuple:
    """Create standardized error response"""
    return jsonify({
        'success': False,
        'error': message
    }), status_code

def create_success_response(data: Dict[str, Any]) -> tuple:
    """Create standardized success response"""
    response = {
        'success': True,
        **data
    }
    return jsonify(response), 200

# =====================================================
# API Endpoints
# =====================================================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return create_success_response({
        'status': 'healthy',
        'message': 'Bifocal Lens API is running'
    })

@app.route('/api/process-image', methods=['POST'])
def process_image():
    """
    Process an image with bifocal overlay
    
    Request JSON:
    {
        "image": "base64_encoded_image",
        "bifocal_type": "flat_top" or "round_segment",
        "draw_landmarks": true/false (optional, default: true)
    }
    
    Response JSON:
    {
        "success": true,
        "processed_image": "base64_encoded_image",
        "metadata": {
            "face_detected": true/false,
            "pupils": {"left": [x, y], "right": [x, y]},
            "px_per_mm": float,
            "bifocal_type": "flat_top" or "round_segment"
        }
    }
    """
    try:
        data = request.get_json()
        
        # Validate input
        if not data or 'image' not in data:
            return create_error_response('No image data provided')
        
        bifocal_type = data.get('bifocal_type', 'flat_top')
        draw_landmarks = data.get('draw_landmarks', True)
        
        if bifocal_type not in ['flat_top', 'round_segment']:
            return create_error_response('Invalid bifocal_type. Must be "flat_top" or "round_segment"')
        
        # Decode image
        image = decode_base64_image(data['image'])
        
        if image is None:
            return create_error_response('Failed to decode image')
        
        # Process image
        processed_image, metadata = processor.process_frame(
            image, 
            bifocal_type=bifocal_type,
            draw_landmarks=draw_landmarks
        )
        
        # Encode result
        result_base64 = encode_image_to_base64(processed_image)
        
        return create_success_response({
            'processed_image': result_base64,
            'metadata': metadata
        })
        
    except Exception as e:
        print(f"Error processing image: {str(e)}")
        traceback.print_exc()
        return create_error_response(f'Processing error: {str(e)}', 500)

@app.route('/api/process-video-frame', methods=['POST'])
def process_video_frame():
    """
    Process a single video frame (optimized for real-time streaming)
    Same as process-image but with minimal metadata
    """
    try:
        data = request.get_json()
        
        if not data or 'image' not in data:
            return create_error_response('No image data provided')
        
        bifocal_type = data.get('bifocal_type', 'flat_top')
        
        # Decode and process
        image = decode_base64_image(data['image'])
        processed_image, metadata = processor.process_frame(
            image, 
            bifocal_type=bifocal_type,
            draw_landmarks=False  # Faster for video
        )
        
        # Encode result
        result_base64 = encode_image_to_base64(processed_image)
        
        return create_success_response({
            'processed_image': result_base64,
            'face_detected': metadata['face_detected']
        })
        
    except Exception as e:
        return create_error_response(f'Processing error: {str(e)}', 500)

@app.route('/api/update-config', methods=['POST'])
def update_config():
    """
    Update bifocal configuration
    
    Request JSON:
    {
        "bifocal_type": "flat_top" or "round_segment",
        "eye": "left" or "right",
        "config": {
            // For flat_top:
            "segment_height_mm": 8.0,
            "segment_width_mm": 28.0,
            "y_offset_mm": 14.0,
            "x_offset_mm": 0.0
            
            // For round_segment:
            "segment_radius_mm": 11.0,
            "y_offset_mm": 14.0,
            "x_offset_mm": 0.0
        }
    }
    """
    try:
        data = request.get_json()
        
        bifocal_type = data.get('bifocal_type')
        eye = data.get('eye')
        config = data.get('config')
        
        if not all([bifocal_type, eye, config]):
            return create_error_response('Missing required fields: bifocal_type, eye, config')
        
        if eye not in ['left', 'right']:
            return create_error_response('Invalid eye. Must be "left" or "right"')
        
        if bifocal_type == 'flat_top':
            processor.update_flat_top_config(eye, config)
        elif bifocal_type == 'round_segment':
            processor.update_round_segment_config(eye, config)
        else:
            return create_error_response('Invalid bifocal_type')
        
        return create_success_response({
            'message': 'Configuration updated successfully'
        })
        
    except Exception as e:
        return create_error_response(f'Update error: {str(e)}', 500)

@app.route('/api/get-config', methods=['GET'])
def get_config():
    """
    Get current bifocal configuration
    
    Response JSON:
    {
        "success": true,
        "config": {
            "flat_top": {
                "left": {...},
                "right": {...}
            },
            "round_segment": {
                "left": {...},
                "right": {...}
            }
        }
    }
    """
    try:
        config = {
            'flat_top': processor.flat_top_config,
            'round_segment': processor.round_segment_config
        }
        
        return create_success_response({
            'config': config
        })
        
    except Exception as e:
        return create_error_response(f'Error getting config: {str(e)}', 500)

@app.route('/api/save-config', methods=['POST'])
def save_config():
    """Save current configuration to file"""
    try:
        filename = request.json.get('filename', 'bifocal_config.json')
        processor.save_config_to_json(filename)
        
        return create_success_response({
            'message': f'Configuration saved to {filename}'
        })
        
    except Exception as e:
        return create_error_response(f'Save error: {str(e)}', 500)

@app.route('/api/load-config', methods=['POST'])
def load_config():
    """Load configuration from file"""
    try:
        filename = request.json.get('filename', 'bifocal_config.json')
        
        if not os.path.exists(filename):
            return create_error_response(f'File not found: {filename}', 404)
        
        processor.load_config_from_json(filename)
        
        return create_success_response({
            'message': f'Configuration loaded from {filename}'
        })
        
    except Exception as e:
        return create_error_response(f'Load error: {str(e)}', 500)

@app.route('/api/bifocal-types', methods=['GET'])
def get_bifocal_types():
    """Get list of supported bifocal types"""
    return create_success_response({
        'bifocal_types': [
            {
                'id': 'flat_top',
                'name': 'Flat Top Bifocal',
                'description': 'Traditional bifocal with a flat top line and D-shaped reading area'
            },
            {
                'id': 'round_segment',
                'name': 'Round Segment Bifocal',
                'description': 'Bifocal with a circular reading segment at the bottom'
            }
        ]
    })

# =====================================================
# Error Handlers
# =====================================================

@app.errorhandler(404)
def not_found(e):
    return create_error_response('Endpoint not found', 404)

@app.errorhandler(500)
def internal_error(e):
    return create_error_response('Internal server error', 500)

# =====================================================
# Main
# =====================================================

if __name__ == '__main__':
    print("=" * 60)
    print("Bifocal Lens Overlay API Server")
    print("=" * 60)
    print("\nAvailable endpoints:")
    print("  GET  /health - Health check")
    print("  POST /api/process-image - Process image with bifocal overlay")
    print("  POST /api/process-video-frame - Process video frame (optimized)")
    print("  GET  /api/get-config - Get current configuration")
    print("  POST /api/update-config - Update configuration")
    print("  POST /api/save-config - Save configuration to file")
    print("  POST /api/load-config - Load configuration from file")
    print("  GET  /api/bifocal-types - Get supported bifocal types")
    print("\n" + "=" * 60)
    
    # Run server
    app.run(
        host='0.0.0.0',  # Allow external connections
        port=5000,
        debug=True,
        threaded=True
    )
