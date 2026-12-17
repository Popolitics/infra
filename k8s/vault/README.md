# Vault

L'application Argo CD `vault` installe un seul serveur Vault avec stockage
Raft persistant dans le namespace `vault`. Les secrets dev et prod pourront
etre stockes dans des moteurs KV distincts. Il n'y a pas de haute
disponibilite, ni de synchronisation automatique vers les applications.

## Avant le deploiement

- Prevoir une StorageClass par defaut et un volume de 10 Gio.
- Fournir un certificat serveur TLS, sa cle privee et le certificat de
  l'autorite de certification. Le certificat serveur doit contenir les SAN
  `vault.vault.svc`, `vault.vault.svc.cluster.local` et l'IP `127.0.0.1`.
  Les clients doivent faire confiance a cette autorite. Proteger la cle privee
  et ne jamais la committer.
- Creer le namespace et le Secret TLS depuis un poste disposant d'un acces
  administrateur au cluster, avec des fichiers situes hors du depot :

```bash
kubectl create namespace vault
kubectl -n vault create secret generic vault-tls \
  --from-file=tls.crt=/chemin/securise/tls.crt \
  --from-file=tls.key=/chemin/securise/tls.key \
  --from-file=ca.crt=/chemin/securise/ca.crt
```

Le pod ne demarre pas sans ce Secret. Renouveler le certificat avant son
expiration et redemarrer Vault de facon controlee si necessaire.
Apres publication du manifeste dans `main`, l'application racine Argo CD
deploie Vault automatiquement. Verifier que la version Kubernetes du cluster
est compatible avec la version du chart utilisee.

## Initialisation et acces

Surveiller le pod avec `kubectl -n vault get pods,pvc`. Un pod Vault non
initialise ou scelle reste non pret : c'est normal.

Initialiser une seule fois :

```bash
kubectl -n vault exec -it vault-0 -- vault operator init
```

Cette commande affiche les parts de cle de descellement et le token root.
Les conserver immediatement dans un coffre securise externe au cluster, sans
les partager ni les committer. Leur perte peut rendre les donnees
irrecuperables. Ne jamais reinitialiser une instance contenant des donnees.

Desceller en executant trois fois la commande suivante et en saisissant a
chaque fois une part differente dans l'invite interactive :

```bash
kubectl -n vault exec -it vault-0 -- vault operator unseal
```

Avec la configuration par defaut de Vault, trois parts sur cinq sont
necessaires. Repeter le descellement apres chaque redemarrage du pod. Vault
est accessible en interne par `https://vault.vault.svc:8200`. Pour acceder a
l'interface depuis un poste autorise :

```bash
kubectl -n vault port-forward pod/vault-0 8200:8200
```

Ouvrir `https://127.0.0.1:8200/ui/` avec un navigateur qui fait confiance a
l'autorite du certificat. Ne pas exposer l'interface publiquement sans
controle d'acces adapte.

## Separation dev / prod

Une fois Vault initialise et descelle, creer deux moteurs KV v2 avec un
compte administrateur :

```bash
kubectl -n vault exec -it vault-0 -- vault login
kubectl -n vault exec -it vault-0 -- vault secrets enable -path=dev kv-v2
kubectl -n vault exec -it vault-0 -- vault secrets enable -path=prod kv-v2
```

Definir ensuite des politiques et identites distinctes : les deux chemins ne
constituent pas a eux seuls une isolation d'acces. Ne pas utiliser le token
root dans les applications. External Secrets Operator et la rotation des
secrets ne sont pas configures par cette installation.

## Sauvegarde

Le PVC survit normalement a la suppression du pod, pas a la perte du disque
ou du serveur. Planifier des snapshots Raft, les conserver hors du serveur,
proteger les cles de descellement separement et tester une restauration. Ne
pas compter uniquement sur les annotations de retention du PVC.
