# POPolitics — Infrastructure

Point d'entrée du projet. Ce repo regroupe tous les services via git submodules.

---

## Repos

| Repo | Rôle |
|---|---|
| [api](https://github.com/Popolitics/api) | Business logic, agrégation des services internes |
| [auth-service](https://github.com/Popolitics/auth-service) | JWT, gestion des utilisateurs et permissions |
| [data-service](https://github.com/Popolitics/data-service) | Exposition des datamarts AN, Sénat, Parlement européen |
| [ia-service](https://github.com/Popolitics/ia-service) | Résumés automatiques, classification et analyse politiques |
| [frontend](https://github.com/Popolitics/frontend) | Interface web Next.js (SSR/BFF) |
| [data](https://github.com/Popolitics/data) | Pipelines ETL, ingestion et transformation via Kestra |
| [documentation](https://github.com/Popolitics/documentation) | Documentation projet |

---

## Cloner le projet

```bash
git clone --recurse-submodules https://github.com/Popolitics/infra.git
```

---

## Mettre à jour les submodules

```bash
git submodule update --remote --merge
```

---

## Architecture

Voir [documentation/02-technologie/18-architecture.md](https://github.com/Popolitics/documentation/blob/main/02-technologie/18-architecture.md)

## Revenir a une version d'image

Dans GitHub, lancer **Actions > Rollback application > Run workflow** sur
`main`. Choisir `frontend`, `auth-service`, `ia-service` ou `kestra`,
l'environnement et un tag exact present sur GHCR. Confirmer explicitement
la production. Pour Kestra, le workflow modifie l'image `popolitics/data`,
pas l'image des taches Python.

Le workflow verifie que le tag est accessible sur GHCR, construit l'overlay
Kustomize puis commit et pousse le seul fichier modifie sur `main`. Argo CD
synchronise ensuite le changement. Un tag deja configure ne cree pas de
commit. En cas de push refuse ou de modification concurrente de `main`,
verifier les protections et relancer.

Le `GITHUB_TOKEN` du workflow doit avoir les droits d'ecriture sur ce depot
et de lecture sur les packages concernes ; pour des packages prives provenant
d'autres depots, autoriser explicitement ce depot dans les parametres d'acces
Actions de chaque package. Les protections de branche doivent egalement
autoriser ce push. Les tags sont a consulter dans GitHub Packages : le
formulaire ne les charge pas dynamiquement.

Pour selectionner automatiquement la version precedente, lancer **Actions >
Rollback version precedente**. L'action cherche dans l'historique de `main`
le dernier tag explicite different de celui actuellement declare, puis
applique les memes verifications et la meme confirmation pour la production.
Elle echoue si aucun tag precedent n'est trouve ou si l'image n'est plus
accessible sur GHCR. Un tag historique a pu ne jamais etre deploye ; un tag
modifiable peut aussi designer aujourd'hui une image differente.

Un retour d'image ne restaure pas les donnees ni les migrations de base. Une
CI applicative qui met a jour l'overlay peut ensuite remplacer le tag choisi.
