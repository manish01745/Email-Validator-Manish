# Quick Start Guide - Email Validator (Local)

## Step 1: Database Setup (Ek baar)
```bash
python init_local_db.py
```
**Output:**
```
[OK] Created test users:
   [Admin] username: admin, password: admin123
   [User]  username: test, password: test123
```

## Step 2: Run Application
```bash
python run.py
```

## Step 3: Open Browser
```
http://localhost:5000
```

## Step 4: Login
```
Username: admin
Password: admin123
```

## Done! 🎉

---

## Test Email Validation

### Single Email:
1. Dashboard pe jao
2. Email enter karo: `test@gmail.com`
3. "Validate" click karo

### Bulk Upload:
1. "Bulk Validation" pe jao
2. CSV file upload karo
3. History mein result dekho

---

## Troubleshooting

**Database error?**
```bash
python init_local_db.py
```

**Port busy?**
Edit `run.py`, change port to 5001

**Import error?**
```bash
pip install flask flask-sqlalchemy flask-login pandas openpyxl dnspython
```

---

**Bas itna hi! Simple hai! 🚀**
