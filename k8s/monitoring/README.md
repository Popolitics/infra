# Supervision Kubernetes

L'application Argo CD `monitoring` installe Prometheus, Grafana,
Alertmanager, Prometheus Operator et les exporters Kubernetes du chart
`kube-prometheus-stack`. Les services restent internes au cluster.

## Preparation

- Verifier que le cluster utilise Kubernetes 1.25 ou plus, qu'il dispose des
  ressources CPU/memoire necessaires et d'une StorageClass par defaut.
- Prevoir trois volumes : 10 Gio pour Prometheus, 2 Gio pour Grafana et 1 Gio
  pour Alertmanager. Les volumes locaux ne protegent pas contre la perte du
  serveur. Les annotations ne remplacent pas une sauvegarde.
- Creer le namespace et le Secret Grafana avant le deploiement, depuis un
  poste ayant acces au cluster. Les deux fichiers doivent contenir les
  identifiants choisis, sans retour a la ligne, et rester hors du depot :

```bash
kubectl create namespace monitoring
kubectl -n monitoring create secret generic grafana-admin \
  --from-file=admin-user=/chemin/securise/admin-user \
  --from-file=admin-password=/chemin/securise/admin-password
```

Ne pas committer ni partager ces fichiers. La synchronisation du Secret depuis
Vault n'est pas encore configuree. Une fois les identifiants initialises dans
la base persistante Grafana, modifier uniquement ce Secret ne change pas
automatiquement le mot de passe Grafana.

Apres publication du manifeste dans `main`, l'application racine Argo CD
installe la stack. Le chart installe aussi des CRD au niveau du cluster ;
verifier les changements des CRD avant les mises a jour du chart.

```bash
kubectl -n monitoring get pods,pvc
```

## Acceder a Grafana

Depuis un poste autorise ayant acces au cluster :

```bash
kubectl -n monitoring port-forward service/monitoring-grafana 3000:80
```

Ouvrir `http://127.0.0.1:3000` et utiliser les identifiants crees ci-dessus.
Ne pas exposer l'interface publiquement sans HTTPS et controle d'acces adapte.
La source Prometheus et les tableaux de bord du chart sont provisionnes.

## Metriques et alertes

Prometheus conserve les metriques jusqu'a sept jours, sous reserve de la limite
de 7 Go des blocs de donnees et de l'espace disque disponible. Les fichiers
temporaires et le journal utilisent aussi du disque : surveiller l'espace
libre du volume et du serveur.

Les regles d'alerte du chart sont installees et Alertmanager les recoit.
**Aucune notification externe n'est configuree** : le recepteur par defaut
ne transmet pas les alertes. Definir ulterieurement une destination et stocker
ses identifiants hors de Git, puis tester la reception.

Les sondes et cibles disponibles dependent de l'installation k3s. Verifier
les cibles Prometheus et adapter les regles qui ne correspondent pas au
cluster. Cette stack ne centralise pas les logs.
