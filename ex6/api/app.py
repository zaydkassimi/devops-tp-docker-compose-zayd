import os
import socket

import redis
from flask import Flask, jsonify

app = Flask(__name__)
cache = redis.Redis(host=os.getenv("REDIS_HOST", "cache"), port=6379)


@app.get("/")
def accueil():
    visites = cache.incr("visites")
    return jsonify(
        message="Bonjour depuis Compose",
        visites=visites,
        conteneur=socket.gethostname(),
    )


@app.get("/sante")
def sante():
    return jsonify(statut="ok")
