# TP Docker Compose — Zayd Kassimi

Docker Compose décrit toute une application multi-conteneurs dans un seul
fichier YAML, `compose.yaml`, versionné avec le code. Une commande suffit
ensuite pour tout construire, démarrer, observer ou arrêter.

## Structure du dépôt

```text
ex1/            Premier fichier compose.yaml (un service nginx)
ex2/            Site servi depuis un dossier local (volume)
ex3/            PostgreSQL + Adminer, volume nommé, fichier .env
ex6/            API Python (compteur de visites) + Redis + reverse proxy
roombook/       Synthèse : API de réservation de salles (exercice 10)
```

Il n'y a pas d'exercice 9 dans le TP : les exercices sont numérotés 1 à 8, puis 10.

## Exercice 1 — Premier fichier compose.yaml

Un seul service `web` (nginx:alpine), port `8080:80`.

```bash
cd ex1
docker compose up -d
docker compose ps
docker compose logs web
# Ouvrir http://localhost:8080 : la page d'accueil de nginx s'affiche.
docker compose down
```

Résultat attendu : le réseau `ex1_default` est créé, le conteneur `ex1-web-1`
démarre, puis `docker compose down` supprime le conteneur et le réseau.

## Exercice 2 — Piloter le cycle de vie

Le service `web` sert le dossier local `site/` (monté en lecture seule dans
`/usr/share/nginx/html`). `site/index.html` contient un simple titre.

```bash
cd ex2
docker compose config    # vérifie le fichier et affiche la configuration finale
docker compose up -d
docker compose ps
docker compose logs -f web
docker compose exec web sh
docker compose top
docker compose stop
docker compose start
docker compose restart web
docker compose down
```

Questions à vérifier :

1. Le site étant démarré, modifiez `site/index.html` et rafraîchissez la page :
   la modification est visible sans redémarrage (le volume est monté en direct).
2. Changez le port publié en `8081:80` puis relancez `docker compose up -d` :
   le conteneur est recréé.
3. Relancez `docker compose up -d` sans rien modifier : rien n'est recréé.

## Exercice 3 — Deux services qui communiquent

PostgreSQL (`db`, image postgres:16) et Adminer (port 8080). Adminer joint la
base par son nom de service `db`, sur le réseau créé par Compose.

```bash
cd ex3
docker compose up -d
# Ouvrir http://localhost:8080, système PostgreSQL, serveur db,
# utilisateur etudiant, mot de passe ChangeMoi2026, base salles.
docker compose exec db psql -U etudiant -d salles -c "SELECT * FROM salles;"
```

Dans Adminer, créer la table et ses lignes :

```sql
CREATE TABLE salles (nom TEXT PRIMARY KEY, capacite INT NOT NULL);
INSERT INTO salles VALUES ('Amphi A', 200), ('Salle 12', 40);
SELECT * FROM salles;
```

## Exercice 4 — Persister les données avec un volume

Sans volume, `docker compose down` puis `up -d` fait disparaître la table
(`ERROR: relation "salles" does not exist`). La version 2 du fichier ajoute
donc un volume nommé `pgdata` monté dans `/var/lib/postgresql/data`, avec sa
section `volumes:` en fin de fichier.

```bash
docker compose down
docker compose up -d
docker compose exec db psql -U etudiant -d salles -c "SELECT * FROM salles;"
# Les données sont toujours là.
docker volume ls   # repérer le nom réel du volume
docker compose down -v   # attention : supprime aussi les volumes, donc les données
```

## Exercice 5 — Variables d'environnement et fichier .env

Le mot de passe ne doit pas rester écrit en clair dans `compose.yaml`, qui
sera poussé sur Git. La version 3 (celle de ce dépôt) remplace les valeurs en
dur par des références `${POSTGRES_USER}`, `${POSTGRES_PASSWORD}`,
`${POSTGRES_DB}` et `"${ADMINER_PORT:-8080}:8080"`, lues dans le fichier
`.env` placé à côté de `compose.yaml`. Le `.env` n'est jamais versionné
(voir `.gitignore`) ; c'est `.env.example` qui est versionné.

