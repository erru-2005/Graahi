# Graahi - Face Recognition Attendance System

A modern, AI-powered attendance management system built with FastAPI and InsightFace for accurate face recognition and automated reporting.

## Features

- **Real-time Face Recognition**: Uses InsightFace for high-accuracy facial recognition
- **Web-based Interface**: Clean, responsive web UI for administration and attendance monitoring
- **Automated Reporting**: Scheduled daily email reports for faculty attendance
- **Faculty Management**: Add, edit, and manage faculty members with photo uploads
- **Attendance Tracking**: Real-time attendance logging with timestamps
- **Configurable Settings**: Adjustable thresholds for recognition accuracy and timeouts
- **Multi-format Support**: Supports various image formats for faculty photos

## Technology Stack

- **Backend**: FastAPI (Python)
- **AI/ML**: InsightFace for face recognition
- **Frontend**: HTML/CSS/JavaScript with Jinja2 templates
- **Database**: JSON-based storage (local files)
- **Scheduling**: APScheduler for automated tasks
- **Computer Vision**: OpenCV for image processing

## Installation

### Prerequisites

- Python 3.8+
- Webcam (for attendance capture)
- Internet connection (for email reports)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd InsightFace_AI_FAST_API
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

4. Open your browser and navigate to `http://localhost:8000`

## Configuration

The system uses a configuration file at `database/config.json`. Default settings include:

- `attendance_timeout`: 10 seconds
- `inactivity_timeout`: 5 seconds
- `match_threshold`: 0.45
- `min_face_size`: 15 pixels
- `internet_alert_interval`: 5 minutes
- `email_report_time`: "22:00"

## Usage

### Admin Login

1. Access the admin panel at `http://localhost:8000/admin`
2. Use the credentials stored in `database/admin_credentials.json`

### Faculty Management

- **Add Faculty**: Upload photos and register new faculty members
- **Edit Faculty**: Update information and replace photos
- **List Faculty**: View all registered faculty with attendance statistics

### Attendance System

- **Real-time Monitoring**: The system continuously monitors for faces
- **Automatic Recognition**: Matches detected faces against registered faculty
- **Attendance Logging**: Records attendance with timestamps

### Reports

- **Daily Email Reports**: Automatically sent at configured time
- **Manual Reports**: Generate reports through the admin interface

## API Endpoints

### Main Routes
- `GET /` - Home page
- `GET /admin` - Admin login
- `POST /admin/login` - Admin authentication
- `GET /admin/dashboard` - Admin dashboard

### Faculty Management
- `GET /admin/faculty` - List faculty
- `GET /admin/faculty/add` - Add faculty form
- `POST /admin/faculty/add` - Add new faculty
- `GET /admin/faculty/edit/{id}` - Edit faculty form
- `POST /admin/faculty/edit/{id}` - Update faculty

### Attendance
- `GET /attendance` - Attendance interface
- `POST /attendance/capture` - Capture attendance
- `GET /attendance/status` - Get attendance status

### Configuration
- `GET /admin/config` - Configuration settings
- `POST /admin/config` - Update configuration

## Project Structure

```
├── app.py                 # Main FastAPI application
├── main.py               # Alternative attendance system script
├── cleanup_embeddings.py # Utility for cleaning embeddings
├── faculty_daily_email.py # Email reporting functionality
├── send_email.py         # Email sending utilities
├── requirements.txt      # Python dependencies
├── database/
│   ├── config.json       # System configuration
│   ├── admin_credentials.json # Admin login credentials
│   ├── Faculty_data.json # Faculty information
│   └── attendance/       # Attendance logs
├── static/               # Static files (CSS, JS, images)
├── templates/            # HTML templates
└── __pycache__/          # Python cache files
```

## Development

### Running in Development Mode

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Testing

The system includes automated face recognition testing. Run the main.py script for standalone testing:

```bash
python main.py
```

## Troubleshooting

### Common Issues

1. **InsightFace Initialization Failed**
   - Ensure you have sufficient RAM (at least 4GB recommended)
   - Check that all dependencies are installed correctly

2. **Camera Not Detected**
   - Verify camera permissions
   - Check if another application is using the camera

3. **Email Reports Not Sending**
   - Configure email settings in the system
   - Check internet connectivity
   - Verify SMTP credentials

4. **Low Recognition Accuracy**
   - Adjust `match_threshold` in configuration
   - Ensure good lighting conditions
   - Use high-quality photos for faculty registration

### Logs

Check the `database/logs/` directory for system logs and error messages.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions, please open an issue in the repository or contact the development team.