"""
Movie Record Management

Functions:
    list_movies(...)        List / filter screenings (with available seats)
    get_movie(id)           View one screening's details
    get_film_details(id)    Look up a film's details by movie_id
    add_movie(data)         Add a new screening
    update_movie(id, data)  Update a screening
    delete_movie(id)        Delete a screening

"""
from datetime import datetime, time, timedelta

from mysql.connector import Error as MySQLError

from src.connector import get_connection

AGE_RATINGS = ("G", "PG", "R-13", "R-16", "R-18")

# Fields that describe the FILM itself. They must be the same for every
# screening that shares a movie_id.
FILM_FIELDS = ("title", "genre", "language", "runtime_minutes", "age_rating")

# Fields the proposal allows to be updated
UPDATABLE_FIELDS = ("title", "genre", "screening_date", "start_time", "venue", "seating_capacity")

# MySQL error numbers we translate into friendly messages
ER_DUP_ENTRY = 1062            # UNIQUE constraint (venue + date + start time)
ER_ROW_IS_REFERENCED = 1451    # FK: tickets still point to this screening
ER_CHECK_CONSTRAINT = 3819     # CHECK constraint failed

SELECT_COLUMNS = """
    screening_id, movie_id, title, genre, language, runtime_minutes, age_rating,
    screening_date, start_time, venue, seating_capacity, seats_booked, available_seats
"""

class MovieError(Exception):
    """A problem the user can fix. The message is safe to display."""


