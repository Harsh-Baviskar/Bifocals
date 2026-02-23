# Flutter Integration Guide for Bifocal Lens API

## Overview

This guide shows how to integrate the Bifocal Lens API into your Flutter Android app.

## Setup

### 1. Add Dependencies

Add to your `pubspec.yaml`:

```yaml
dependencies:
  flutter:
    sdk: flutter
  http: ^1.1.0
  camera: ^0.10.5+5
  image: ^4.1.3
  provider: ^6.1.1

permissions:
  camera: true
  internet: true
```

### 2. Android Permissions

Add to `android/app/src/main/AndroidManifest.xml`:

```xml
<uses-permission android:name="android.permission.CAMERA" />
<uses-permission android:name="android.permission.INTERNET" />
<uses-feature android:name="android.hardware.camera" />
<uses-feature android:name="android.hardware.camera.autofocus" />
```

## Implementation

### 1. API Service Class

Create `lib/services/bifocal_api_service.dart`:

```dart
import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import 'package:image/image.dart' as img;

class BifocalAPIService {
  final String baseUrl;
  
  BifocalAPIService({required this.baseUrl});
  
  /// Health check
  Future<bool> healthCheck() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/health'),
      ).timeout(const Duration(seconds: 5));
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return data['success'] == true;
      }
      return false;
    } catch (e) {
      print('Health check failed: $e');
      return false;
    }
  }
  
  /// Get available bifocal types
  Future<List<BifocalType>> getBifocalTypes() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/api/bifocal-types'),
      );
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final types = (data['bifocal_types'] as List)
            .map((type) => BifocalType.fromJson(type))
            .toList();
        return types;
      }
      throw Exception('Failed to get bifocal types');
    } catch (e) {
      print('Error getting bifocal types: $e');
      rethrow;
    }
  }
  
  /// Process image with bifocal overlay
  Future<ProcessedImageResult> processImage({
    required Uint8List imageBytes,
    required String bifocalType,
    bool drawLandmarks = false,
  }) async {
    try {
      // Convert image to JPEG and base64
      final jpegImage = img.encodeJpg(
        img.decodeImage(imageBytes)!,
        quality: 85,
      );
      final base64Image = base64Encode(jpegImage);
      
      final response = await http.post(
        Uri.parse('$baseUrl/api/process-image'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'image': 'data:image/jpeg;base64,$base64Image',
          'bifocal_type': bifocalType,
          'draw_landmarks': drawLandmarks,
        }),
      ).timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return ProcessedImageResult.fromJson(data);
      } else {
        final error = jsonDecode(response.body);
        throw Exception(error['error'] ?? 'Unknown error');
      }
    } catch (e) {
      print('Error processing image: $e');
      rethrow;
    }
  }
  
  /// Process video frame (optimized for real-time)
  Future<ProcessedFrameResult> processVideoFrame({
    required Uint8List imageBytes,
    required String bifocalType,
  }) async {
    try {
      // Convert to JPEG with lower quality for speed
      final jpegImage = img.encodeJpg(
        img.decodeImage(imageBytes)!,
        quality: 70,
      );
      final base64Image = base64Encode(jpegImage);
      
      final response = await http.post(
        Uri.parse('$baseUrl/api/process-video-frame'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'image': 'data:image/jpeg;base64,$base64Image',
          'bifocal_type': bifocalType,
        }),
      ).timeout(const Duration(seconds: 3));
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return ProcessedFrameResult.fromJson(data);
      } else {
        throw Exception('Failed to process frame');
      }
    } catch (e) {
      print('Error processing frame: $e');
      rethrow;
    }
  }
  
  /// Get current configuration
  Future<BifocalConfig> getConfig() async {
    final response = await http.get(
      Uri.parse('$baseUrl/api/get-config'),
    );
    
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      return BifocalConfig.fromJson(data['config']);
    }
    throw Exception('Failed to get config');
  }
  
  /// Update configuration
  Future<void> updateConfig({
    required String bifocalType,
    required String eye,
    required Map<String, double> config,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/update-config'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'bifocal_type': bifocalType,
        'eye': eye,
        'config': config,
      }),
    );
    
    if (response.statusCode != 200) {
      throw Exception('Failed to update config');
    }
  }
}

// Model classes
class BifocalType {
  final String id;
  final String name;
  final String description;
  
  BifocalType({
    required this.id,
    required this.name,
    required this.description,
  });
  
  factory BifocalType.fromJson(Map<String, dynamic> json) {
    return BifocalType(
      id: json['id'],
      name: json['name'],
      description: json['description'],
    );
  }
}

class ProcessedImageResult {
  final bool success;
  final Uint8List? processedImage;
  final ImageMetadata? metadata;
  final String? error;
  
  ProcessedImageResult({
    required this.success,
    this.processedImage,
    this.metadata,
    this.error,
  });
  
  factory ProcessedImageResult.fromJson(Map<String, dynamic> json) {
    Uint8List? imageBytes;
    if (json['processed_image'] != null) {
      final base64Str = json['processed_image'].toString().split(',').last;
      imageBytes = base64Decode(base64Str);
    }
    
    return ProcessedImageResult(
      success: json['success'] ?? false,
      processedImage: imageBytes,
      metadata: json['metadata'] != null 
          ? ImageMetadata.fromJson(json['metadata']) 
          : null,
      error: json['error'],
    );
  }
}

class ProcessedFrameResult {
  final bool success;
  final Uint8List? processedImage;
  final bool faceDetected;
  
  ProcessedFrameResult({
    required this.success,
    this.processedImage,
    required this.faceDetected,
  });
  
  factory ProcessedFrameResult.fromJson(Map<String, dynamic> json) {
    Uint8List? imageBytes;
    if (json['processed_image'] != null) {
      final base64Str = json['processed_image'].toString().split(',').last;
      imageBytes = base64Decode(base64Str);
    }
    
    return ProcessedFrameResult(
      success: json['success'] ?? false,
      processedImage: imageBytes,
      faceDetected: json['face_detected'] ?? false,
    );
  }
}

class ImageMetadata {
  final bool faceDetected;
  final Map<String, List<int>>? pupils;
  final double? pxPerMm;
  final String bifocalType;
  
  ImageMetadata({
    required this.faceDetected,
    this.pupils,
    this.pxPerMm,
    required this.bifocalType,
  });
  
  factory ImageMetadata.fromJson(Map<String, dynamic> json) {
    Map<String, List<int>>? pupilsMap;
    if (json['pupils'] != null) {
      final pupils = json['pupils'] as Map<String, dynamic>;
      pupilsMap = pupils.map((key, value) => 
          MapEntry(key, List<int>.from(value)));
    }
    
    return ImageMetadata(
      faceDetected: json['face_detected'],
      pupils: pupilsMap,
      pxPerMm: json['px_per_mm']?.toDouble(),
      bifocalType: json['bifocal_type'],
    );
  }
}

class BifocalConfig {
  final Map<String, EyeConfig> flatTop;
  final Map<String, EyeConfig> roundSegment;
  
  BifocalConfig({
    required this.flatTop,
    required this.roundSegment,
  });
  
  factory BifocalConfig.fromJson(Map<String, dynamic> json) {
    return BifocalConfig(
      flatTop: (json['flat_top'] as Map<String, dynamic>).map(
        (key, value) => MapEntry(key, EyeConfig.fromJson(value)),
      ),
      roundSegment: (json['round_segment'] as Map<String, dynamic>).map(
        (key, value) => MapEntry(key, EyeConfig.fromJson(value)),
      ),
    );
  }
}

class EyeConfig {
  final double? segmentHeightMm;
  final double? segmentWidthMm;
  final double? segmentRadiusMm;
  final double yOffsetMm;
  final double xOffsetMm;
  
  EyeConfig({
    this.segmentHeightMm,
    this.segmentWidthMm,
    this.segmentRadiusMm,
    required this.yOffsetMm,
    required this.xOffsetMm,
  });
  
  factory EyeConfig.fromJson(Map<String, dynamic> json) {
    return EyeConfig(
      segmentHeightMm: json['segment_height_mm']?.toDouble(),
      segmentWidthMm: json['segment_width_mm']?.toDouble(),
      segmentRadiusMm: json['segment_radius_mm']?.toDouble(),
      yOffsetMm: json['y_offset_mm'].toDouble(),
      xOffsetMm: json['x_offset_mm'].toDouble(),
    );
  }
}
```