```bash
cd ex3
docker compose config   # les variables sont remplacées par leurs valeurs
```

Si la ligne `ADMINER_PORT` est supprimée du `.env`, la valeur par défaut
`8080` est utilisée grâce à la syntaxe `${ADMINER_PORT:-8080}`. Après un
changement de mot de passe, faire `docker compose down -v` puis `up -d` pour
que PostgreSQL réinitialise la base avec le nouveau mot de passe.

Évolution du fichier `ex3/compose.yaml` :

| Version | Changement |
| ------- | ---------- |
| v1 (ex. 3) | `db` + `adminer`, identifiants écrits en dur |
| v2 (ex. 4) | Volume nommé `pgdata` : les données survivent à `down` |
| v3 (ex. 5) | Variables `${...}` et `.env`, port Adminer avec valeur par défaut |

## Exercice 6 — Construire ses images depuis Compose

Une API Python (Flask) qui incrémente un compteur stocké dans Redis à chaque
appel, construite depuis son propre Dockerfile.

```bash
cd ex6
docker compose build
docker compose up -d
curl http://localhost:5000
# {"conteneur":"...","message":"Bonjour depuis Compose","visites":1}
curl http://localhost:5000
# {"conteneur":"...","message":"Bonjour depuis Compose","visites":2}
docker images compteur-api
```

Questions à vérifier :

1. Modifiez le message dans `api/app.py`, puis lancez `docker compose up -d` :
   le message n'a pas changé, l'image n'est pas reconstruite automatiquement.
2. Lancez `docker compose up -d --build` : les étapes CACHED de la
   construction apparaissent.
3. Faites `docker compose down`, puis `up -d` : le compteur repart de zéro,
   car Redis n'a pas encore de volume persistant (c'est l'exercice 7 qui
   l'ajoute).

## Exercice 7 — Ordre de démarrage, santé et redémarrage

`depends_on` sous sa forme simple attend seulement que le conteneur soit
démarré, pas que l'application soit prête. La version 2 de `ex6/compose.yaml`
déclare donc un `healthcheck` sur chaque service et attend
`condition: service_healthy` :

- `cache` : `redis-cli ping`, toutes les 5 s.
- `api` : appel HTTP de `/sante` avec Python, toutes les 10 s.
- `restart: unless-stopped` sur `api` : le service redémarre automatiquement
  s'il s'arrête (par exemple après `docker compose exec api kill 1`).

| Valeur de `restart` | Comportement |
| ------------------- | ------------ |
| `no` | Par défaut : jamais de redémarrage automatique |
| `on-failure` | Redémarre seulement si le conteneur s'arrête avec un code d'erreur |
| `unless-stopped` | Redémarre toujours, sauf s'il a été arrêté volontairement |
| `always` | Redémarre toujours, même après un arrêt volontaire, au redémarrage du démon |

## Exercice 8 — Réseaux isolés et reverse proxy

La version 3 de `ex6/compose.yaml` (celle de ce dépôt) ajoute un service
`proxy` (nginx:alpine) et deux réseaux :

- `frontend` : proxy et api.
- `backend` : api et cache.

Le proxy reçoit les requêtes sur le port 8000 et les transmet à l'API
(`proxy_pass http://api:5000;`). La section `ports` est retirée de `api` :
seul le proxy publie un port.

```bash
cd ex6
docker compose up -d
curl http://localhost:8000          # passe par le proxy, compteur incrémenté
curl http://localhost:5000          # échoue : l'API n'est plus publiée
docker compose exec proxy wget -qO- http://api:5000/sante
# {"statut":"ok"} : le proxy joint l'API…
docker compose exec proxy ping -c 1 cache
# ping: bad address 'cache' : … mais pas Redis (réseaux isolés)
docker network ls
```

Évolution du fichier `ex6/compose.yaml` :