def _query(sql, params=(), one=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone() if one else cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def to_minutes(value):
    if isinstance(value, timedelta):
        return int(value.total_seconds() // 60)
    if isinstance(value, time):
        return value.hour * 60 + value.minute
    hours, minutes = str(value).split(":")[:2]
    return int(hours) * 60 + int(minutes)


def format_time(value):
    if value is None or value == "":
        return ""
    total = to_minutes(value)
    return f"{total // 60:02d}:{total % 60:02d}"


def _text(data, field, label, max_len, errors):
    value = str(data.get(field) or "").strip()
    if not value:
        errors.append(f"{label} is required.")
    elif len(value) > max_len:
        errors.append(f"{label} must be at most {max_len} characters.")
    return value


def _whole_number(data, field, label, low, high, errors):
    raw = str(data.get(field) or "").strip()
    try:
        number = int(raw)
    except ValueError:
        errors.append(f"{label} must be a whole number.")
        return None
    if not low <= number <= high:
        errors.append(f"{label} must be between {low} and {high}.")
    return number


def _clean(data, fields):
    errors, clean = [], {}
    for field in fields:
        if field == "movie_id":
            clean[field] = _whole_number(data, field, "Movie ID", 1, 2_147_483_647, errors)
        elif field == "title":
            clean[field] = _text(data, field, "Title", 150, errors)
        elif field == "genre":
            clean[field] = _text(data, field, "Genre", 50, errors)
        elif field == "language":
            clean[field] = _text(data, field, "Language", 50, errors)
        elif field == "venue":
            clean[field] = _text(data, field, "Venue", 50, errors)
        elif field == "runtime_minutes":
            clean[field] = _whole_number(data, field, "Runtime (minutes)", 1, 600, errors)
        elif field == "seating_capacity":
            clean[field] = _whole_number(data, field, "Seating capacity", 1, 1000, errors)
        elif field == "age_rating":
            value = str(data.get(field) or "").strip()
            if value not in AGE_RATINGS:
                errors.append("Age rating must be one of: " + ", ".join(AGE_RATINGS) + ".")
            clean[field] = value
        elif field == "screening_date":
            raw = str(data.get(field) or "").strip()
            try:
                clean[field] = datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
            except ValueError:
                errors.append("Date must be a valid date (YYYY-MM-DD).")
        elif field == "start_time":
            raw = str(data.get(field) or "").strip()
            parsed = None
            for fmt in ("%H:%M", "%H:%M:%S"):
                try:
                    parsed = datetime.strptime(raw, fmt).time()
                    break
                except ValueError:
                    pass
            if parsed is None:
                errors.append("Start time must be a valid time (HH:MM).")
            else:
                clean[field] = parsed.strftime("%H:%M:%S")
    if errors:
        raise MovieError(" ".join(errors))
    return clean


def _check_venue_free(cursor, venue, screening_date, start_time, runtime, ignore_id=None):
    cursor.execute(
        """
        SELECT screening_id, title, start_time, runtime_minutes
        FROM movierecordmanagement
        WHERE venue = %s AND screening_date = %s AND screening_id <> %s
        """,
        (venue, screening_date, ignore_id or 0),
    )
    new_start = to_minutes(start_time)
    new_end = new_start + runtime
    for other in cursor.fetchall():
        other_start = to_minutes(other["start_time"])
        other_end = other_start + other["runtime_minutes"]
        if new_start < other_end and other_start < new_end:
            raise MovieError(
                f"{venue} is already showing '{other['title']}' "
                f"(screening #{other['screening_id']}) from {format_time(other['start_time'])} "
                f"for {other['runtime_minutes']} minutes on {screening_date}. Pick another time or venue."
            )


def _friendly_db_error(err):
    if err.errno == ER_DUP_ENTRY:
        return MovieError("That venue already has a screening at this date and start time.")
    if err.errno == ER_ROW_IS_REFERENCED:
        return MovieError("This screening still has tickets booked, so it cannot be deleted.")
    if err.errno == ER_CHECK_CONSTRAINT:
        return MovieError("Runtime and seating capacity must be greater than zero.")
    return None


# List / Filter
def list_movies(screening_id=None, movie_id=None, title=None, screening_date=None,
                genre=None, language=None, min_available_seats=None):
    conditions, params = [], []
    if screening_id not in (None, ""):
        conditions.append("screening_id = %s")
        params.append(int(screening_id))
    if movie_id not in (None, ""):
        conditions.append("movie_id = %s")
        params.append(int(movie_id))
    if title:
        conditions.append("title LIKE %s")
        params.append(f"%{title.strip()}%")
    if screening_date:
        conditions.append("screening_date = %s")
        params.append(screening_date)
    if genre:
        conditions.append("genre = %s")
        params.append(genre)
    if language:
        conditions.append("language = %s")
        params.append(language)
    if min_available_seats not in (None, ""):
        conditions.append("available_seats >= %s")
        params.append(int(min_available_seats))

    sql = f"SELECT {SELECT_COLUMNS} FROM screening_availability"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY screening_date, start_time, screening_id"
    return _query(sql, tuple(params))


def get_filter_choices():
    genres = _query("SELECT DISTINCT genre FROM movierecordmanagement ORDER BY genre")
    languages = _query("SELECT DISTINCT language FROM movierecordmanagement ORDER BY language")
    return [g["genre"] for g in genres], [l["language"] for l in languages]


# View
def get_movie(screening_id):
    return _query(
        f"SELECT {SELECT_COLUMNS} FROM screening_availability WHERE screening_id = %s",
        (int(screening_id),),
        one=True,
    )


def get_film_details(movie_id):
    return _query(
        """
        SELECT movie_id, title, genre, language, runtime_minutes, age_rating
        FROM movierecordmanagement
        WHERE movie_id = %s
        ORDER BY screening_id
        LIMIT 1
        """,
        (int(movie_id),),
        one=True,
    )


# Add
def add_movie(data):
    clean = _clean(data, ("movie_id",) + FILM_FIELDS +
                   ("screening_date", "start_time", "venue", "seating_capacity"))

    existing = get_film_details(clean["movie_id"])
    if existing:
        mismatched = [
            field.replace("_", " ")
            for field in FILM_FIELDS
            if str(existing[field]).strip().lower() != str(clean[field]).strip().lower()
        ]
        if mismatched:
            raise MovieError(
                f"Movie ID {clean['movie_id']} is already '{existing['title']}'. "
                f"These details don't match its other screenings: {', '.join(mismatched)}. "
                "Use the same details, or a new movie ID for a different film."
            )

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        _check_venue_free(cursor, clean["venue"], clean["screening_date"],
                          clean["start_time"], clean["runtime_minutes"])
        cursor.execute(
            """
            INSERT INTO movierecordmanagement
                (movie_id, title, genre, language, runtime_minutes, age_rating,
                 screening_date, start_time, venue, seating_capacity)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (clean["movie_id"], clean["title"], clean["genre"], clean["language"],
             clean["runtime_minutes"], clean["age_rating"], clean["screening_date"],
             clean["start_time"], clean["venue"], clean["seating_capacity"]),
        )
        conn.commit()
        return cursor.lastrowid
    except MySQLError as err:
        conn.rollback()
        raise _friendly_db_error(err) or err
    finally:
        cursor.close()
        conn.close()


# Update
def update_movie(screening_id, data):
    current = get_movie(screening_id)
    if current is None:
        raise MovieError(f"Screening #{screening_id} does not exist.")

    clean = _clean(data, UPDATABLE_FIELDS)

    if clean["seating_capacity"] < current["seats_booked"]:
        raise MovieError(
            f"Seating capacity can't be lower than the {current['seats_booked']} "
            "seats already booked for this screening."
        )

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        _check_venue_free(cursor, clean["venue"], clean["screening_date"], clean["start_time"],
                          current["runtime_minutes"], ignore_id=current["screening_id"])
        cursor.execute(
            """
            UPDATE movierecordmanagement
            SET screening_date = %s, start_time = %s, venue = %s, seating_capacity = %s
            WHERE screening_id = %s
            """,
            (clean["screening_date"], clean["start_time"], clean["venue"],
             clean["seating_capacity"], current["screening_id"]),
        )
        cursor.execute(
            "UPDATE movierecordmanagement SET title = %s, genre = %s WHERE movie_id = %s",
            (clean["title"], clean["genre"], current["movie_id"]),
        )
        film_rows = cursor.rowcount
        conn.commit()
        return film_rows
    except MySQLError as err:
        conn.rollback()
        raise _friendly_db_error(err) or err
    finally:
        cursor.close()
        conn.close()

def delete_movie(screening_id):
    current = get_movie(screening_id)
    if current is None:
        raise MovieError(f"Screening #{screening_id} does not exist.")
    if current["seats_booked"] > 0:
        raise MovieError(
            f"Screening #{screening_id} has {current['seats_booked']} ticket(s) booked, "
            "so it can't be deleted. Remove or move those tickets first."
        )

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movierecordmanagement WHERE screening_id = %s",
                       (int(screening_id),))
        conn.commit()
        return cursor.rowcount
    except MySQLError as err:
        conn.rollback()
        raise _friendly_db_error(err) or err
    finally:
        cursor.close()
        conn.close()
