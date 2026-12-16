# TP Docker Compose : compte rendu final

**Auteur : Zayd Kassimi**
**Docker Hub : `zaydkassimi`**

Docker Compose décrit toute une application dans un seul fichier `compose.yaml` :
les services, les ports, les volumes, les réseaux et la configuration. Une
commande suffit ensuite pour tout construire, démarrer, observer ou arrêter.
C'est l'infrastructure as code : le fichier est versionné avec le projet et
donne le même résultat sur une autre machine.

Le TP contient les exercices 1 à 8, puis l'exercice 10. Il n'y a pas
d'exercice 9. Les captures ci-dessous sont les résultats réels obtenus sur
mon PC avec Docker Desktop.

## Structure du dépôt

```text
ex1/            Premier service nginx
ex2/            Site local monté en volume, cycle de vie
ex3/            PostgreSQL + Adminer, volume nommé, fichier .env (ex. 3, 4, 5)
ex6/            API Flask + Redis + reverse proxy (ex. 6, 7, 8)
roombook/       Exercice 10 : projet RoomBook complet
captures/       Captures des résultats importants
```

---

## Exercice 1 : premier fichier compose.yaml

**Fichier.** Un seul service `web`, image `nginx:alpine`, port `8080:80`
(le port 8080 de mon PC vers le port 80 du conteneur, toujours dans l'ordre
hôte:conteneur).

```yaml
services:
  web:
    image: nginx:alpine
    ports:
      - "8080:80"
```

**Commandes et réponses.**

```bash
cd ex1
docker compose up -d     # crée le réseau ex1_default et démarre ex1-web-1
docker compose ps        # état du service
docker compose logs web  # journaux nginx
docker compose down      # supprime le conteneur et le réseau
```

**Résultat en direct :** l'image est téléchargée, le réseau `ex1_default`
est créé, `ex1-web-1` est Up avec `0.0.0.0:8080->80/tcp`.

![Exercice 1 : conteneur ex1-web-1 Up sur le port 8080](captures/ex1-terminal.png)

Sur http://localhost:8080, la page d'accueil nginx s'affiche. Le service
marche donc de bout en bout, pas seulement dans le terminal.

![Exercice 1 : page Welcome to nginx sur localhost:8080](captures/ex1-nginx.png)

---

## Exercice 2 : piloter le cycle de vie

**Site local.** Le dossier `site/` est monté en lecture seule (`:ro`) dans
`/usr/share/nginx/html`. Nginx sert donc mon fichier `index.html`, pas sa
page par défaut.

```yaml
services:
  web:
    image: nginx:alpine
    ports:
      - "8080:80"
    volumes:
      - ./site:/usr/share/nginx/html:ro
```

**Rôle de chaque commande.**

| Commande | Réponse |
| --- | --- |
| `docker compose config` | Vérifie le YAML et affiche la configuration finale normalisée |
| `docker compose pull` | Télécharge les images des services |
| `docker compose up -d` | Crée et démarre les services en arrière-plan |
| `docker compose ps` | État des services du projet |
| `docker compose logs -f web` | Suit les journaux en continu, Ctrl+C pour quitter |
| `docker compose exec web sh` | Ouvre un shell dans le conteneur déjà démarré |
| `docker compose top` | Processus de chaque service |
| `docker compose stop` | Arrête les conteneurs sans les supprimer |
| `docker compose start` | Redémarre les conteneurs arrêtés |
| `docker compose restart web` | Redémarre un seul service |
| `docker compose down` | Arrête et supprime conteneurs et réseau, pas les volumes nommés |

**Questions.**

1. **Modifier `site/index.html` pendant que le site tourne ?** Oui, la
   modification est visible après un simple rafraîchissement, sans
   redémarrage. Le dossier de l'hôte est monté en direct dans le conteneur,
   le fichier n'est pas copié dans l'image.
2. **Changer le port en `8081:80`, puis `docker compose up -d` ?** Compose
   voit que la configuration a changé et recrée le conteneur avec le nouveau
   port. Pas besoin de `down` avant.
3. **Relancer `docker compose up -d` sans rien modifier ?** Rien n'est
   recréé, la sortie indique que le conteneur tourne déjà. Compose est
   déclaratif : il compare l'état voulu et l'état réel.

