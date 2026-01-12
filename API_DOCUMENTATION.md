# Email Validator API Documentation

## Base URL
```
Local: http://localhost:5000/api/v1
```

---

## Authentication
All API requests require an API key. You can get your API key from the dashboard after logging in.

---

## Endpoints

### 1. Validate Email
Validate a single email address.

**Endpoint:** `/validate`  
**Methods:** `GET`, `POST`

#### Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `api_key` | string | Yes | Your API authentication key |
| `email` | string | Yes | Email address to validate |

#### GET Request Example
```bash
curl "http://localhost:5000/api/v1/validate?api_key=YOUR_API_KEY&email=test@gmail.com"
```

#### POST Request Example
```bash
curl -X POST http://localhost:5000/api/v1/validate \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "YOUR_API_KEY",
    "email": "test@gmail.com"
  }'
```

#### Success Response (200 OK)
```json
{
  "success": true,
  "data": {
    "email": "test@gmail.com",
    "status": "deliverable",
    "validation_status": "VALID",
    "reason": "mailbox_confirmed",
    "score": 100,
    "checks": {
      "syntax": true,
      "domain": true,
      "mx_records": true,
      "smtp": true,
      "disposable": false,
      "role_based": false
    }
  }
}
```

#### Status Values
| Status | Description |
|--------|-------------|
| `deliverable` | Email is valid and can receive emails |
| `undeliverable` | Email is invalid or doesn't exist |
| `risky` | Email might be valid but has risk factors |

#### Validation Status
| Status | Description |
|--------|-------------|
| `VALID` | Email passed all checks |
| `INVALID` | Email failed validation |
| `RISKY` | Email has potential issues |

#### Error Responses

**Missing API Key (401)**
```json
{
  "success": false,
  "error": "Missing api_key parameter",
  "message": "API key is required for authentication"
}
```

**Missing Email (400)**
```json
{
  "success": false,
  "error": "Missing email parameter",
  "message": "Email address is required"
}
```

**Invalid API Key (403)**
```json
{
  "success": false,
  "error": "Invalid API Key",
  "message": "The provided API key is not valid"
}
```

**Account Deactivated (403)**
```json
{
  "success": false,
  "error": "Account Deactivated",
  "message": "Your account has been deactivated. Please contact support."
}
```

**Internal Error (500)**
```json
{
  "success": false,
  "error": "Internal Server Error",
  "message": "An unexpected error occurred during validation"
}
```

---

### 2. Health Check
Check if the API is running.

**Endpoint:** `/health`  
**Method:** `GET`

#### Request Example
```bash
curl "http://localhost:5000/api/v1/health"
```

#### Response (200 OK)
```json
{
  "success": true,
  "status": "healthy",
  "service": "Email Validator API",
  "version": "1.0"
}
```

---

## Code Examples

### Python
```python
import requests

API_KEY = "your_api_key_here"
EMAIL = "test@example.com"

# GET request
response = requests.get(
    "http://localhost:5000/api/v1/validate",
    params={
        "api_key": API_KEY,
        "email": EMAIL
    }
)

result = response.json()
print(result)

# POST request
response = requests.post(
    "http://localhost:5000/api/v1/validate",
    json={
        "api_key": API_KEY,
        "email": EMAIL
    }
)

result = response.json()
if result["success"]:
    print(f"Email: {result['data']['email']}")
    print(f"Status: {result['data']['status']}")
    print(f"Score: {result['data']['score']}")
else:
    print(f"Error: {result['error']}")
```

### JavaScript (Node.js)
```javascript
const axios = require('axios');

const API_KEY = 'your_api_key_here';
const EMAIL = 'test@example.com';

// GET request
axios.get('http://localhost:5000/api/v1/validate', {
    params: {
        api_key: API_KEY,
        email: EMAIL
    }
})
.then(response => {
    console.log(response.data);
})
.catch(error => {
    console.error(error.response.data);
});

// POST request
axios.post('http://localhost:5000/api/v1/validate', {
    api_key: API_KEY,
    email: EMAIL
})
.then(response => {
    const data = response.data;
    if (data.success) {
        console.log(`Email: ${data.data.email}`);
        console.log(`Status: ${data.data.status}`);
        console.log(`Score: ${data.data.score}`);
    }
})
.catch(error => {
    console.error(error.response.data);
});
```

### PHP
```php
<?php
$api_key = 'your_api_key_here';
$email = 'test@example.com';

// Using cURL
$url = 'http://localhost:5000/api/v1/validate?' . http_build_query([
    'api_key' => $api_key,
    'email' => $email
]);

$ch = curl_init($url);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
$response = curl_exec($ch);
curl_close($ch);

$result = json_decode($response, true);

if ($result['success']) {
    echo "Email: " . $result['data']['email'] . "\n";
    echo "Status: " . $result['data']['status'] . "\n";
    echo "Score: " . $result['data']['score'] . "\n";
} else {
    echo "Error: " . $result['error'] . "\n";
}
?>
```

---

## Rate Limits
- No rate limits currently enforced
- Fair usage policy applies
- Contact support for high-volume needs

---

## Support
For API support or questions:
- Email: support@your-domain.com
- Dashboard: http://localhost:5000/dashboard

---

## Changelog

### Version 1.0 (Current)
- Initial API release
- Email validation endpoint
- Health check endpoint
- Support for GET and POST methods
- Comprehensive error handling
