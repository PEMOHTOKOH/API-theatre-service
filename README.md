# API-theatre-service

A Django REST Framework API for browsing theatre performances, choosing seats, and booking tickets online.

## Features

- Browse plays, cast members, genres, theatre halls, and scheduled performances.
- Check hall dimensions and occupied seats before booking.
- Reserve several seats in one request. An invalid or occupied seat causes the
  whole request to fail.
- View and cancel your own reservations. Cancellation releases the seats for
  another visitor; reservations for shows that have started cannot be cancelled.
- List endpoints are paginated (20 items per page, use `?page=N`).
- Manage the theatre catalogue and local accounts in Django admin.

## Run locally

From PowerShell, using Python 3.12 or newer, run:

~~~powershell
git clone --branch develop https://github.com/PEMOHTOKOH/API-theatre-service.git
Set-Location API-theatre-service
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
~~~

## Configuration

Settings are read from environment variables. For local work, copy
`.env.example` to `.env` (it is git-ignored) and edit the values:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Required. Django secret key. Use a unique random value outside local development. |
| `DEBUG` | `True` or `False`. Defaults to `False` when not set. |
| `ALLOWED_HOSTS` | Comma-separated host names, for example `localhost,127.0.0.1`. |

Real environment variables take precedence over values in `.env`.

## Try a reservation

1. Open the [Browsable API](http://127.0.0.1:8000/). The home page redirects
   to the API index. The catalogue and seat availability are public.
2. Open [Performances](http://127.0.0.1:8000/api/theatre/performances/) and
   copy the ID of the demo performance. Open its detail page and select
   **Extra Actions > Seats** to see which seats are booked.
3. Select **Log in** and enter the username and password you chose in
   createsuperuser. To try the flow as a regular visitor, first create a user
   without staff access under **Users** in [Django admin](http://127.0.0.1:8000/admin/).
4. Open [Reservations](http://127.0.0.1:8000/api/theatre/reservations/).
   In **Raw data**, select **application/json** and submit the example below
   with the selected performance ID and free seats.
5. Refresh the seats page to see your seats marked as booked. Open
   /api/theatre/reservations/{id}/ using the returned reservation ID and
   select **DELETE** to cancel it. The seats become available again.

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
belongs to its hall, is available for that performance, and the performance has
not taken place yet. Simultaneous requests for the same seat are safe: the
database enforces uniqueness, so only one of them succeeds.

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

## Database diagram and screenshots

Open [the database diagram](docs/theatre-erd.drawio) in [diagrams.net](https://app.diagrams.net/).
It includes the built-in Django user, the catalogue, and the reservation and
ticket relationships.

| API index | Performance catalogue | Seat availability |
| --- | --- | --- |
| [Screenshot](docs/screenshots/api-root.png) | [Screenshot](docs/screenshots/performances.png) | [Screenshot](docs/screenshots/seat-availability.png) |
