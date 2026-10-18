# rdv — petite application d'invitation (front + API + base PostgreSQL)

La personne invitée ouvre `http://<serveur>:<port-front>/?to=Prénom`, répond **Oui / Non** (le bouton « Non » joue quelques fois à cache-cache, puis laisse répondre),
choisit une idée de sortie et laisse un mot. L'expéditeur consulte les réponses sur `http://<serveur>:<port-front>/#admin` avec son **jeton administrateur**.

```
rdv/
├─ back/    API FastAPI : POST /api/answers (public), GET /api/answers (jeton), GET /health
│  ├─ main.py  limiter.py  init_db.py   (init_db = commande de release : crée la table)
│  ├─ requirements.in   dépendances directes ; requirements.txt = versions figées (généré)
│  └─ Dockerfile  .dockerignore
├─ front/   Vite (JavaScript natif) — AUCUN Dockerfile : la plateforme fournit le modèle « node-static »
│  ├─ index.html  src/main.js  src/style.css  package.json  (package-lock.json = généré)
└─ make-locks.sh   génère requirements.txt et package-lock.json via Docker
```

## Conformité à la norme de la plateforme
| Règle | Dans ce projet |
|---|---|
| D1 Dockerfile dans le dossier du service | `back/Dockerfile` ; le front utilise le modèle `node-static` |
| D2 utilisateur non-root | `USER 10001` |
| D3 image de base versionnée | `python:3.12-slim` |
| D5 aucun secret dans le code | `ADMIN_TOKEN` et le mot de passe de base viennent des credentials Jenkins |
| D6 pas de `COPY . .` + `.dockerignore` | copies explicites ; `.dockerignore` dans `back/` et `front/` |
| D9 dépendances verrouillées | `make-locks.sh` → `requirements.txt` + `package-lock.json` (à committer) |
| D10/D11 sans état, config par variables | données en PostgreSQL ; `DATABASE_URL`, `ADMIN_TOKEN`, `CORS_ALLOW_ORIGIN` |
| D12 santé | `GET /health` (vérifie aussi la base) |

## Sécurité de l'application
Validation stricte des entrées (types, longueurs, valeurs autorisées) ; requêtes SQL paramétrées ; affichage par `textContent` (pas d'injection HTML) ; en-têtes de sécurité sur l'API ;
documentation interactive désactivée ; comparaison du jeton en temps constant ; limitation de débit (anti-spam et anti-force-brute) ; CORS restreint à l'origine du front ;
aucune donnée personnelle collectée au-delà de la réponse (pas d'adresse IP, pas de cookie). Le jeton administrateur n'est jamais stocké par le navigateur.

## Limite connue
La limitation de débit est globale et en mémoire (1 seul processus) : suffisante pour cet usage, pas pour un service à forte audience.
