# API-theatre-service

A Django REST Framework API for browsing theatre performances, choosing seats, and booking tickets online.

## Run locally

From PowerShell, using Python 3.12 or newer:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
~~~

Open [Django admin](http://127.0.0.1:8000/admin/) to add plays, actors, genres,
halls, performances, and visitor accounts. Use **Log in** in the
[browsable API](http://127.0.0.1:8000/api/theatre/) to book as a visitor.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/theatre/actors/ | Browse actors |
| GET | /api/theatre/genres/ | Browse genres |
| GET | /api/theatre/plays/ | Browse plays |
| GET | /api/theatre/halls/ | Browse theatre halls |
| GET | /api/theatre/performances/ | Browse the schedule |
| GET | /api/theatre/performances/{id}/seats/ | Get hall dimensions and occupied seats |
| GET | /api/theatre/reservations/ | List your reservations |
| GET | /api/theatre/reservations/{id}/ | View your reservation |
| POST | /api/theatre/reservations/ | Book one or more seats |
| DELETE | /api/theatre/reservations/{id}/ | Cancel your booking and release its seats |

Rows and seats start at 1. A reservation is saved only if every selected seat
belongs to its hall and is available for that performance.

~~~json
{
  "tickets": [
    {"performance": 1, "row": 2, "seat": 5},
    {"performance": 1, "row": 2, "seat": 6}
  ]
}
~~~

## API documentation and tests

With the development server running:

- [Swagger UI](http://127.0.0.1:8000/api/doc/swagger/)
- [Redoc](http://127.0.0.1:8000/api/doc/redoc/)
- [OpenAPI schema](http://127.0.0.1:8000/api/doc/)

For reservation requests in Swagger UI, sign in on the browsable API first and
open Swagger UI in the same browser at the same host.

Run the tests from PowerShell:

~~~powershell
.\.venv\Scripts\python.exe manage.py test
~~~

GitHub Actions runs the tests and validates the OpenAPI schema on pushes and
pull requests.
