# RoomBook — API de réservation de salles

Application Flask conteneurisée avec Docker et Docker Compose :
un reverse proxy nginx, une API Python, une base PostgreSQL et un cache Redis.

## Architecture

| Service | Image | Rôle |
| ------- | ----- | ---- |
| proxy | nginx:alpine | Reverse proxy, seul port publié : 8000 |
| api | `${DOCKERHUB_USER}/roombook-api:1.0` (construite depuis `./api`) | API Flask (gunicorn), port interne 5000 |
| db | postgres:16 | Base de données, initialisée par `db/init.sql` |
| cache | redis:7-alpine | Compteur de visites, persistance activée |
| adminer | adminer | Interface web de la base, profil `outils`, port 8080 |

Réseaux : `frontend` (proxy, api) et `backend` (api, db, cache, adminer).
Volumes : `pgdata` (données PostgreSQL) et `redisdata` (données Redis).

## Lancer le projet en trois commandes

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/salles
```

La première commande crée le fichier `.env` (jamais versionné) : remplace
`<ton-identifiant-dockerhub>` par ton identifiant Docker Hub et choisis un mot
de passe. La deuxième construit l'image de l'API et démarre les quatre
services. La troisième affiche la liste des trois salles et le compteur de
visites.

## Autres commandes utiles

```bash
docker compose ps                       # état des services
docker compose logs -f api              # journaux de l'API
docker compose --profile outils up -d   # démarrer aussi Adminer (port 8080)
docker compose down                     # tout arrêter (les volumes restent)
docker compose down -v                  # tout arrêter et effacer les données
docker compose push api                 # publier l'image de l'API sur Docker Hub
```

## API

- `GET /salles` : liste des salles (nom, capacité), nombre de visites, nom du conteneur.
- `GET /sante` : `{"statut": "ok"}`.

## Auteur

Zayd Kassimi
