# Email Validator

Email validation system with web interface and REST API for local development.

## Features

- ✅ Bulk email validation via CSV upload
- ✅ Single email validation
- ✅ REST API with authentication
- ✅ Comprehensive validation (Syntax, DNS, MX, SMTP)
- ✅ Disposable email detection
- ✅ Role-based email detection
- ✅ User management & API keys
- ✅ Activity logging
- ✅ Export results (CSV)

## Quick Start (Local Development)

1. **Setup MySQL** - Start XAMPP MySQL server
2. **Initialize Database** - Run `python init_local_db.py`
3. **Run Application** - Run `python run.py`
4. **Access** - Open `http://localhost:5000`

📖 **Full Guide:** See `QUICK_START.md`

## Default Credentials

```
Username: admin
Password: admin123
```

## API Usage

```bash
curl "http://localhost:5000/api/v1/validate?email=test@example.com&api_key=YOUR_API_KEY"
```

## Requirements

- Python 3.8+
- MySQL (XAMPP)
- See `requirements.txt` for Python packages

## License

Proprietary - All rights reserved