**Résultat en direct :** `ex2-web-1` Up sur 8080, et la page affiche mon
titre « Bonjour depuis Docker Compose ».

![Exercice 2 : conteneur ex2-web-1 Up](captures/ex2-terminal.png)

![Exercice 2 : Bonjour depuis Docker Compose](captures/ex2-site.png)

---

## Exercice 3 : deux services qui communiquent

**Principe.** Deux services, `db` (postgres:16) et `adminer`. Compose crée un
réseau pour le projet et chaque nom de service devient un nom DNS : Adminer
joint la base avec le serveur `db`, sans adresse IP. Seul Adminer publie un
port, le 8080. PostgreSQL n'est pas exposé sur mon PC.

**Connexion dans Adminer :** système PostgreSQL, serveur `db`, utilisateur
et base définis dans le `.env` (utilisateur `etudiant`, base `salles`), mot
de passe lu dans le `.env`, jamais écrit dans le dépôt.

**SQL exécuté.**

```sql
CREATE TABLE salles (nom TEXT PRIMARY KEY, capacite INT NOT NULL);
INSERT INTO salles VALUES ('Amphi A', 200), ('Salle 12', 40);
SELECT * FROM salles;
```

**Vérification sans Adminer**, directement dans le conteneur de la base :

```bash
docker compose exec db psql -U etudiant -d salles -c "SELECT * FROM salles;"
```

**Résultat en direct :** `ex3-db-1` et `ex3-adminer-1` Up, réseau
`ex3_default` et volume `ex3_pgdata` créés.

![Exercice 3 : PostgreSQL et Adminer Up, volume ex3_pgdata](captures/ex3-services.png)

La requête SQL crée la table, insère 2 lignes et le `SELECT` affiche
Amphi A (200) et Salle 12 (40).

![Exercice 3 : table salles dans Adminer, 2 lignes](captures/ex3-adminer-sql.png)

---

## Exercice 4 : persister les données avec un volume

**Sans volume :** les données vivent dans le conteneur. Après
`docker compose down`, puis `up -d`, la table a disparu et PostgreSQL répond
`ERROR: relation "salles" does not exist`. Un conteneur est éphémère.

**Avec volume nommé :** `pgdata:/var/lib/postgresql/data`, plus la section
`volumes:` en fin de fichier. Les données vivent dans le volume, en dehors
du conteneur.

**Réponses.**

1. Après `down` puis `up -d`, les données sont toujours là : le nouveau
   conteneur remonte le même volume.
2. `docker volume ls` montre le nom réel du volume : Compose le préfixe par
   le nom du projet, ici `ex3_pgdata`.
3. `docker compose down -v` supprime aussi les volumes du projet, donc les
   données. Après un nouvel `up -d`, la base est vide. Sur un projet réel,
   c'est l'équivalent d'effacer la base, donc pas de `-v` par habitude.

**Résultat en direct :** conteneurs et réseau supprimés par `down`, recréés
par `up -d`, et le `SELECT` en ligne de commande retrouve les 2 lignes.

![Exercice 4 : les 2 lignes sont toujours là après down et up sans -v](captures/ex4-persistance.png)

---

## Exercice 5 : variables d'environnement et fichier .env

**Principe.** Aucune valeur sensible dans `compose.yaml`, qui est poussé sur
Git. Le fichier utilise `${POSTGRES_USER}`, `${POSTGRES_PASSWORD}`,
`${POSTGRES_DB}` et `"${ADMINER_PORT:-8080}:8080"`. Compose lit
automatiquement le `.env` placé à côté de `compose.yaml`.

**Réponses.**

1. `docker compose config` affiche la configuration finale avec les variables
   remplacées par leurs valeurs. C'est le bon contrôle avant de démarrer.
2. **Si la ligne `ADMINER_PORT` est supprimée du `.env` ?** La valeur `8080`
   est utilisée, grâce à la syntaxe `${ADMINER_PORT:-8080}` : la partie
   après `:-` est la valeur par défaut.
3. `.gitignore` contient `.env`, donc le vrai fichier n'est jamais versionné.
   `.env.example` reprend les noms des variables avec des valeurs factices de
   démonstration : c'est lui que l'on versionne, pour que la personne qui
   clone sache quoi remplir.
