# Database Setup Guide

This application uses **MySQL** as the primary database for storing user data, validation jobs, and results.

## Prerequisites

- MySQL Server 5.7+ or MySQL 8.0+
- MySQL client (optional, for manual database management)

## Quick Setup

### Option 1: Using XAMPP (Recommended for Windows)

1. **Install XAMPP**
   - Download from [https://www.apachefriends.org/](https://www.apachefriends.org/)
   - Install and start the MySQL service

2. **Access phpMyAdmin**
   - Open `http://localhost/phpmyadmin`
   - Default credentials: username `root`, no password

3. **Create Database**
   - Click "New" in the left sidebar
   - Database name: `email_validation`
   - Collation: `utf8mb4_general_ci`
   - Click "Create"

4. **Initialize Tables**
   ```bash
   python init_local_db.py
   ```

### Option 2: Using MySQL Command Line

1. **Login to MySQL**
   ```bash
   mysql -u root -p
   ```

2. **Create Database**
   ```sql
   CREATE DATABASE email_validation CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
   EXIT;
   ```

3. **Initialize Tables**
   ```bash
   python init_local_db.py
   ```

## Database Configuration

The database connection is configured in `config.py`:

```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost/email_validation'
```

### Connection String Format
```
mysql+pymysql://[username]:[password]@[host]/[database_name]
```

### Custom Configuration

If you need to change database credentials:

1. Open `config.py`
2. Update the `SQLALCHEMY_DATABASE_URI` line:
   ```python
   SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://your_user:your_password@localhost/email_validation'
   ```

## Database Schema

The application creates the following tables:

### 1. **users**
Stores user account information
- `id` - Primary key
- `username` - Unique username
- `email` - User email
- `password` - Hashed password
- `api_key` - Unique API key for authentication
- `is_admin` - Admin flag
- `is_active` - Account status
- `created_at` - Registration timestamp

### 2. **validation_jobs**
Tracks bulk validation jobs
- `id` - Primary key
- `user_id` - Foreign key to users
- `filename` - Original uploaded filename
- `status` - Job status (pending/processing/completed/failed/cancelled)
- `total_emails` - Total emails in file
- `valid_count` - Count of valid emails
- `invalid_count` - Count of invalid emails
- `risky_count` - Count of risky emails
- `result_file` - Path to result file
- `created_at` - Job creation timestamp
- `completed_at` - Job completion timestamp

### 3. **api_logs**
Logs API requests
- `id` - Primary key
- `user_id` - Foreign key to users
- `email` - Validated email
- `status` - Validation result
- `ip_address` - Request IP
- `created_at` - Request timestamp

## Default Users

After running `init_local_db.py`, two test users are created:

**Admin User:**
```
Username: admin
Password: admin123
Email: admin@test.com
```

**Regular User:**
```
Username: test
Password: test123
Email: test@test.com
```

**⚠️ Security Note:** Change these passwords in production!

## Database Management

### Reset Database
To completely reset the database (⚠️ **WARNING: This deletes all data**):
```bash
python init_local_db.py
```

### Backup Database
```bash
mysqldump -u root -p email_validation > backup.sql
```

### Restore Database
```bash
mysql -u root -p email_validation < backup.sql
```

## Troubleshooting

### Error: "Can't connect to MySQL server"
- Ensure MySQL service is running
- Check if port 3306 is open
- Verify credentials in `config.py`

### Error: "Access denied for user"
- Check username and password in `config.py`
- Ensure the user has proper permissions

### Error: "Unknown database 'email_validation'"
- Create the database manually (see Quick Setup)
- Run `init_local_db.py`

### Error: "No module named 'pymysql'"
- Install required packages:
  ```bash
  pip install -r requirements.txt
  ```

## Production Deployment

For production environments:

1. **Use Strong Credentials**
   - Create a dedicated MySQL user
   - Use a strong password
   - Grant only necessary permissions

2. **Update Configuration**
   ```python
   SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://prod_user:strong_password@localhost/email_validation'
   ```

3. **Enable SSL** (if available)
   ```python
   SQLALCHEMY_ENGINE_OPTIONS = {
       'connect_args': {
           'ssl': {
               'ssl_ca': '/path/to/ca-cert.pem'
           }
       }
   }
   ```

4. **Regular Backups**
   - Set up automated daily backups
   - Store backups in a secure location
   - Test restore procedures regularly

## Support

For database-related issues:
- Check application logs in `logs/` directory
- Review MySQL error logs
- Ensure all dependencies are installed
