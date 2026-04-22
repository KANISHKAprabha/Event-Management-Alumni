# Alumni Event Portal - Docker Setup

A Django-based alumni event management portal with event registration, payment integration, and student management features.

## 🚀 Quick Start with Docker

### Prerequisites
- Docker and Docker Compose installed
- Git (to clone the repository)

### 1. Clone and Setup
```bash
git clone <your-repo-url>
cd alumni_event_portal
```

### 2. Environment Configuration
```bash
# Copy environment template
cp env.example .env

# Edit .env file with your configuration
nano .env
```

### 3. Build and Run
```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

### 4. Access the Application
- **Main Application**: http://localhost:8900
- **Admin Panel**: http://localhost:8900/admin (admin/admin123)
- **Nginx Proxy**: http://localhost:8903 (optional)

## 📋 Services and Ports

| Service | Port | Description |
|---------|------|-------------|
| Django App | 8900 | Main web application |
| PostgreSQL | 8901 | Database |
| Redis | 8902 | Cache & Celery broker |
| Nginx | 8903 | Reverse proxy (optional) |
| 8904-8910 | Reserved | For future services |

## 🛠️ Development Commands

### Docker Commands
```bash
# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f web

# Stop services
docker-compose down

# Rebuild specific service
docker-compose up --build web

# Access Django shell
docker-compose exec web python manage.py shell

# Run Django commands
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py collectstatic
```

### Database Management
```bash
# Create superuser
docker-compose exec web python manage.py createsuperuser

# Run migrations
docker-compose exec web python manage.py migrate

# Access database
docker-compose exec db psql -U alumni_user -d alumni_event_db
```

## 🔧 Configuration

### Environment Variables
Key environment variables in `.env`:

```bash
# Django
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=postgresql://alumni_user:alumni_password@db:5432/alumni_event_db

# Redis
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Razorpay (optional)
RAZORPAY_KEY_ID=your-razorpay-key-id
RAZORPAY_KEY_SECRET=your-razorpay-key-secret
```

## 📁 Project Structure

```
alumni_event_portal/
├── alumin_event/           # Django project
│   ├── alumin_event/       # Main settings
│   ├── events/            # Events app
│   ├── manage.py
│   └── requirements.txt
├── docker-compose.yml     # Docker orchestration
├── Dockerfile            # Django app container
├── nginx.conf           # Nginx configuration
├── entrypoint.sh        # Container startup script
├── env.example          # Environment template
└── README.md           # This file
```

## 🎯 Features

- **Event Management**: Create, update, and manage alumni events
- **Registration System**: Dynamic form creation and submission
- **Payment Integration**: Razorpay payment gateway
- **Student Management**: Alumni database and profiles
- **Background Tasks**: Celery for async processing
- **Admin Panel**: Django admin interface
- **Social Authentication**: Google OAuth integration

## 🔍 Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```bash
   # Check what's using the port
   netstat -tulpn | grep :8900
   
   # Stop conflicting services or change ports in docker-compose.yml
   ```

2. **Database Connection Issues**
   ```bash
   # Check database logs
   docker-compose logs db
   
   # Restart database
   docker-compose restart db
   ```

3. **Permission Issues**
   ```bash
   # Fix file permissions
   sudo chown -R $USER:$USER .
   chmod +x entrypoint.sh
   ```

4. **Static Files Not Loading**
   ```bash
   # Collect static files
   docker-compose exec web python manage.py collectstatic --noinput
   ```

### Health Checks
```bash
# Check service health
docker-compose ps

# Test application
curl http://localhost:8900/

# Test database
docker-compose exec db pg_isready -U alumni_user
```

## 🚀 Production Deployment

For production deployment:

1. **Update Environment Variables**
   - Set `DEBUG=False`
   - Use strong `SECRET_KEY`
   - Configure proper `ALLOWED_HOSTS`
   - Set up email and payment credentials

2. **Security Considerations**
   - Use environment variables for secrets
   - Enable HTTPS with SSL certificates
   - Configure proper firewall rules
   - Regular security updates

3. **Performance Optimization**
   - Use production database (PostgreSQL)
   - Configure Redis for caching
   - Set up proper logging
   - Monitor resource usage

## 📞 Support

For issues and questions:
- Check the logs: `docker-compose logs`
- Review the configuration files
- Ensure all environment variables are set correctly

## 📄 License

This project is licensed under the MIT License.