4. Après un changement de mot de passe, il faut `docker compose down -v`
   puis `up -d` : PostgreSQL n'initialise l'utilisateur et le mot de passe
   qu'à la première création du volume. Sans supprimer le volume, l'ancien
   mot de passe reste actif et la connexion échoue.

Évolution du fichier `ex3/compose.yaml` : v1 identifiants en dur, v2 volume
`pgdata`, v3 variables `${...}` et `.env`. La version du dépôt est la v3.

---

## Exercice 6 : construire ses images depuis Compose

**Application.** Une API Flask dans `ex6/api/` : `GET /` incrémente un
compteur dans Redis (`cache.incr("visites")`) et répond le message, le
nombre de visites et le nom du conteneur. `GET /sante` répond
`{"statut":"ok"}`. Le Dockerfile part de `python:3.12-slim`, installe les
dépendances avant de copier le code, sans cache pip, tourne en utilisateur
non root et démarre gunicorn sur 0.0.0.0:5000.

**Compose.** `build: ./api` construit l'image, `image:` la nomme
(`compteur-api:1.0` en v1, `compteur-api:1.1` ensuite),
`REDIS_HOST: cache` donne à l'API le nom DNS de Redis, `depends_on` déclare
la dépendance. `docker compose build` construit, `up -d` démarre,
`docker images compteur-api` montre l'image construite.

**Questions de la partie 6.3.**

1. **Modifier le message dans `app.py`, puis `docker compose up -d` ?** Le
   message ne change pas. L'image existe déjà, Compose ne la reconstruit pas
   tout seul : le conteneur tourne avec l'ancien code figé dans l'image.
2. **`docker compose up -d --build` ?** L'image est reconstruite et le nouveau
   message apparaît. Les étapes avant la copie du code sont `CACHED`, surtout
   l'installation des dépendances, parce que `requirements.txt` n'a pas
   changé. C'est pour ça qu'on copie les dépendances avant le code.
3. **`down`, puis `up -d`, le compteur repart-il de zéro ?** Dans la version 1,
   oui : Redis n'a pas de volume, ses données disparaissent avec le
   conteneur. L'exercice 7 corrige ça avec le volume `redisdata` et
   `--appendonly yes`.

Le résultat en direct de la version finale (API, Redis, proxy) est dans
l'exercice 8 : le compteur passe de 1 à 2 entre deux appels.

---

## Exercice 7 : ordre de démarrage, santé et redémarrage

**Problème.** `depends_on` simple attend seulement que le conteneur soit
démarré, pas que l'application soit prête. Une base ou un cache met quelques
secondes à s'initialiser, et l'API qui démarre trop tôt échoue.

**Solution dans le fichier.**

- `cache` : healthcheck `redis-cli ping` toutes les 5 s, volume `redisdata`,
  `redis-server --appendonly yes` pour écrire les données sur le disque.
- `api` : healthcheck qui appelle `http://localhost:5000/sante` avec Python
  toutes les 10 s, `depends_on: cache: condition: service_healthy`,
  `restart: unless-stopped`.

**Réponses.**

1. À l'`up -d --build`, `cache` passe à Healthy avant que `api` ne démarre.
2. `docker compose ps` affiche `(healthy)` pour les deux services.
3. **`docker compose exec api kill 1` ?** Le processus principal de l'API
   s'arrête, puis Docker redémarre le conteneur tout seul grâce à
   `restart: unless-stopped`. Dans `docker compose ps`, on voit le conteneur
   repartir, avec un temps de fonctionnement qui repart de zéro, puis repasser
   healthy. Le compteur, lui, reste dans Redis.

| Valeur de `restart` | Comportement |
| --- | --- |
| `no` | Par défaut : jamais de redémarrage automatique |
| `on-failure` | Redémarre seulement si le conteneur s'arrête avec un code d'erreur |
| `unless-stopped` | Redémarre toujours, sauf s'il a été arrêté volontairement |
| `always` | Redémarre toujours, même après un arrêt volontaire, au redémarrage du démon |

---

## Exercice 8 : réseaux isolés et reverse proxy

