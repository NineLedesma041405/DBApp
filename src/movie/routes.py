"""
Movie Record Management

plug into main app with:

    from src.movie.routes import movie_bp
    app.register_blueprint(movie_bp)

    GET  /movies                     list + filter screenings
    GET  /movies/<id>                view one screening
    GET  /movies/new                 add form   (?movie_id=N pre-fills an existing film)
    POST /movies/new                 save new screening
    GET  /movies/<id>/edit           update form
    POST /movies/<id>/edit           save changes
    POST /movies/<id>/delete         delete screening

Flash messages need app.secret_key to be set on the main app.
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from src.movie.functions import (
    AGE_RATINGS,
    MovieError,
    add_movie,
    delete_movie,
    format_time,
    get_film_details,
    get_filter_choices,
    get_movie,
    list_movies,
    update_movie,
)

movie_bp = Blueprint("movie", __name__, url_prefix="/movies")

FILTER_FIELDS = ("screening_id", "movie_id", "title", "screening_date",
                 "genre", "language", "min_available_seats")


@movie_bp.app_template_filter("hhmm")
def hhmm_filter(value):
    """Use in templates as {{ movie.start_time | hhmm }}."""
    return format_time(value)


def _form_values(source):
    """Copy submitted form fields so the form can be re-shown after an error."""
    return {key: (source.get(key) or "").strip() for key in source.keys()}


@movie_bp.route("", methods=["GET"])
def movie_list():
    filters = {field: request.args.get(field, "").strip() for field in FILTER_FIELDS}
    errors = []
    for number_field in ("screening_id", "movie_id", "min_available_seats"):
        if filters[number_field] and not filters[number_field].isdigit():
            errors.append(f"{number_field.replace('_', ' ').capitalize()} must be a whole number.")
            filters[number_field] = ""
    for message in errors:
        flash(message, "warning")

    movies = list_movies(**filters)
    genres, languages = get_filter_choices()
    return render_template(
        "movie_list.html",
        movies=movies,
        filters=filters,
        genres=genres,
        languages=languages,
        filtering=any(filters.values()),
    )


@movie_bp.route("/<int:screening_id>", methods=["GET"])
def movie_detail(screening_id):
    movie = get_movie(screening_id)
    if movie is None:
        abort(404)
    other_screenings = [m for m in list_movies(movie_id=movie["movie_id"])
                        if m["screening_id"] != screening_id]
    return render_template("movie_detail.html", movie=movie, other_screenings=other_screenings)


@movie_bp.route("/new", methods=["GET", "POST"])
def movie_add():
    if request.method == "POST":
        values = _form_values(request.form)
        try:
            new_id = add_movie(values)
        except MovieError as err:
            flash(str(err), "danger")
            return render_template("movie_form.html", mode="add", values=values,
                                   age_ratings=AGE_RATINGS), 400
        flash(f"Screening #{new_id} added.", "success")
        return redirect(url_for("movie.movie_detail", screening_id=new_id))

    values = {}
    movie_id = request.args.get("movie_id", "").strip()
    if movie_id:
        film = get_film_details(movie_id) if movie_id.isdigit() else None
        if film:
            values = {key: str(val) for key, val in film.items()}
            flash(f"Loaded the details of movie ID {movie_id} ('{film['title']}'). "
                  "Fill in the screening schedule below.", "info")
        else:
            values = {"movie_id": movie_id}
            flash(f"Movie ID {movie_id} is new. Enter the film's details below.", "info")
    return render_template("movie_form.html", mode="add", values=values, age_ratings=AGE_RATINGS)


@movie_bp.route("/<int:screening_id>/edit", methods=["GET", "POST"])
def movie_edit(screening_id):
    movie = get_movie(screening_id)
    if movie is None:
        abort(404)
    same_film_count = len(list_movies(movie_id=movie["movie_id"]))

    if request.method == "POST":
        values = _form_values(request.form)
        try:
            film_rows = update_movie(screening_id, values)
        except MovieError as err:
            flash(str(err), "danger")
            return render_template("movie_form.html", mode="edit", movie=movie, values=values,
                                   age_ratings=AGE_RATINGS, same_film_count=same_film_count), 400
        message = f"Screening #{screening_id} updated."
        if film_rows > 1:
            message += f" Title and genre were applied to all {film_rows} screenings of this film."
        flash(message, "success")
        return redirect(url_for("movie.movie_detail", screening_id=screening_id))

    values = {
        "title": movie["title"],
        "genre": movie["genre"],
        "screening_date": str(movie["screening_date"]),
        "start_time": format_time(movie["start_time"]),
        "venue": movie["venue"],
        "seating_capacity": str(movie["seating_capacity"]),
    }
    return render_template("movie_form.html", mode="edit", movie=movie, values=values,
                           age_ratings=AGE_RATINGS, same_film_count=same_film_count)


@movie_bp.route("/<int:screening_id>/delete", methods=["POST"])
def movie_delete(screening_id):
    try:
        delete_movie(screening_id)
    except MovieError as err:
        flash(str(err), "danger")
        return redirect(url_for("movie.movie_detail", screening_id=screening_id))
    flash(f"Screening #{screening_id} deleted.", "success")
    return redirect(url_for("movie.movie_list"))