### 2. Camera Screen with Real-time Processing

Create `lib/screens/bifocal_camera_screen.dart`:

```dart
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';
import 'dart:typed_data';
import '../services/bifocal_api_service.dart';

class BifocalCameraScreen extends StatefulWidget {
  final String apiBaseUrl;
  
  const BifocalCameraScreen({
    Key? key,
    required this.apiBaseUrl,
  }) : super(key: key);

  @override
  State<BifocalCameraScreen> createState() => _BifocalCameraScreenState();
}

class _BifocalCameraScreenState extends State<BifocalCameraScreen> {
  CameraController? _controller;
  late BifocalAPIService _apiService;
  
  String _selectedBifocalType = 'flat_top';
  bool _isProcessing = false;
  Uint8List? _processedFrame;
  bool _faceDetected = false;
  
  @override
  void initState() {
    super.initState();
    _apiService = BifocalAPIService(baseUrl: widget.apiBaseUrl);
    _initializeCamera();
  }
  
  Future<void> _initializeCamera() async {
    final cameras = await availableCameras();
    final frontCamera = cameras.firstWhere(
      (camera) => camera.lensDirection == CameraLensDirection.front,
      orElse: () => cameras.first,
    );
    
    _controller = CameraController(
      frontCamera,
      ResolutionPreset.medium,
      enableAudio: false,
    );
    
    await _controller!.initialize();
    
    if (mounted) {
      setState(() {});
      _startProcessing();
    }
  }
  
  void _startProcessing() {
    _controller!.startImageStream((CameraImage image) async {
      if (_isProcessing) return;
      
      _isProcessing = true;
      
      try {
        // Convert camera image to bytes
        final bytes = await _convertCameraImage(image);
        
        // Process frame
        final result = await _apiService.processVideoFrame(
          imageBytes: bytes,
          bifocalType: _selectedBifocalType,
        );
        
        if (result.success && result.processedImage != null) {
          setState(() {
            _processedFrame = result.processedImage;
            _faceDetected = result.faceDetected;
          });
        }
      } catch (e) {
        print('Processing error: $e');
      } finally {
        _isProcessing = false;
      }
    });
  }
  
  Future<Uint8List> _convertCameraImage(CameraImage image) async {
    // Convert YUV420 to RGB
    // Implementation depends on your image processing library
    // This is a placeholder
    return Uint8List(0);
  }
  
  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }
  
  @override
  Widget build(BuildContext context) {
    if (_controller == null || !_controller!.value.isInitialized) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }
    
    return Scaffold(
      appBar: AppBar(
        title: const Text('Bifocal Lens Preview'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              // Navigate to settings
            },
          ),
        ],
      ),
      body: Stack(
        children: [
          // Camera or processed frame
          _processedFrame != null
              ? Image.memory(_processedFrame!, fit: BoxFit.cover)
              : CameraPreview(_controller!),
          
          // Controls overlay
          Positioned(
            bottom: 0,
            left: 0,
            right: 0,
            child: Container(
              color: Colors.black54,
              padding: const EdgeInsets.all(16),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Face detection indicator
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        _faceDetected ? Icons.face : Icons.face_retouching_off,
                        color: _faceDetected ? Colors.green : Colors.red,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        _faceDetected ? 'Face Detected' : 'No Face',
                        style: const TextStyle(color: Colors.white),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  
                  // Bifocal type selector
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      _buildTypeButton('Flat Top', 'flat_top'),
                      _buildTypeButton('Round Segment', 'round_segment'),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
  
  Widget _buildTypeButton(String label, String type) {
    final isSelected = _selectedBifocalType == type;
    
    return ElevatedButton(
      onPressed: () {
        setState(() {
          _selectedBifocalType = type;
        });
      },
      style: ElevatedButton.styleFrom(
        backgroundColor: isSelected ? Colors.blue : Colors.grey,
      ),
      child: Text(label),
    );
  }
}
```

