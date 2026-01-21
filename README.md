# Email Validator

Professional email validation system with web interface and REST API.

## Features

- ✅ Bulk email validation via CSV/Excel upload
- ✅ Single email validation
- ✅ REST API with authentication
- ✅ Comprehensive validation (Syntax, DNS, MX, SMTP)
- ✅ Disposable email detection
- ✅ Role-based email detection
- ✅ User management & API keys
- ✅ Job history & tracking
- ✅ Export results (CSV)

## Installation

### Prerequisites
- Python 3.8+
- MySQL Server
- pip (Python package manager)

### Setup

1. **Clone the repository**
```bash
git clone https://github.com/manish01745/Email-Validator-Manish.git
cd Email-Validator-Manish
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure database**
   - Start your MySQL server
   - Update database credentials in `config.py` if needed

4. **Initialize database**
```bash
python init_local_db.py
```

5. **Run the application**
```bash
python run.py
```

6. **Access the application**
   - Open your browser and navigate to `http://localhost:5000`
   - Login with default credentials (see below)

## Default Credentials

```
Username: admin
Password: admin123
```

**⚠️ Important:** Change the default password after first login.

## API Usage

### Validate Single Email
```bash
curl "http://localhost:5000/api/v1/validate?email=test@example.com&api_key=YOUR_API_KEY"
```

### Health Check
```bash
curl "http://localhost:5000/api/v1/health"
```

## Configuration

Edit `config.py` to customize:
- Database connection
- Upload limits
- Validation timeout
- Session settings

## Project Structure

```
├── app/                    # Application code
│   ├── routes/            # Route handlers
│   ├── services/          # Business logic
│   ├── templates/         # HTML templates
│   └── models.py          # Database models
├── uploads/               # Uploaded files
├── results/               # Validation results
├── logs/                  # Application logs
├── config.py              # Configuration
├── run.py                 # Application entry point
└── requirements.txt       # Python dependencies
```

## License

Proprietary - All rights reserved
