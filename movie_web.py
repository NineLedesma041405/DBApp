"""
run from the repo root (same folder as this file): python test_movie_web.py
http://127.0.0.1:5001/movies

"""
from flask import Flask, redirect, url_for

from src.movie.routes import movie_bp

app = Flask(__name__, template_folder="ui")
app.secret_key = "dev-only-change-me"   # needed for flash messages; fine for local testing
app.register_blueprint(movie_bp)


@app.route("/")
def home():
    return redirect(url_for("movie.movie_list"))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