**Architecture finale de `ex6`.** Un service `proxy` (nginx:alpine) reçoit les
requêtes sur le port 8000 et les transmet à l'API avec
`proxy_pass http://api:5000;`. La section `ports` est retirée de `api` : seul
le proxy publie un port. Deux réseaux : `frontend` (proxy, api) et `backend`
(api, cache). L'API est le seul pont entre les deux.

**Vérifications et réponses.**

```bash
curl http://localhost:8000     # marche, passe par le proxy, compteur incrémenté
curl http://localhost:5000     # échoue : l'API n'est plus publiée sur l'hôte
docker compose exec proxy wget -qO- http://api:5000/sante   # {"statut":"ok"}
docker compose exec proxy ping -c 1 cache                   # bad address 'cache'
docker network ls              # ex6_frontend et ex6_backend
```

Le `bad address` n'est pas une erreur du projet, c'est le résultat voulu :
le proxy et Redis ne partagent aucun réseau, donc le nom `cache` n'existe même
pas pour le proxy. La partie données est privée.

**Résultat en direct :** image `compteur-api:1.1` construite, réseaux
`ex6_backend` et `ex6_frontend`, API et Redis healthy, proxy sur 8000, et le
compteur passe de 1 à 2.

![Exercices 6 à 8 : API et Redis healthy, proxy 8000, visites 1 puis 2](captures/ex6-8-api-redis-proxy.png)

