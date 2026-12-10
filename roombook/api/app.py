import os
import socket

import psycopg
import redis
from flask import Flask, jsonify

app = Flask(__name__)

cache = redis.Redis(host=os.getenv("REDIS_HOST", "cache"), port=6379)


def connexion():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


@app.get("/salles")
def salles():
    with connexion() as conn:
        lignes = conn.execute("SELECT nom, capacite FROM salles ORDER BY nom").fetchall()
    visites = cache.incr("visites:salles")
    return jsonify(
        salles=[{"nom": n, "capacite": c} for n, c in lignes],
        visites=visites,
        conteneur=socket.gethostname(),
    )


@app.get("/sante")
def sante():
    return jsonify(statut="ok")