| Version | Changement |
| ------- | ---------- |
| v1 (ex. 6) | `api` (build) + `cache` (redis), port 5000 publié |
| v2 (ex. 7) | Healthchecks, `depends_on` avec `service_healthy`, `restart: unless-stopped`, volume `redisdata`, image `compteur-api:1.1` |
| v3 (ex. 8) | Service `proxy`, réseaux `frontend` et `backend`, port 5000 de l'API retiré |

## Exercice 10 — Synthèse : le projet RoomBook

Le dossier `roombook/` met en conteneurs, de bout en bout, l'API de
réservation de salles RoomBook : Dockerfile soigné, Compose avec réseaux,
volumes, santé et profils, configuration externalisée, versionnement Git et
publication sur Docker Hub. Voir `roombook/README.md` pour le détail.

Architecture : proxy (nginx, port 8000) → api (Flask, image
`${DOCKERHUB_USER}/roombook-api:1.0`) → db (postgres:16, initialisée par
`db/init.sql`) et cache (redis:7-alpine). Un service `adminer` (profil
`outils`, port 8080) permet d'inspecter la base.

Lancer le projet en trois commandes :

```bash
cd roombook
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/salles
```

### Recette : les tests à réussir

| Test | Commande ou action | Résultat attendu |
| ---- | ------------------ | ---------------- |
| Démarrage | `docker compose up -d --build` | Les quatre services passent à « healthy » |
| Fonctionnement | `curl http://localhost:8000/salles` | La liste des trois salles et un compteur de visites |
| Isolation | `docker compose exec proxy ping -c 1 db` | `bad address 'db'` |
| Ports | `curl http://localhost:5000/salles` | Échec : l'API n'est pas publiée |
| Persistance | `down`, puis `up -d`, puis appel à `/salles` | Salles et compteur conservés |
| Mise à l'échelle | `up -d --scale api=3`, restart proxy, plusieurs appels | Le champ `conteneur` varie ; le compteur est partagé |
| Profil | `docker compose --profile outils up -d` | Adminer accessible sur le port 8080 |
| Partage | Sur la machine du binôme : cloner le dépôt, créer le `.env`, `docker compose up -d` | L'application fonctionne sans aucune autre manipulation |

## Commandes Compose — aide-mémoire

| Commande | Rôle |
| -------- | ---- |
| `docker compose up -d [--build]` | Créer et démarrer (en reconstruisant les images) |
| `docker compose down [-v]` | Tout supprimer (volumes compris avec `-v`) |
| `docker compose ps` | État des services |
| `docker compose logs -f [service]` | Suivre les journaux |
| `docker compose exec service sh` | Shell dans un service |
| `docker compose run --rm service commande` | Conteneur ponctuel d'un service |
| `docker compose build` | Construire les images |
| `docker compose pull \| push` | Télécharger ou publier les images |
| `docker compose stop \| start \| restart` | Gérer l'exécution |
| `docker compose config` | Valider et afficher la configuration finale |
| `docker compose up -d --scale api=3` | Plusieurs copies d'un service |
| `docker compose --profile outils up -d` | Activer un profil |
| `docker compose -f autre.yaml up -d` | Utiliser un autre fichier |

## Erreurs fréquentes

| Symptôme | Cause probable |
| -------- | -------------- |
| `yaml: line N: did not find expected key` | Indentation incorrecte ou tabulation dans le fichier YAML |
| `the attribute version is obsolete` | Clé `version:` en tête de fichier : la supprimer |
| `Bind for 0.0.0.0:8080 failed: port is already allocated` | Le port est utilisé par un autre conteneur ou projet |
| `could not translate host name "db"` | Les deux services ne partagent aucun réseau, ou `db` n'est pas démarré |
| `Connection refused` au démarrage de l'API | La dépendance n'est pas prête : ajouter un healthcheck et `condition: service_healthy` |
| `password authentication failed for user` | Mot de passe changé alors que la base était déjà initialisée : `down -v`, puis `up` |
| Mes modifications de code ne sont pas prises en compte | Image non reconstruite : `docker compose up -d --build` |
| `variable is not set. Defaulting to a blank string` | Variable absente du `.env` ou fichier `.env` mal placé |

## Auteur

Zayd Kassimi
