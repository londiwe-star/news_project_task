# Django News Application - Complete Setup Guide

Follow these step-by-step instructions to get the news application running on your machine.

## Prerequisites

Before starting, ensure you have installed:
- **Python 3.8+** (https://www.python.org/downloads/)
- **pip** (Python package manager - comes with Python)
- **MariaDB 10.5+** (https://mariadb.org/download/) OR **MySQL 8.0+**
- **Git** (https://git-scm.com/download)

## Step 1: Clone or Download the Project

```bash
# Clone the project (if using Git)
git clone <your-repository-url>
cd news-project

# OR download as ZIP and extract
unzip news-project.zip
cd news-project
```

## Step 2: Create a Python Virtual Environment

```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` appear in your terminal prompt after activation.

## Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:
- Django 4.2+
- djangorestframework
- python-decouple (for environment variables)
- requests (for X/Twitter API)
- mysqlclient (for MariaDB/MySQL)
- pytest and pytest-django (for testing)

## Step 4: Configure Environment Variables

Create a `.env` file in the root project directory:

```bash
touch .env
```

Edit the `.env` file and add:

```env
# Database Configuration
DB_ENGINE=django.db.backends.mysql
DB_NAME=news_db
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=3306

# Django Settings
SECRET_KEY=your-secret-key-change-this-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Email Configuration (Gmail Example)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password

# Twitter/X API Configuration
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_token_secret
TWITTER_BEARER_TOKEN=your_bearer_token
```

### Generate a Secret Key

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copy the output and replace `your-secret-key-change-this-in-production`.

## Step 5: Create and Configure the Database

### Option A: Using MySQL/MariaDB Command Line

```bash
# Login to MySQL/MariaDB
mysql -u root -p

# In MySQL prompt, run:
CREATE DATABASE news_db;
CREATE USER 'django_user'@'localhost' IDENTIFIED BY 'secure_password';
GRANT ALL PRIVILEGES ON news_db.* TO 'django_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

Update your `.env` file:
```env
DB_USER=django_user
DB_PASSWORD=secure_password
```

### Option B: Using phpMyAdmin

1. Open phpMyAdmin in your browser (usually http://localhost/phpmyadmin)
2. Click "New" to create a new database
3. Name it `news_db`
4. Click "Create"

## Step 6: Run Database Migrations

```bash
python manage.py migrate
```

This creates all necessary tables in your database. You should see output like:
```
Running migrations:
  Applying contenttypes.0001_initial... OK
  Applying auth.0001_initial... OK
  ...
  Applying news_app.0001_initial... OK
```

## Step 7: Create a Superuser (Admin Account)

```bash
python manage.py createsuperuser
```

Follow the prompts:
```
Username: admin
Email: admin@example.com
Password: (enter a secure password)
Password (again): (confirm password)
```

## Step 8: Run the Development Server

```bash
python manage.py runserver
```

You should see:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.
```

## Step 9: Access the Application

### Django Admin Panel
- URL: http://localhost:8000/admin/
- Login with your superuser credentials
- Manage articles, publishers, users, and newsletters

### API Endpoints
- Base URL: http://localhost:8000/api/
- All endpoints require authentication (login with admin user)

**Available API Endpoints:**

1. **Articles**
   - GET `/api/articles/` - List articles (filtered by subscription)
   - POST `/api/articles/` - Create article (journalists)
   - GET `/api/articles/{id}/` - Retrieve article
   - PUT `/api/articles/{id}/` - Update article
   - DELETE `/api/articles/{id}/` - Delete article

2. **Approval**
   - POST `/api/articles/{id}/approve/` - Approve article (editors)
   - POST `/api/articles/{id}/reject/` - Reject article (editors)

3. **Publishers**
   - GET `/api/publishers/` - List publishers
   - POST `/api/publishers/` - Create publisher (admin)

4. **Newsletters**
   - GET `/api/newsletters/` - List newsletters
   - POST `/api/newsletters/` - Create newsletter
   - POST `/api/newsletters/{id}/subscribe/` - Subscribe to newsletter
   - POST `/api/newsletters/{id}/unsubscribe/` - Unsubscribe from newsletter

5. **Users**
   - GET `/api/users/` - List users
   - POST `/api/users/` - Create user (admin)

## Step 10: Test the API (Using cURL or Postman)

### Login and Get Token

```bash
curl -X POST http://localhost:8000/api-auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"your_password"}'
```

### Create a Publisher

```bash
curl -X POST http://localhost:8000/api/publishers/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name":"Tech News Daily",
    "description":"Technology news",
    "website":"https://technewsdaily.com"
  }'
```

### Create an Article

```bash
curl -X POST http://localhost:8000/api/articles/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "title":"Breaking: New AI Technology",
    "content":"Article content here...",
    "publisher":1,
    "author":"John Doe"
  }'
```

### Approve an Article

```bash
curl -X POST http://localhost:8000/api/articles/1/approve/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Step 11: Run Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_api.py

# Run with coverage report
pytest --cov=news_app
```

You should see test results like:
```
test_api.py::test_article_creation PASSED
test_api.py::test_subscription_filtering PASSED
...
================================ 14 passed in 2.34s ================================
```

## Step 12: Stop the Server

```bash
# In terminal where server is running
Press CTRL + C
```

## Common Issues & Solutions

### Issue: "django.db.utils.OperationalError: can't connect to MySQL server"

**Solution:**
- Ensure MariaDB/MySQL is running
- Check `.env` file database credentials
- Verify DB_HOST and DB_PORT are correct

### Issue: "ModuleNotFoundError: No module named 'mysql'"

**Solution:**
```bash
pip install mysqlclient
# On macOS, you may need:
brew install mysql
```

### Issue: "No such table" errors

**Solution:**
```bash
python manage.py migrate
```

### Issue: "Permission denied for user 'root'@'localhost'"

**Solution:**
```bash
mysql -u root -p
ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
FLUSH PRIVILEGES;
```

## Production Deployment Notes

Before deploying to production:

1. Change `DEBUG=False` in `.env`
2. Update `ALLOWED_HOSTS` with your domain
3. Generate a new `SECRET_KEY`
4. Configure a production-grade database
5. Set up proper email service
6. Use environment-specific settings
7. Run security checks: `python manage.py check --deploy`
8. Collect static files: `python manage.py collectstatic`

## Project Structure

```
news-project/
├── manage.py
├── requirements.txt
├── .env (create this)
├── SETUP_INSTRUCTIONS.md
├── news_project/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── news_app/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── signals.py
│   ├── urls.py
│   └── views.py
├── templates/
│   └── (HTML templates)
└── tests/
    └── test_api.py
```

## Next Steps

1. Create publishers and newsletters in the admin panel
2. Create user accounts with different roles
3. Create test articles and test the approval workflow
4. Subscribe users to newsletters
5. Monitor email notifications
6. Test API endpoints with your preferred HTTP client

## Support & Debugging

Enable debug logging in `settings.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'DEBUG',
    },
}
```

For API debugging, use Django REST Framework's browsable API at:
- http://localhost:8000/api/

Happy coding!
