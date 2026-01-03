# News Application - Django Backend

A comprehensive Django-based news platform with role-based access control, automated email/social media notifications, and a RESTful API.

## Quick Start: From Clone to API Tests (Step-by-Step)

1. Create and activate a virtual environment
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

3. Configure database
   - Ensure your database settings in `news_project/settings.py` are correct (MariaDB/MySQL or SQLite).
   - Create the database if using MariaDB/MySQL.

4. Apply migrations and create role groups/permissions
   ```bash
   python manage.py migrate
   ```

5. Load demo data for quick testing (creates users, publishers, articles/newsletters, subscriptions)
   ```bash
   python manage.py seed_demo
   ```
   - Demo credentials:
     - Editor: `editor1` / `EditorPass123!`
     - Journalist: `journalist1` / `JournalistPass123!`
     - Reader: `reader1` / `ReaderPass123!`

6. Run the development server (optional for manual testing)
   ```bash
   python manage.py runserver
   ```
   - Web UI: http://localhost:8000
   - API root: http://localhost:8000/api/

7. Run automated API tests (subscription filtering, roles, etc.)
   ```bash
   python manage.py test news_app
   ```

8. (Optional) Configure email/Twitter in `.env` to see approval notifications
   - See the Configuration section below.

## Manual API Testing (curl/Postman)

1. Authenticate (use session via Django login or add token if configured). With session auth, log in at `/admin/` or `/login/`, then call endpoints.

2. Reader fetching subscribed articles (after seed_demo)
   ```bash
   curl -s -b cookiejar -c cookiejar http://localhost:8000/api/articles/
   ```

3. Editor approving an article
   ```bash
   # Replace 1 with a pending article ID
   curl -X POST -b cookiejar -c cookiejar http://localhost:8000/api/articles/1/approve/
   ```

4. List newsletters (role-aware)
   ```bash
   curl -s -b cookiejar -c cookiejar http://localhost:8000/api/newsletters/
   ```

## Features

### User Roles
- **Readers**: Subscribe to publishers and journalists, view approved articles
- **Journalists**: Write and submit articles for approval, publish newsletters
- **Editors**: Review and approve articles, manage publishers and journalists

### Core Functionality
- **Article Management**: Complete workflow from submission to publication
- **Publisher System**: Multiple editors and journalists per publication
- **Subscriptions**: Readers can subscribe to publishers or individual journalists
- **Automated Notifications**: Email subscribers when articles are approved
- **Social Media Integration**: Auto-post approved articles to X (Twitter)
- **RESTful API**: Complete API for third-party integrations
- **Role-Based Access Control**: Group-based permissions system

### API Endpoints
- `GET/POST /api/articles/` - List/create articles
- `GET /api/articles/{id}/` - Article details
- `POST /api/articles/{id}/approve/` - Approve article (editors only)
- `GET /api/articles/pending_approval/` - Pending articles (editors only)
- `GET/POST /api/newsletters/` - Newsletter management
- `POST /api/newsletters/{id}/subscribe/` - Subscribe to newsletter
- `GET /api/publishers/` - List publishers

## Installation

### Requirements
- Python 3.8+
- MariaDB/MySQL
- pip

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd news_project
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure database**
   - Create MariaDB database: `CREATE DATABASE news_db;`
   - Update `settings.py` with your database credentials

5. **Apply migrations**
   ```bash
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run development server**
   ```bash
   python manage.py runserver
   ```

8. **Access the application**
   - Web Interface: http://localhost:8000
   - Admin Panel: http://localhost:8000/admin
   - API: http://localhost:8000/api/

## Configuration

### Email Setup (Gmail)
1. Enable 2-factor authentication on your Gmail account
2. Generate an App Password
3. Update `.env` with your credentials:
   ```
   EMAIL_HOST_USER=your_email@gmail.com
   EMAIL_HOST_PASSWORD=your_app_password
   ```

### X (Twitter) API Setup
1. Register at https://developer.twitter.com
2. Create an API v2 project with elevated access
3. Generate your Bearer Token
4. Update `.env` with your credentials:
   ```
   TWITTER_BEARER_TOKEN=your_bearer_token
   ```

## Usage

### Creating Articles (Journalists)
1. Login with journalist account
2. Navigate to article creation
3. Fill in title, content, select publisher
4. Submit for approval

### Approving Articles (Editors)
1. Login with editor account
2. Go to "Pending Approval"
3. Review article details
4. Click "Approve" - triggers email and tweet

### Subscribing (Readers)
1. Login with reader account
2. Browse publishers
3. Click "Subscribe"
4. Receive emails when subscribed publishers publish articles

## Testing

Run automated tests:
```bash
python manage.py test news_app
```

View coverage:
```bash
coverage run --source='.' manage.py test news_app
coverage report
```

## API Documentation

### Authentication
All API endpoints require authentication. Use session authentication or token-based auth.

### Example Requests

**List Articles (with subscription filtering)**
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/articles/
```

**Approve Article (editors only)**
```bash
curl -X POST \
  -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/articles/1/approve/
```

## Project Structure

```
news_project/
├── news_project/
│   ├── settings.py      # Django settings
│   ├── urls.py          # Main URL routing
│   └── wsgi.py
├── news_app/
│   ├── models.py        # Database models
│   ├── views.py         # Views and ViewSets
│   ├── serializers.py   # DRF serializers
│   ├── signals.py       # Email/Twitter notifications
│   ├── tests.py         # Unit tests
│   └── urls.py          # App URL routing
├── templates/           # HTML templates
├── manage.py
└── requirements.txt
```

## Database Schema

### Key Tables
- **CustomUser**: Extended Django User with role and subscription fields
- **Publisher**: News publications with editors and journalists
- **Article**: News articles with approval workflow
- **Newsletter**: Publications authored by journalists or publishers

## Security Considerations

- Implements Role-Based Access Control (RBAC)
- Validates user permissions for all operations
- Uses Django's CSRF protection
- Sensitive data stored in environment variables
- SQL injection prevention via ORM

## Performance Optimizations

- Database indexing on frequently queried fields
- Query optimization with `select_related()` and `prefetch_related()`
- Pagination on all list endpoints
- Caching strategies for frequently accessed data

## Troubleshooting

### Email not sending
- Check EMAIL_HOST_USER and EMAIL_HOST_PASSWORD in settings
- Verify Gmail app password is correctly generated
- Check spam folder

### Twitter API errors
- Verify TWITTER_BEARER_TOKEN is correct
- Ensure API has elevated access
- Check Twitter API v2 quota limits

### Database connection errors
- Verify MariaDB is running
- Check database credentials in settings.py
- Ensure database exists

## License

This project is part of a Django capstone project for educational purposes.

## Support

For issues or questions, please create an issue in the repository.
