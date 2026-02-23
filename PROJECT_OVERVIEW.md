# Bifocal Lens Overlay - Project Overview

## Project Structure

```
bifocal-lens-api/
├── bifocal_processor.py          # Core processing engine
├── flask_api.py                   # Flask API server
├── test_client.py                 # API testing client
├── requirements.txt               # Python dependencies
├── start.sh                       # Quick start script
├── bifocal_config_example.json   # Example configuration
├── Dockerfile                     # Docker container definition
├── docker-compose.yml            # Docker Compose configuration
├── README.md                      # Main documentation
├── DEPLOYMENT.md                  # Deployment guide
├── FLUTTER_INTEGRATION.md        # Flutter integration guide
├── uploads/                       # Uploaded images directory
├── outputs/                       # Processed images directory
└── configs/                       # Configuration files directory
```

## Core Components

### 1. bifocal_processor.py
**Purpose**: Core image processing engine

**Key Features**:
- Face detection using MediaPipe Face Mesh
- Pupil tracking and iris-based calibration
- Bifocal overlay rendering (Flat Top & Round Segment)
- Configuration management
- Real-time video processing

**Main Classes**:
- `BifocalProcessor`: Main processing class
  - `process_frame()`: Process single image/frame
  - `draw_flat_top_bifocal()`: Render flat top bifocal
  - `draw_round_segment_bifocal()`: Render round segment bifocal
  - `calculate_px_per_mm()`: Calibrate pixel-to-millimeter ratio

### 2. flask_api.py
**Purpose**: RESTful API server

**Endpoints**:
- `GET /health`: Health check
- `POST /api/process-image`: Process image with bifocal overlay
- `POST /api/process-video-frame`: Optimized video frame processing
- `GET /api/get-config`: Get current configuration
- `POST /api/update-config`: Update configuration
- `POST /api/save-config`: Save configuration to file
- `POST /api/load-config`: Load configuration from file
- `GET /api/bifocal-types`: Get supported bifocal types

**Features**:
- CORS enabled for cross-origin requests
- Base64 image encoding/decoding
- Error handling and validation
- JSON response format
- Multi-threaded support

### 3. test_client.py
**Purpose**: Testing and demonstration client

**Test Modes**:
- Basic: Test all API endpoints
- Video: Real-time video processing test
- Config: Configuration update test

## Bifocal Lens Types

### Flat Top Bifocal
Traditional bifocal with a D-shaped reading segment at the bottom of the lens.

**Configuration Parameters**:
```json
{
  "segment_height_mm": 8.0,
  "segment_width_mm": 28.0,
  "y_offset_mm": 14.0,
  "x_offset_mm": 0.0
}
```

**Visual Characteristics**:
- Flat horizontal line at top of segment
- Curved bottom following lens contour
- Typically 28mm wide × 8mm height

### Round Segment Bifocal
Bifocal with a circular reading segment.

**Configuration Parameters**:
```json
{
  "segment_radius_mm": 11.0,
  "y_offset_mm": 14.0,
  "x_offset_mm": 0.0
}
```

**Visual Characteristics**:
- Semi-circular shape
- Straight top edge
- Curved bottom
- Typically 11mm radius

## Technical Details

### Face Detection Pipeline

1. **Image Input**: Receive BGR image from camera/file
2. **RGB Conversion**: Convert to RGB for MediaPipe
3. **Face Mesh Detection**: Extract 478 facial landmarks
4. **Iris Detection**: Track iris landmarks for both eyes
5. **Calibration**: Calculate pixel-to-mm ratio using iris diameter (11.7mm)
6. **Pupil Localization**: Identify pupil centers (landmarks 468, 473)
7. **Overlay Rendering**: Draw bifocal segments based on configuration
8. **Output**: Return processed image with overlays

### Coordinate System

- **Origin**: Pupil center for each eye
- **Units**: Millimeters (converted to pixels using calibration)
- **Y-axis**: Positive downward
- **X-axis**: Positive rightward (left eye), leftward (right eye)

### Calibration Method

The system uses the human iris as a natural reference:
- Average iris diameter: 11.7mm (constant)
- Measured in pixels from MediaPipe landmarks
- Ratio: `px_per_mm = iris_pixels / 11.7`
- Smoothing: Median of last 8 frames

### Performance Characteristics

**Processing Times** (on typical hardware):
- Face detection: ~20ms
- Overlay rendering: ~5ms
- Total per frame: ~30-40ms
- Max FPS: ~25-30 FPS

