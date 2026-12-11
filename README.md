# 4320-Trip-Reservation-System'
# Trip Reservation System

A Flask application for reserving seats on a 48-seat bus. It uses SQLite through Flask-SQLAlchemy, as required by the IT 4320 project.

## Features

- Main menu for student reservations and administrator login
- 12-row by 4-column seating chart
- Seat prices: A = $100, B = $75, C = $50, D = $100
- Checks that a seat is available before saving a reservation
- Generates a reservation confirmation code
- Saves reservations in `reservations.db` using SQLAlchemy
- Administrator dashboard with seating chart, reservations, and total sales
- Administrator can delete a reservation
- Main Menu link on every page

## Run on macOS

Open this folder in VS Code and run these commands in the terminal:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5001 in a browser.

If you already have a virtual environment, activate it and run `pip install -r requirements.txt` followed by `python app.py`.

## Administrator accounts in the supplied database

- `admin1` / `12345`
- `admin2` / `24680`
- `admin3` / `98765`

## Database note

The included `reservations.db` is the database supplied with the assignment. Make a backup before experimenting with reservations or deleting sample data.

## Docker

Build and run with:

```bash
docker build -t trip-reservation-system .
docker run --rm -p 5001:5001 -e PORT=5001 trip-reservation-system
```
