# Deployment Guide for Bifocal Lens API

## Table of Contents
1. [Local Development](#local-development)
2. [Linux Server Deployment](#linux-server-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Cloud Deployment (AWS/GCP/Azure)](#cloud-deployment)
5. [Production Considerations](#production-considerations)

---

## Local Development

### Prerequisites
- Python 3.8+
- Webcam (for testing)
- 2GB+ RAM

### Quick Start

```bash
# Clone or copy files
cd bifocal-lens-api

# Install dependencies
pip install -r requirements.txt

# Run development server
python flask_api.py
```

Server runs at: `http://localhost:5000`

### Test Endpoints

```bash
# Health check
curl http://localhost:5000/health

# Test with webcam
python test_client.py basic
```

---

## Linux Server Deployment

### 1. Server Setup (Ubuntu 20.04/22.04)

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install -y python3-pip python3-venv
sudo apt install -y libgl1-mesa-glx libglib2.0-0

# Install Nginx (optional, for reverse proxy)
sudo apt install -y nginx
```

### 2. Application Setup

```bash
# Create application directory
sudo mkdir -p /opt/bifocal-api
cd /opt/bifocal-api

# Copy application files
# (upload via scp, git, or other method)

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Test the application
python flask_api.py
```

### 3. Systemd Service

Create `/etc/systemd/system/bifocal-api.service`:

```ini
[Unit]
Description=Bifocal Lens API
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/bifocal-api
Environment="PATH=/opt/bifocal-api/venv/bin"
ExecStart=/opt/bifocal-api/venv/bin/gunicorn \
    -w 4 \
    -b 0.0.0.0:5000 \
    --timeout 120 \
    --access-logfile /var/log/bifocal-api/access.log \
    --error-logfile /var/log/bifocal-api/error.log \
    flask_api:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Create log directory:
```bash
sudo mkdir -p /var/log/bifocal-api
sudo chown www-data:www-data /var/log/bifocal-api
```

Enable and start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable bifocal-api
sudo systemctl start bifocal-api
sudo systemctl status bifocal-api
```

### 4. Nginx Reverse Proxy (Optional)

Create `/etc/nginx/sites-available/bifocal-api`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for processing
        proxy_connect_timeout 120s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/bifocal-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 5. SSL with Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## Docker Deployment

### 1. Build Image

```bash
docker build -t bifocal-api:latest .
```

### 2. Run Container

```bash
docker run -d \
  --name bifocal-api \
  -p 5000:5000 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/outputs:/app/outputs \
  --restart unless-stopped \
  bifocal-api:latest
```

### 3. Docker Compose

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 4. Docker with GPU (Optional)

If you have NVIDIA GPU:

```dockerfile
# Use CUDA base image
FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04

# ... rest of Dockerfile
```

Run with GPU:
```bash
docker run --gpus all -p 5000:5000 bifocal-api:latest
```

---

## Cloud Deployment

### AWS EC2

#### 1. Launch Instance
- AMI: Ubuntu 22.04 LTS
- Instance Type: t3.medium (2 vCPU, 4GB RAM minimum)
- Storage: 20GB SSD
- Security Group: Open ports 22 (SSH), 80 (HTTP), 443 (HTTPS)

#### 2. Connect and Setup

```bash
ssh -i your-key.pem ubuntu@your-ec2-ip

# Follow Linux Server Deployment steps above
```

#### 3. Elastic IP
- Allocate Elastic IP
- Associate with instance
- Update DNS records

### Google Cloud Platform (GCP)

#### Using Cloud Run (Serverless)

1. Build and push image:
```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/bifocal-api
```

2. Deploy:
```bash
gcloud run deploy bifocal-api \
  --image gcr.io/PROJECT_ID/bifocal-api \
  --platform managed \
  --region us-central1 \
  --memory 2Gi \
  --timeout 120 \
  --max-instances 10
```

### Azure

#### Using Azure Container Instances

```bash
az container create \
  --resource-group myResourceGroup \
  --name bifocal-api \
  --image bifocal-api:latest \
  --cpu 2 \
  --memory 4 \
  --ports 5000 \
  --dns-name-label bifocal-api-unique
```

### Heroku

1. Install Heroku CLI
2. Login and create app:
```bash
heroku login
heroku create bifocal-api-app
```

3. Add buildpacks:
```bash
heroku buildpacks:add --index 1 heroku/python
```

4. Create `Procfile`:
```
web: gunicorn -w 4 -b 0.0.0.0:$PORT --timeout 120 flask_api:app
```

5. Deploy:
```bash
git push heroku main
```

---

## Production Considerations

### 1. Performance Optimization

#### Use Gunicorn Workers
```bash
# CPU cores × 2 + 1
gunicorn -w 9 -b 0.0.0.0:5000 flask_api:app
```

#### Enable Response Caching
```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route('/api/get-config')
@cache.cached(timeout=300)
def get_config():
    # ...
```

#### Use Redis for Session Management
```python
from flask_session import Session
import redis

app.config['SESSION_TYPE'] = 'redis'
app.config['SESSION_REDIS'] = redis.from_url('redis://localhost:6379')
Session(app)
```

### 2. Monitoring

#### Application Monitoring
```bash
pip install prometheus-flask-exporter
```

```python
from prometheus_flask_exporter import PrometheusMetrics

metrics = PrometheusMetrics(app)
```

#### Server Monitoring
```bash
# Install monitoring tools
sudo apt install -y htop iotop nethogs

# Check logs
sudo journalctl -u bifocal-api -f
```

### 3. Security

#### API Rate Limiting
```bash
pip install flask-limiter
```

```python
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=lambda: request.remote_addr,
    default_limits=["100 per hour"]
)

@app.route('/api/process-image')
@limiter.limit("20 per minute")
def process_image():
    # ...
```

#### API Key Authentication
```python
from functools import wraps

def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if api_key != os.environ.get('API_KEY'):
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/process-image')
@require_api_key
def process_image():
    # ...
```

### 4. Scaling

#### Horizontal Scaling
- Deploy multiple instances behind load balancer
- Use Redis for shared state
- Implement health checks

#### Load Balancer (Nginx)
```nginx
upstream bifocal_backend {
    least_conn;
    server 10.0.1.10:5000;
    server 10.0.1.11:5000;
    server 10.0.1.12:5000;
}

server {
    location / {
        proxy_pass http://bifocal_backend;
    }
}
```

### 5. Backup and Recovery

```bash
# Backup configuration
tar -czf backup-$(date +%Y%m%d).tar.gz \
    /opt/bifocal-api/*.json \
    /opt/bifocal-api/configs/

# Automated daily backup
echo "0 2 * * * /opt/backup-script.sh" | crontab -
```

### 6. Log Rotation

Create `/etc/logrotate.d/bifocal-api`:

```
/var/log/bifocal-api/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        systemctl reload bifocal-api
    endscript
}
```

### 7. Health Checks

Implement comprehensive health check:

```python
@app.route('/health/detailed')
def detailed_health():
    checks = {
        'api': True,
        'mediapipe': True,
        'opencv': True,
        'disk_space': psutil.disk_usage('/').percent < 90,
        'memory': psutil.virtual_memory().percent < 90,
    }
    
    status = 'healthy' if all(checks.values()) else 'unhealthy'
    code = 200 if status == 'healthy' else 503
    
    return jsonify({
        'status': status,
        'checks': checks,
        'timestamp': datetime.now().isoformat()
    }), code
```

---

## Troubleshooting

### Common Issues

1. **Port already in use**
```bash
sudo lsof -i :5000
sudo kill -9 <PID>
```

2. **Permission denied**
```bash
sudo chown -R www-data:www-data /opt/bifocal-api
```

3. **Out of memory**
```bash
# Increase swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

4. **Slow processing**
- Reduce image resolution
- Increase worker processes
- Add more RAM
- Use GPU acceleration

---

## Maintenance

### Regular Tasks

```bash
# Update dependencies
pip list --outdated
pip install -U <package>

# Check disk space
df -h

# Check memory
free -h

# Check logs
tail -f /var/log/bifocal-api/error.log

# Restart service
sudo systemctl restart bifocal-api
```

### Performance Monitoring

```bash
# CPU usage
top -p $(pgrep -f flask_api)

# Memory usage
ps aux | grep flask_api

# Network connections
netstat -an | grep :5000
```

---

## Support

For issues or questions:
1. Check logs: `/var/log/bifocal-api/`
2. Verify service status: `systemctl status bifocal-api`
3. Test endpoints: `curl http://localhost:5000/health`
4. Review documentation
