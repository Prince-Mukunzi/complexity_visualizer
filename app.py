from dotenv import load_dotenv
import os
from flask import Flask, request, jsonify
from factorial import bubble_sort, linear_search, binary_search, nested_loops
import time
from flask_httpauth import HTTPBasicAuth
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash


load_dotenv()
USER = os.getenv('DB_USER')
PASSWORD = os.getenv('DB_PASSWORD')
HOST = os.getenv('DB_HOST')
PORT = os.getenv('DB_PORT')
DB = os.getenv('DB_NAME')

db = SQLAlchemy()


class Analysis(db.Model):
    __tablename__ = 'analysis'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    algorithm = db.Column(db.String(255), nullable=False)
    items = db.Column(db.Integer, nullable=False)
    steps = db.Column(db.Integer, nullable=False)
    start = db.Column(db.Float, nullable=False)
    end = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Float, nullable=False)


ALGO_MAP = {
    "bubble": bubble_sort,
    "linear": linear_search,
    "binary": binary_search,
    "nested": nested_loops
}

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB}"
db.init_app(app)

auth = HTTPBasicAuth()

credentials = {
    "optimusprime": generate_password_hash('Megatron', method='pbkdf2:sha256')
}


@auth.verify_password
def verify_password(username, password):
    if username in credentials and check_password_hash(credentials.get(username), password):
        return username
    return None


# GET analysis
@app.route('/analysis')
@auth.login_required
def retrieve_analysis():
    algo = request.args.get('algo')
    limit = request.args.get('limit', type=int, default=5)

    try:
        query = Analysis.query
        if algo:
            query = query.filter(Analysis.algorithm == algo)

        records = query.order_by(Analysis.id.asc()).limit(limit).all()
    except Exception as e:
        return jsonify({f"Error: {e}"})

    return jsonify([
        {
            "id": r.id,
            "algorithm": r.algorithm,
            "items": r.items,
            "steps": r.steps,
            "start": r.start,
            "end": r.end,
            "duration_seconds": r.duration
        }
        for r in records
    ])


# POST analysis
@app.route('/api/save', methods=['POST'])
@auth.login_required
def save_analysis():
    algo = request.args.get('algo', '').lower()
    n = request.args.get('n', type=int, default=1000)
    steps = request.args.get('steps', type=int, default=10)

    if algo not in ALGO_MAP:
        return jsonify({"error": f"{algo} not supported"}), 400

    start = time.perf_counter()
    ALGO_MAP[algo](n, steps=steps)
    end = time.perf_counter()
    duration = end - start

    try:
        record = Analysis(
            algorithm=algo,
            items=n,
            steps=steps,
            start=start,
            end=end,
            duration=duration
        )
        db.session.add(record)
        db.session.commit()

        record_id = record.id
    except Exception as e:
        return jsonify({f"Error: {e}"})

    return jsonify({
        "Status": "Saved",
        "ID": record_id,
        "Duration": duration
    }), 201


if __name__ == '__main__':
    app.run(debug=True, port=1111)
