# Getting Started with Bifocal Lens API

## 🚀 Quick Start (5 minutes)

### Step 1: Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt
```

### Step 2: Test the System

**Option A: Use the Quick Start Script**
```bash
chmod +x start.sh
./start.sh
```

**Option B: Manual Testing**
```bash
# Test with webcam
python bifocal_processor.py

# Start API server
python flask_api.py
```

### Step 3: Test API

```bash
# In another terminal
python test_client.py basic
```

## 📱 Flutter Integration (10 minutes)

### Step 1: Deploy API Server

**Local Network**:
```bash
# Start server
python flask_api.py

# Note your computer's IP address
# Windows: ipconfig
# Mac/Linux: ifconfig
```

**Cloud/Production**:
See `DEPLOYMENT.md` for complete deployment guide.

### Step 2: Add Flutter Dependencies

In your Flutter project's `pubspec.yaml`:
```yaml
dependencies:
  http: ^1.1.0
  camera: ^0.10.5+5
  image: ^4.1.3
```

### Step 3: Copy API Service Code

Copy the service class from `FLUTTER_INTEGRATION.md` to your Flutter project:
- `lib/services/bifocal_api_service.dart`

### Step 4: Update Server URL

```dart
final apiService = BifocalAPIService(
  baseUrl: 'http://YOUR_IP:5000',  // Replace with your server IP
);
```

### Step 5: Test Connection

```dart
final isHealthy = await apiService.healthCheck();
print('API Status: $isHealthy');
```

## 📖 Documentation Index

| Document | Purpose |
|----------|---------|
| `README.md` | Main documentation, API reference |
| `PROJECT_OVERVIEW.md` | Technical details, architecture |
| `DEPLOYMENT.md` | Production deployment guide |
| `FLUTTER_INTEGRATION.md` | Complete Flutter integration |
| `GETTING_STARTED.md` | This file - quick start |

## 🔧 Configuration

### Default Settings

**Flat Top Bifocal**:
- Width: 28mm
- Height: 8mm
- Position: 14mm below pupil

**Round Segment Bifocal**:
- Radius: 11mm
- Position: 14mm below pupil

### Customize Settings

**Via API**:
```bash
curl -X POST http://localhost:5000/api/update-config \
  -H "Content-Type: application/json" \
  -d '{
    "bifocal_type": "flat_top",
    "eye": "left",
    "config": {
      "segment_height_mm": 10.0,
      "segment_width_mm": 30.0,
      "y_offset_mm": 15.0
    }
  }'
```

**Via Configuration File**:
Edit `bifocal_config.json` and load:
```bash
curl -X POST http://localhost:5000/api/load-config \
  -H "Content-Type: application/json" \
  -d '{"filename": "bifocal_config.json"}'
```

## 🎯 Use Cases

### 1. Static Image Processing
```python
from bifocal_processor import BifocalProcessor
import cv2

processor = BifocalProcessor()
image = cv2.imread('photo.jpg')
processed, metadata = processor.process_frame(image, 'flat_top')
cv2.imwrite('result.jpg', processed)
```

### 2. Real-time Video
```python
cap = cv2.VideoCapture(0)
processor = BifocalProcessor()

while True:
    ret, frame = cap.read()
    processed, _ = processor.process_frame(frame, 'round_segment')
    cv2.imshow('Bifocal Preview', processed)
    if cv2.waitKey(1) == 27: break
```

### 3. Flutter Mobile App
```dart
// Capture image from camera
final XFile image = await controller.takePicture();
final bytes = await image.readAsBytes();

// Process with API
final result = await apiService.processImage(
  imageBytes: bytes,
  bifocalType: 'flat_top',
);

// Display result
setState(() {
  processedImage = result.processedImage;
});
```

## 🔍 Troubleshooting

### Camera Not Working
```bash
# Check camera access
ls /dev/video*

# Test camera
python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"
```

### API Connection Issues
```bash
# Check if server is running
curl http://localhost:5000/health

# Check port is open
netstat -an | grep 5000

# Test from another device
curl http://YOUR_IP:5000/health
```

### Face Not Detected
- Ensure good lighting
- Face should be front-facing
- Distance: 30-100cm from camera
- Remove obstructions (masks, hands)

### Slow Processing
- Reduce image resolution
- Lower JPEG quality
- Use `/api/process-video-frame` for video
- Deploy on faster hardware

## 📊 Performance Expectations

| Scenario | Expected FPS | Latency |
|----------|-------------|---------|
| Local processing | 25-30 FPS | ~30ms |
| LAN API call | 15-20 FPS | ~50ms |
| Internet API call | 5-10 FPS | ~200ms |

## 🎨 Bifocal Types Reference

### Flat Top Bifocal
```
┌─────────────┐
│             │  ← Distance vision
│      ●      │  ● = Pupil
│             │
│   ┌─────┐   │  ← Flat top line
│   └─────┘   │  ← Reading segment
└─────────────┘
```

### Round Segment Bifocal
```
┌─────────────┐
│             │  ← Distance vision
│      ●      │  ● = Pupil
│             │
│     ╭─╮     │  ← Round segment
│     ╰─╯     │
└─────────────┘
```

## 🔐 Security Notes

For production deployment:
1. Enable HTTPS (SSL/TLS)
2. Implement API key authentication
3. Add rate limiting
4. Use environment variables for secrets
5. Enable CORS only for trusted domains

See `DEPLOYMENT.md` for security configuration.

## 🚢 Deployment Options

| Method | Best For | Complexity |
|--------|----------|------------|
| Local (Flask) | Development | ⭐ Easy |
| Linux Server | Small-medium | ⭐⭐ Medium |
| Docker | Any scale | ⭐⭐ Medium |
| Cloud (AWS/GCP) | Production | ⭐⭐⭐ Advanced |

## 💡 Tips for Best Results

1. **Lighting**: Use even, front lighting
2. **Camera**: Use HD camera (720p+)
3. **Distance**: Keep face 40-80cm from camera
4. **Position**: Face camera directly
5. **Movement**: Minimize head movement
6. **Processing**: Process every 2nd frame for smoother experience

## 📞 Support

- 📖 Documentation: See files in this directory
- 🐛 Issues: Report bugs with screenshots and logs
- 💬 Questions: Include error messages and config
- 🤝 Contributions: Pull requests welcome!

## ⚡ Next Steps

1. ✅ Get the system running locally
2. ✅ Test both bifocal types
3. ✅ Adjust configurations
4. ✅ Integrate with Flutter app
5. ✅ Deploy to production
6. ✅ Customize for your needs

## 📚 Learning Resources

- **MediaPipe**: https://google.github.io/mediapipe/
- **Flask**: https://flask.palletsprojects.com/
- **OpenCV**: https://docs.opencv.org/
- **Flutter**: https://flutter.dev/docs

---

**Ready to start?** Run `./start.sh` or follow the steps above!

Good luck with your bifocal lens app! 🎉
