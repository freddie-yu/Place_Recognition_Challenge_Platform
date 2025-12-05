# Place Recognition Challenge Platform

A full-stack web application for hosting and managing place recognition algorithm competitions. This platform allows participants to submit their algorithms, view leaderboards, and track performance metrics.

## 🏗️ Architecture

### Backend (Django)
- **Framework**: Django 3.0.2 with Django REST Framework
- **Database**: SQLite (configured, with PyMySQL support for potential MySQL migration)
- **Authentication**: Knox token authentication
- **API**: RESTful API endpoints for algorithm submissions and data retrieval

### Frontend (React)
- **Framework**: React with React Router v6
- **UI Library**: Material-UI (@material-ui/core)
- **State Management**: Redux with Redux Thunk
- **HTTP Client**: Axios
- **Additional Libraries**: 
  - react-chartjs-2 for data visualization
  - react-table for leaderboard display
  - Formik & Yup for form validation

## 📁 Project Structure

```
├── accounts/                 # User authentication app (currently disabled)
│   ├── api.py               # Register, Login, User APIs
│   ├── serializers.py       # User serializers
│   └── urls.py              # Auth endpoints
│
├── myapi/                   # Main API application
│   ├── models.py            # Post, Docker, Leaderboardhistory, User models
│   ├── serializers.py       # API serializers
│   ├── views.py             # PostView for file uploads
│   └── admin.py             # Admin configurations
│
├── reactjs/src/
│   ├── components/          # Reusable React components
│   │   ├── dashboard/       # Dashboard widgets (Graphs, Leaderboard, etc.)
│   │   ├── account/         # User account components
│   │   ├── customer/        # Participant management
│   │   ├── myAlgorithm/     # User's algorithm submissions
│   │   ├── newAlgorithms/   # Algorithm submission form
│   │   └── settings/        # User settings
│   │
│   ├── pages/               # Main application pages
│   │   ├── Dashboard.js     # Main dashboard
│   │   ├── MyAlgorithm.js   # User's submissions
│   │   ├── NewAlgorithms.js # Submit new algorithm
│   │   ├── CustomerList.js  # View participants
│   │   └── Login.js         # Login page
│   │
│   ├── Redux/               # State management (for blog functionality)
│   │   ├── actions.js       # Redux actions
│   │   ├── reducers.js      # Redux reducers
│   │   └── store.js         # Redux store configuration
│   │
│   └── routes.js            # Application routing
│
└── django_docker_sample/    # Django project settings
    ├── settings.py          # Main configuration
    └── urls.py              # URL routing
```

## 🗄️ Database Models

### Post
Stores algorithm submissions with:
- `title`: Algorithm name
- `content`: Description
- `file`: Uploaded algorithm file
- `create_date`: Submission timestamp
- `memory_consumption`: Memory usage metrics
- `accuracy`: Algorithm accuracy score
- `execution_time`: Runtime performance

### Docker
Represents Docker containers for algorithms:
- `docker_id`: Unique identifier
- `algorithm_name`: Name of the algorithm
- `create_date`, `delete_date`: Lifecycle timestamps
- Performance metrics (memory, accuracy, execution_time)
- `owner`: ForeignKey to Django User

### Leaderboardhistory
Tracks ranking history:
- `rank`: Position on leaderboard
- `docker_id`: Reference to Docker instance

### User (Custom)
Extended user information including demographics and contact details

## 🚀 Getting Started

### Prerequisites

```bash
# Backend
Python 3.7+
Django 3.0.2
djangorestframework
django-cors-headers
pymysql

# Frontend
Node.js 14+
npm or yarn
```

### Backend Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

The backend will run on `http://localhost:8000`

### Frontend Setup

```bash
# Navigate to React directory
cd reactjs

# Install dependencies
npm install

# Set environment variable
# Create .env file with:
REACT_APP_HOST_IP_ADDRESS=http://localhost:8000

# Start development server
npm start
```

The frontend will run on `http://localhost:3000`

## 🔌 API Endpoints

### Main API
- `GET /api/myapi/` - List all algorithm submissions
- `POST /api/myapi/` - Submit new algorithm (multipart/form-data)

### Authentication (Currently Disabled)
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `GET /auth/user` - Get current user
- `POST /auth/logout` - User logout

## 📊 Key Features

### Dashboard
- **Leaderboard**: Real-time ranking of algorithms by performance
- **Graphs**: Visual performance comparisons using Chart.js
- **Latest Algorithms**: Recent submissions display
- **Performance Metrics**: Accuracy, execution time, memory consumption

### Algorithm Submission
- Upload algorithm files via form
- Automatic metadata extraction (planned)
- Performance evaluation tracking

### User Management
- User profiles with detailed information
- Participant directory
- Account settings and preferences

### Data Visualization
- Bar charts for algorithm comparison
- Historical performance tracking
- Interactive leaderboard with sorting

## 🔒 Authentication Status

**Note**: Authentication is currently disabled in the codebase. The Knox authentication system and accounts app are commented out in:
- `django_docker_sample/settings.py` (INSTALLED_APPS)
- `django_docker_sample/urls.py` (URL patterns)

To enable authentication:
1. Uncomment relevant sections in settings and URLs
2. Run migrations for the accounts app
3. Update frontend to handle token authentication

## 🎨 UI/UX Features

- Material-UI based design system
- Responsive layout with mobile support
- Dashboard with sidebar navigation
- Form validation using Formik & Yup
- Dark/light theme support (configured)
- Perfect Scrollbar for smooth scrolling

## 📝 Configuration Notes

### CORS Settings
```python
CORS_ORIGIN_ALLOW_ALL = True  # For development only
```

### Database
Currently using SQLite (`db32`). PyMySQL is configured for potential MySQL migration.

## 📦 Dependencies

### Backend Key Packages
- `django==3.0.2`
- `djangorestframework`
- `django-cors-headers`
- `pymysql`
- `django-rest-knox` (for authentication)

### Frontend Key Packages
- `react` & `react-dom`
- `react-router-dom` v6
- `@material-ui/core`
- `axios`
- `redux`, `react-redux`, `redux-thunk`
- `chart.js`, `react-chartjs-2`
- `formik`, `yup`
- `antd`


## ⚠️ Security Warnings

**Before deploying to production:**
- Change `SECRET_KEY` in settings.py
- Set `DEBUG = False`
- Configure proper `ALLOWED_HOSTS`
- Implement proper CORS settings (disable `CORS_ORIGIN_ALLOW_ALL`)
- Add proper authentication and authorization
- Secure file upload validation
- Add rate limiting for API endpoints
- Use environment variables for sensitive data

## 📞 Support

For issues or questions, please email cunliangyu19@gmail.com or create an issue in the project repository.