![Exercice 8 : le proxy joint l'API, mais pas Redis](captures/ex8-isolation.png)

---

## Exercice 10 : synthèse, le projet RoomBook

RoomBook met tout le chapitre ensemble : Dockerfile, Compose, réseaux,
volumes, santé, profils, `.env`, Git et Docker Hub. Le détail du projet est
aussi dans `roombook/README.md`.

### Partie A : l'image de l'API

Le `roombook/api/Dockerfile` répond au cahier des charges point par point :

- `python:3.12-slim`, image officielle légère avec un tag précis, pas `latest` ;
- `requirements.txt` copié et installé avant le code, `pip install --no-cache-dir` ;
- utilisateur non root `appuser`, `EXPOSE 5000` ;
- labels auteur (`Zayd Kassimi`) et version (`1.0`) ;
- gunicorn en forme exec, `CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]`,
  donc gunicorn est le processus principal et reçoit bien les signaux ;
- `.dockerignore` : `__pycache__`, `*.pyc`, `.env`, `Dockerfile`.

Contrôle de qualité prévu par l'énoncé, sans rien installer sur le PC :

```bash
docker run --rm -i hadolint/hadolint < api/Dockerfile
```

### Partie B : l'orchestration

| Service | Image | Rôle |
| --- | --- | --- |
| proxy | nginx:alpine | Reverse proxy, seul port publié : 8000 |
| api | `zaydkassimi/roombook-api:1.0`, construite depuis `./api` | API Flask, port interne 5000 |
| db | postgres:16 | Base initialisée par `db/init.sql` |
| cache | redis:7-alpine | Compteur de visites, persistance activée |
| adminer | adminer | Profil `outils`, port 8080, réseau backend |

- Réseaux `frontend` (proxy, api) et `backend` (api, db, cache, adminer) ;
  seul le proxy publie un port dans le fonctionnement normal.
- Volumes nommés `pgdata` et `redisdata` ; `db/init.sql` monté en lecture
  seule dans `/docker-entrypoint-initdb.d/`, donc la table et les 3 salles
  sont créées à la première initialisation.
- Healthchecks sur `db` (`pg_isready`), `cache` (`redis-cli ping`) et `api`
  (appel de `/sante`) ; `depends_on` avec `condition: service_healthy` ;
  `restart: unless-stopped` sur api, db et cache.
- Aucune valeur sensible dans `compose.yaml` : identifiants PostgreSQL et
  `DOCKERHUB_USER` viennent du `.env`. L'image est nommée
  `${DOCKERHUB_USER}/roombook-api:1.0`, soit `zaydkassimi/roombook-api:1.0`
  avec mon compte.
- `adminer` est derrière le profil `outils` : il ne démarre pas par défaut,
  seulement quand on veut inspecter la base.

### Partie C : versionnement et partage

- Dépôt GitHub public, `.gitignore` qui exclut `.env`, `.env.example`
  versionné avec des valeurs factices, README avec le lancement en trois
  commandes.
- Image publiée sur Docker Hub avec mon vrai compte : `docker login`, puis
  `docker compose build` et `docker compose push api`.

Lancer le projet :

```bash
cd roombook
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/salles
```

### Recette : réponses test par test

| Test | Commande | Réponse |
| --- | --- | --- |
| Démarrage | `docker compose up -d --build` | db, cache et api passent healthy, puis le proxy démarre. Vérifié en direct ci-dessous |
| Fonctionnement | `curl http://localhost:8000/salles` | Les 3 salles et le compteur. Vérifié en direct ci-dessous |
| Isolation | `docker compose exec proxy ping -c 1 db` | `bad address 'db'` : le proxy est seulement sur `frontend`, la base seulement sur `backend` |
| Ports | `curl http://localhost:5000/salles` | Échec de connexion : `api` ne publie aucun port, tout passe par le proxy 8000 |
| Persistance | `down`, puis `up -d`, puis `/salles` | Salles et compteur conservés grâce à `pgdata` et `redisdata`, tant qu'on ne fait pas `down -v` |
| Mise à l'échelle | `up -d --scale api=3`, `restart proxy`, plusieurs appels | Le champ `conteneur` varie entre les 3 copies, le compteur reste partagé car il vit dans Redis, pas dans l'API. Le redémarrage du proxy lui fait relire les adresses de `api` |
| Profil | `docker compose --profile outils up -d` | Adminer démarre en plus, sur http://localhost:8080, serveur `db` |
| Partage | Cloner le dépôt, créer le `.env`, `docker compose up -d` | L'application fonctionne sans autre manipulation : tout est dans `compose.yaml`, le Dockerfile et `init.sql` |

**Résultat en direct :** image `zaydkassimi/roombook-api:1.0` construite,
API, PostgreSQL et Redis healthy, proxy sur 8000, et `/salles` répond
Amphi A (200), Labo Info 3 (30), Salle 12 (40), avec le compteur de visites.

![Exercice 10 : RoomBook en direct, services healthy et les 3 salles](captures/ex10-roombook.png)

**Publication en direct :** `docker compose push api` se termine par
`zaydkassimi/roombook-api:1.0 Pushed`. L'image est sur Docker Hub, sous mon
compte `zaydkassimi`.

![Exercice 10 : push de zaydkassimi/roombook-api:1.0 sur Docker Hub](captures/ex10-push-dockerhub.png)

---

## Aide-mémoire

| Commande | Rôle |
| --- | --- |
| `docker compose up -d [--build]` | Créer et démarrer, en reconstruisant les images avec `--build` |
| `docker compose down [-v]` | Tout supprimer, volumes compris avec `-v` |
| `docker compose ps` | État des services |
| `docker compose logs -f [service]` | Suivre les journaux |
| `docker compose exec service sh` | Shell dans un service démarré |
| `docker compose run --rm service commande` | Conteneur ponctuel d'un service |
| `docker compose build` / `pull` / `push` | Construire, télécharger, publier les images |
| `docker compose stop` / `start` / `restart` | Gérer l'exécution |
| `docker compose config` | Valider et afficher la configuration finale |
| `docker compose up -d --scale api=3` | Plusieurs copies d'un service |
| `docker compose --profile outils up -d` | Activer un profil |

## Erreurs fréquentes, en résumé

- `port is already allocated` : le port de l'hôte est déjà pris par un autre
  projet, arrêter l'autre stack ou changer le port.
- `could not translate host name "db"` : les services ne partagent pas de
  réseau, ou la base n'est pas démarrée.
- `Connection refused` au démarrage : la dépendance n'est pas prête, il faut
  un healthcheck et `condition: service_healthy`.
- `password authentication failed` : mot de passe changé alors que le volume
  existait déjà, `down -v` puis `up -d`.
- Code modifié sans effet : image non reconstruite, `up -d --build`.
- `variable is not set` : variable absente du `.env`, ou `.env` mal placé.

## Conclusion

Le TP est terminé : un service simple, le cycle de vie, deux services qui se
parlent par leur nom, les volumes, le `.env`, une image construite depuis
Compose, les healthchecks, les réseaux isolés avec reverse proxy, et
RoomBook complet, lancé en direct et publié sur Docker Hub sous
`zaydkassimi/roombook-api:1.0`.

Zayd Kassimi
