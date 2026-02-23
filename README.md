# Bifocal Lens Overlay API

A Python backend service for overlaying bifocal lens segments on facial images in real-time. Supports both **Flat Top Bifocal** and **Round Segment Bifocal** lens types.

## Features

- ✅ Real-time face detection using MediaPipe
- ✅ Accurate pupil tracking and iris size calibration
- ✅ Two bifocal lens types:
  - **Flat Top Bifocal**: Traditional D-shaped reading segment
  - **Round Segment Bifocal**: Circular reading segment
- ✅ RESTful Flask API for easy integration
- ✅ Configurable segment positioning and sizing
- ✅ Base64 image encoding for easy mobile app integration
- ✅ Real-time video frame processing
- ✅ Configuration save/load functionality

## Architecture

```
bifocal_processor.py  → Core processing logic (MediaPipe + OpenCV)
flask_api.py          → RESTful API server (Flask)
requirements.txt      → Python dependencies
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Installation

```bash
python3 -c "import cv2, mediapipe, flask; print('All dependencies installed!')"
```

## Usage

### Running the API Server

```bash
python flask_api.py
```

The server will start on `http://0.0.0.0:5000`

### API Endpoints

#### 1. Health Check
```http
GET /health
```

**Response:**
```json
{
  "success": true,
  "status": "healthy",
  "message": "Bifocal Lens API is running"
}
```

#### 2. Process Image
```http
POST /api/process-image
Content-Type: application/json
```

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "bifocal_type": "flat_top",
  "draw_landmarks": true
}
```

**Parameters:**
- `image` (required): Base64-encoded image
- `bifocal_type` (required): `"flat_top"` or `"round_segment"`
- `draw_landmarks` (optional): Draw pupil markers (default: true)

**Response:**
```json
{
  "success": true,
  "processed_image": "data:image/jpeg;base64,/9j/4AAQ...",
  "metadata": {
    "face_detected": true,
    "pupils": {
      "left": [245, 189],
      "right": [398, 192]
    },
    "px_per_mm": 5.42,
    "bifocal_type": "flat_top"
  }
}
```

#### 3. Process Video Frame (Optimized)
```http
POST /api/process-video-frame
Content-Type: application/json
```

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "bifocal_type": "round_segment"
}
```

**Response:**
```json
{
  "success": true,
  "processed_image": "data:image/jpeg;base64,/9j/4AAQ...",
  "face_detected": true
}
```

#### 4. Get Configuration
```http
GET /api/get-config
```

**Response:**
```json
{
  "success": true,
  "config": {
    "flat_top": {
      "left": {
        "segment_height_mm": 8.0,
        "segment_width_mm": 28.0,
        "y_offset_mm": 14.0,
        "x_offset_mm": 0.0
      },
      "right": { ... }
    },
    "round_segment": {
      "left": {
        "segment_radius_mm": 11.0,
        "y_offset_mm": 14.0,
        "x_offset_mm": 0.0
      },
      "right": { ... }
    }
  }
}
```

#### 5. Update Configuration
```http
POST /api/update-config
Content-Type: application/json
```

**Request (Flat Top):**
```json
{
  "bifocal_type": "flat_top",
  "eye": "left",
  "config": {
    "segment_height_mm": 10.0,
    "segment_width_mm": 30.0,
    "y_offset_mm": 15.0,
    "x_offset_mm": 0.0
  }
}
```

**Request (Round Segment):**
```json
{
  "bifocal_type": "round_segment",
  "eye": "right",
  "config": {
    "segment_radius_mm": 12.0,
    "y_offset_mm": 13.0,
    "x_offset_mm": 0.0
  }
}
```

#### 6. Save Configuration
```http
POST /api/save-config
Content-Type: application/json
```

**Request:**
```json
{
  "filename": "my_bifocal_config.json"
}
```

#### 7. Load Configuration
```http
POST /api/load-config
Content-Type: application/json
```

**Request:**
```json
{
  "filename": "my_bifocal_config.json"
}
```

#### 8. Get Bifocal Types
```http
GET /api/bifocal-types
```

**Response:**
```json
{
  "success": true,
  "bifocal_types": [
    {
      "id": "flat_top",
      "name": "Flat Top Bifocal",
      "description": "Traditional bifocal with a flat top line and D-shaped reading area"
    },
    {
      "id": "round_segment",
      "name": "Round Segment Bifocal",
      "description": "Bifocal with a circular reading segment at the bottom"
    }
  ]
}
```

## Flutter Integration Example

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;

class BifocalAPIService {
  final String baseUrl = 'http://YOUR_SERVER_IP:5000';
  
  Future<Map<String, dynamic>> processImage(
    String base64Image, 
    String bifocalType
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/process-image'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'image': base64Image,
        'bifocal_type': bifocalType,
        'draw_landmarks': false,
      }),
    );
    
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to process image');
    }
  }
  
  Future<Map<String, dynamic>> processVideoFrame(
    String base64Image,
    String bifocalType
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/process-video-frame'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'image': base64Image,
        'bifocal_type': bifocalType,
      }),
    );
    
    return jsonDecode(response.body);
  }
}
```

## Configuration Parameters

### Flat Top Bifocal
- `segment_height_mm`: Height of the reading segment (default: 8.0mm)
- `segment_width_mm`: Width of the reading segment (default: 28.0mm)
- `y_offset_mm`: Vertical distance below pupil center (default: 14.0mm)
- `x_offset_mm`: Horizontal offset from pupil center (default: 0.0mm)

### Round Segment Bifocal
- `segment_radius_mm`: Radius of the circular segment (default: 11.0mm)
- `y_offset_mm`: Vertical distance of segment center below pupil (default: 14.0mm)
- `x_offset_mm`: Horizontal offset from pupil center (default: 0.0mm)

## Testing Locally

### Test with Webcam

```bash
python bifocal_processor.py
```

**Controls:**
- Press `t` to toggle between flat_top and round_segment
- Press `s` to save configuration
- Press `ESC` to exit

### Test API with cURL

```bash
# Health check
curl http://localhost:5000/health

# Get bifocal types
curl http://localhost:5000/api/bifocal-types

# Get configuration
curl http://localhost:5000/api/get-config
```

## Deployment

### Using Gunicorn (Production)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 flask_api:app
```

### Using Docker

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "flask_api:app"]
```

```bash
docker build -t bifocal-api .
docker run -p 5000:5000 bifocal-api
```

## Technical Details

### Face Detection
- Uses MediaPipe Face Mesh for 478 facial landmarks
- Tracks iris landmarks (468, 469, 471 for left; 473, 474, 476 for right)
- Real iris diameter: 11.7mm (used for calibration)

### Coordinate System
- All measurements in millimeters for accuracy
- Converted to pixels using iris-based calibration
- Smoothing applied over 8 frames to reduce jitter

### Bifocal Types

**Flat Top Bifocal:**
- Rectangle with flat top edge
- Curved bottom following lens contour
- Typical size: 28mm width × 8mm height

**Round Segment Bifocal:**
- Semi-circular segment
- Straight top edge, curved bottom
- Typical radius: 11mm

## Performance

- Frame processing: ~30-50ms per frame
- Face detection: ~20ms
- Overlay rendering: ~10ms
- Suitable for real-time video (20+ FPS)

## Troubleshooting

### Camera not accessible
- Ensure camera permissions are granted
- Check if another application is using the camera

### Face not detected
- Ensure good lighting conditions
- Face should be clearly visible and front-facing
- Distance: 30-100cm from camera

### Import errors
```bash
pip install --upgrade -r requirements.txt
```

## License

MIT License

## Support

For issues or questions, please create an issue in the repository.
