from datetime import datetime
import os

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import desc

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///movies.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Movie(db.Model):
    __tablename__ = 'movies'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    director = db.Column(db.String(120), nullable=False)
    genre = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    rating = db.Column(db.Float, nullable=False)
    synopsis = db.Column(db.Text, nullable=True)
    poster_url = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'director': self.director,
            'genre': self.genre,
            'year': self.year,
            'rating': self.rating,
            'synopsis': self.synopsis or '',
            'poster_url': self.poster_url or '',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


def validate_payload(data):
    required = ['title', 'director', 'genre', 'year', 'rating']
    for field in required:
        if field not in data or str(data[field]).strip() == '':
            return f'O campo {field} é obrigatório.'

    try:
        year = int(data['year'])
        if year < 1888 or year > 2100:
            return 'O campo year precisa estar entre 1888 e 2100.'
    except (ValueError, TypeError):
        return 'O campo year precisa ser numérico.'

    try:
        rating = float(data['rating'])
        if rating < 0 or rating > 10:
            return 'O campo rating precisa estar entre 0 e 10.'
    except (ValueError, TypeError):
        return 'O campo rating precisa ser numérico.'

    return None


@app.route('/')
def home():
    return jsonify({'message': 'Movie Library API online'})


@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


@app.route('/movies', methods=['GET'])
def list_movies():
    search = request.args.get('search', '').strip()
    query = Movie.query

    if search:
        like = f'%{search}%'
        query = query.filter(
            db.or_(
                Movie.title.ilike(like),
                Movie.director.ilike(like),
                Movie.genre.ilike(like)
            )
        )

    movies = query.order_by(desc(Movie.created_at)).all()
    return jsonify([movie.to_dict() for movie in movies])


@app.route('/movies/<int:movie_id>', methods=['GET'])
def get_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    return jsonify(movie.to_dict())


@app.route('/movies', methods=['POST'])
def create_movie():
    data = request.get_json() or {}
    error = validate_payload(data)
    if error:
        return jsonify({'error': error}), 400

    movie = Movie(
        title=data['title'].strip(),
        director=data['director'].strip(),
        genre=data['genre'].strip(),
        year=int(data['year']),
        rating=float(data['rating']),
        synopsis=(data.get('synopsis') or '').strip(),
        poster_url=(data.get('poster_url') or '').strip(),
    )
    db.session.add(movie)
    db.session.commit()
    return jsonify(movie.to_dict()), 201


@app.route('/movies/<int:movie_id>', methods=['PUT'])
def update_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    data = request.get_json() or {}
    error = validate_payload(data)
    if error:
        return jsonify({'error': error}), 400

    movie.title = data['title'].strip()
    movie.director = data['director'].strip()
    movie.genre = data['genre'].strip()
    movie.year = int(data['year'])
    movie.rating = float(data['rating'])
    movie.synopsis = (data.get('synopsis') or '').strip()
    movie.poster_url = (data.get('poster_url') or '').strip()
    db.session.commit()
    return jsonify(movie.to_dict())


@app.route('/movies/<int:movie_id>', methods=['DELETE'])
def delete_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    db.session.delete(movie)
    db.session.commit()
    return jsonify({'message': 'Filme removido com sucesso.'})


with app.app_context():
    db.create_all()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)))