**Memory Usage**:
- Base: ~200MB (MediaPipe models)
- Per frame: ~2-5MB (depending on resolution)
- Recommended RAM: 2GB minimum

## API Request/Response Examples

### Process Image Request
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "bifocal_type": "flat_top",
  "draw_landmarks": true
}
```

### Process Image Response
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

### Configuration Structure
```json
{
  "flat_top": {
    "left": {
      "segment_height_mm": 8.0,
      "segment_width_mm": 28.0,
      "y_offset_mm": 14.0,
      "x_offset_mm": 0.0
    },
    "right": { /* same structure */ }
  },
  "round_segment": {
    "left": {
      "segment_radius_mm": 11.0,
      "y_offset_mm": 14.0,
      "x_offset_mm": 0.0
    },
    "right": { /* same structure */ }
  }
}
```

## Integration Patterns

### Real-time Video Streaming
```python
# Client side
while capturing:
    frame = capture_frame()
    result = api.process_video_frame(frame, bifocal_type)
    display(result.processed_image)
```

### Batch Processing
```python
# Process multiple images
images = load_images()
for image in images:
    result = api.process_image(image, bifocal_type)
    save(result.processed_image)
```

### Configuration Management
```python
# Load custom configuration
config = load_user_preferences()
api.update_config(bifocal_type="flat_top", eye="left", config=config)

# Process with custom settings
result = api.process_image(image, bifocal_type)
```

## Customization Options

### Adjustable Parameters

**Flat Top Bifocal**:
- Segment height (6-12mm typical)
- Segment width (24-32mm typical)
- Vertical position (12-18mm below pupil)
- Horizontal offset (±5mm)

**Round Segment Bifocal**:
- Segment radius (8-14mm typical)
- Vertical position (12-18mm below pupil)
- Horizontal offset (±5mm)

### Visual Styling
Modify in `bifocal_processor.py`:
```python
# Line color (B, G, R)
color = (0, 165, 255)  # Orange

# Line thickness
thickness = 2  # pixels

# Guide lines
show_guide_lines = True
```

## Error Handling

### Common Errors

1. **No face detected**
   - Cause: Poor lighting, face not visible
   - Response: `face_detected: false` in metadata

2. **Invalid bifocal type**
   - Cause: Wrong type string
   - Response: HTTP 400 with error message

3. **Image decode failure**
   - Cause: Invalid base64, corrupted image
   - Response: HTTP 400 with error message

4. **Processing timeout**
   - Cause: Large image, slow hardware
   - Response: HTTP 500 with timeout error

## Optimization Tips

### For Mobile Apps
1. Reduce image resolution (640×480 or 800×600)
2. Lower JPEG quality (70-85)
3. Skip frames (process every 2nd or 3rd frame)
4. Use `/api/process-video-frame` endpoint
5. Implement client-side caching

### For Server
1. Use Gunicorn with multiple workers
2. Enable response caching for config endpoints
3. Implement request queuing
4. Use faster hardware (GPU optional)
5. Deploy close to users

## Future Enhancements

### Planned Features
- [ ] Additional bifocal types (Executive, Trifocal)
- [ ] Custom lens shapes and colors
- [ ] AR try-on with face mesh overlay
- [ ] Multi-face support
- [ ] Frame detection and overlay
- [ ] GPU acceleration option
- [ ] WebSocket support for real-time streaming
- [ ] Mobile SDK (iOS/Android)

### Community Contributions
Contributions welcome! Areas of interest:
- Performance optimizations
- Additional lens types
- Better calibration methods
- UI/UX improvements
- Documentation

## License

MIT License - See LICENSE file for details

## Support and Contact

- Documentation: See README.md
- Issues: Create issue in repository
- Deployment help: See DEPLOYMENT.md
- Flutter integration: See FLUTTER_INTEGRATION.md

## Version History

**v1.0.0** (Current)
- Initial release
- Flat Top and Round Segment bifocals
- Flask REST API
- Docker support
- Flutter integration guide

---

## Quick Reference

### Start Development Server
```bash
python flask_api.py
```

### Test with Webcam
```bash
python bifocal_processor.py
```

### Run Tests
```bash
python test_client.py basic
```

### Build Docker Image
```bash
docker build -t bifocal-api .
```

### Deploy with Docker Compose
```bash
docker-compose up -d
```

---

**Built with**: Python 3, OpenCV, MediaPipe, Flask
**Developed for**: Flutter Android app integration
**Purpose**: Virtual bifocal lens try-on system
