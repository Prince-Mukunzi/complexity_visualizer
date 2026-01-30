from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os
from flask import Flask, request, jsonify
from factorial import bubble_sort, linear_search, binary_search, nested_loops
import time
from flask_httpauth import HTTPBasicAuth
from werkzeug.security import generate_password_hash, check_password_hash


load_dotenv()
USER = os.getenv('DB_USER')
PASSWORD = os.getenv('DB_PASSWORD')
HOST = os.getenv('DB_HOST')
PORT = os.getenv('DB_PORT')
DB = os.getenv('DB_NAME')

Base = declarative_base()
engine = create_engine(f'mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB}')


class Analysis(Base):
    __tablename__ = 'analysis'

    id = Column(Integer, primary_key=True, autoincrement=True)
    algorithm = Column(String(255), nullable=False)
    items = Column(Integer, nullable=False)
    steps = Column(Integer, nullable=False)
    start = Column(Float, nullable=False)
    end = Column(Float, nullable=False)
    duration = Column(Float, nullable=False)


ALGO_MAP = {
    "bubble": bubble_sort,
    "linear": linear_search,
    "binary": binary_search,
    "nested": nested_loops
}

app = Flask(__name__)
auth = HTTPBasicAuth()

credentials = {
    "Admin": generate_password_hash('admin123', method='pbkdf2:sha256'),
    "optimusprime": generate_password_hash('Megatron', method='pbkdf2:sha256')
}

Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)


@auth.verify_password
def verify_password(username, password):
    if username in credentials and check_password_hash(credentials.get(username), password):
        return username
    return None


@app.route('/analysis')
@auth.login_required
def retrieve_analysis():
    algo = request.args.get('algo')
    limit = request.args.get('limit', type=int, default=5)

    session = Session()
    try:
        query = session.query(Analysis)
        if algo:
            query = query.filter(Analysis.algorithm == algo)

        records = query.order_by(Analysis.id.desc()).limit(limit).all()
    finally:
        session.close()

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


@app.route('/api/save', methods=['POST'])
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

    session = Session()
    try:
        record = Analysis(
            algorithm=algo,
            items=n,
            steps=steps,
            start=start,
            end=end,
            duration=duration
        )
        session.add(record)
        session.commit()

        record_id = record.id
    finally:
        session.close()

    return jsonify({
        "Status": "Saved",
        "ID": record_id,
        "Duration": duration
    }), 201


if __name__ == '__main__':
    app.run(debug=True, port=3000)
