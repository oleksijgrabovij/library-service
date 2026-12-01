
# Library Service API

Library Service is a REST API for managing books, users, and book borrowings.

The application allows users to browse available books, register accounts, borrow books, and return them. Administrators can manage the book catalog and view borrowing records.

## Technologies

- Python 3.12
- Django 5.2
- Django REST Framework
- SimpleJWT
- SQLite
- drf-spectacular (Swagger / OpenAPI)
- Coverage.py
- Flake8
- python-dotenv

## Features

### Books Service

- List all books
- Retrieve book details
- Create books (admin only)
- Update books (admin only)
- Delete books (admin only)
- Validate inventory, cover type, and daily fee

### Users Service

- User registration using email
- JWT authentication
- Access and refresh tokens
- View personal profile
- Update personal profile
- Custom User model

### Borrowings Service

- Create book borrowings
- View borrowing history
- Retrieve borrowing details
- Filter borrowings by active status
- Filter borrowings by user ID (admin only)
- Automatically decrease inventory when borrowing a book
- Return borrowed books
- Automatically increase inventory when returning a book
- Prevent borrowing unavailable books
- Prevent returning the same book twice

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/oleksijgrabovij/library-service.git
cd library-service
```

### 2. Create a virtual environment

On Windows:

```cmd
py -3.12 -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```cmd
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file based on `.env.example`.

On Windows:

```cmd
copy .env.example .env
```

Generate a new Django secret key:

```cmd
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Update `.env` with the generated key:

```dotenv
DJANGO_SECRET_KEY=your_generated_secret_key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Never commit your `.env` file to GitHub.

### 5. Apply migrations

```cmd
python manage.py migrate
```

### 6. Create an administrator

```cmd
python manage.py createsuperuser
```

Enter an email address and password.

### 7. Start the development server

```cmd
python manage.py runserver
```

The API is available at:

http://127.0.0.1:8000/

## API Endpoints

### Books

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/books/` | List books | Public |
| GET | `/api/books/{id}/` | Book details | Public |
| POST | `/api/books/` | Create a book | Admin |
| PUT | `/api/books/{id}/` | Update a book | Admin |
| PATCH | `/api/books/{id}/` | Partially update a book | Admin |
| DELETE | `/api/books/{id}/` | Delete a book | Admin |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users/` | Register a user |
| POST | `/api/users/token/` | Obtain JWT tokens |
| POST | `/api/users/token/refresh/` | Refresh access token |
| GET | `/api/users/me/` | View personal profile |
| PATCH | `/api/users/me/` | Update personal profile |

### Borrowings

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/borrowings/` | List borrowings |
| POST | `/api/borrowings/` | Create a borrowing |
| GET | `/api/borrowings/{id}/` | Borrowing details |
| POST | `/api/borrowings/{id}/return/` | Return a book |

Borrowing filters:

- `GET /api/borrowings/?is_active=true`
- `GET /api/borrowings/?is_active=false`
- `GET /api/borrowings/?user_id=1`

Regular users can only access their own borrowings.

Administrators can access all borrowings and filter by user ID.

## Authentication

The project uses JWT authentication.

To obtain an access token, send a POST request to:

`/api/users/token/`

Request body:

```json
{
    "email": "user@example.com",
    "password": "your_password"
}
```

The API returns `access` and `refresh` tokens.

Include the access token in requests to protected endpoints:

```text
Authorization: Bearer YOUR_ACCESS_TOKEN
```

## API Documentation

Interactive Swagger documentation:

http://127.0.0.1:8000/api/docs/

OpenAPI schema:

http://127.0.0.1:8000/api/schema/

Swagger provides information about the available endpoints, request parameters, and responses.

## Testing

The project includes automated tests for Books, Users, and Borrowings.

Run all tests:

```cmd
python manage.py test
```

Run tests with coverage:

```cmd
coverage run --source=books,users,borrowings --omit="*/migrations/*,*/tests.py" manage.py test
coverage report -m
```

Generate an HTML coverage report:

```cmd
coverage html
```

Open `htmlcov/index.html` to view the report.

### Test Results

Latest local test results:

- 40 automated tests
- 40 tests passed
- 98% code coverage across the Books, Users, and Borrowings applications

Coverage excludes migration files and test files.

## Code Quality

The project uses Flake8 for Python code style checks.

Run:

```cmd
python -m flake8 .
```

Flake8 settings are stored in `.flake8`.

## Database

SQLite is used as the development database.

The database is created automatically when migrations are applied.

The local database file is excluded from Git.

## Project Structure

```text
library-service/
├── books/
├── borrowings/
├── users/
├── library_service/
│   ├── settings.py
│   └── urls.py
├── .env.example
├── .flake8
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Notes

The implemented project scope includes book management, user authentication, borrowing management, automated tests, and Swagger documentation.

Telegram notifications, payment processing, and Docker deployment are not included in the current implementation.