### 3. Main App Setup

```dart
import 'package:flutter/material.dart';
import 'screens/bifocal_camera_screen.dart';

void main() {
  runApp(const BifocalLensApp());
}

class BifocalLensApp extends StatelessWidget {
  const BifocalLensApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Bifocal Lens Preview',
      theme: ThemeData(
        primarySwatch: Colors.blue,
        useMaterial3: true,
      ),
      home: const BifocalCameraScreen(
        apiBaseUrl: 'http://YOUR_SERVER_IP:5000',
      ),
    );
  }
}
```

## Configuration

### Server URL

Replace `YOUR_SERVER_IP` with your server's IP address:

- **Local development**: Use `10.0.2.2` (Android emulator) or your computer's IP
- **Production**: Use your server's public IP or domain

Example:
```dart
apiBaseUrl: 'http://192.168.1.100:5000'  // Local network
apiBaseUrl: 'https://api.yourdomain.com'  // Production
```

## Best Practices

1. **Error Handling**: Always wrap API calls in try-catch blocks
2. **Loading States**: Show loading indicators during processing
3. **Camera Permissions**: Request permissions before accessing camera
4. **Network Timeouts**: Set reasonable timeout values
5. **Image Quality**: Balance quality vs. processing speed
6. **Frame Rate**: Limit processing to 10-15 FPS for real-time

## Performance Tips

- Use `process-video-frame` endpoint for real-time streaming
- Reduce image quality for faster processing
- Cache configurations locally
- Implement frame skipping for better performance
- Use connection pooling for HTTP requests

## Troubleshooting

### Camera not working
```dart
await Permission.camera.request();
```

### Network errors
- Check server URL is correct
- Verify server is running
- Check firewall settings
- Enable internet permission in AndroidManifest.xml

### Slow processing
- Reduce image resolution
- Lower JPEG quality
- Skip frames (process every 2nd or 3rd frame)
- Deploy server closer to users
