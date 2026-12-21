# TP7 — Kubernetes et API churn

## Préparation

Depuis le terminal PowerShell de VS Code, dans TP1, démarrer Docker Desktop et vérifier `docker info`, `kubectl version --client` et `minikube version`. Installer Minikube au besoin avec `winget install -e --id Kubernetes.minikube`, puis rouvrir le terminal.

```powershell
git status
git branch
docker build -t churn-api:1.0 .
minikube start --driver=docker --cpus=2 --memory=2200
kubectl get nodes
kubectl get pods -n kube-system
minikube image load churn-api:1.0
kubectl apply -f k8s/namespace.yaml
```

## Pod de démonstration

```powershell
kubectl apply -f k8s/demo/pod.yaml
kubectl get pods -n churn
kubectl logs -n churn churn-pod
kubectl describe pod -n churn churn-pod
kubectl port-forward -n churn pod/churn-pod 8000:8000
```

Dans un second terminal, ouvrir http://localhost:8000/health. Arrêter le transfert avec Ctrl+C, puis supprimer le Pod de démonstration.

```powershell
kubectl delete -f k8s/demo/pod.yaml
kubectl get pods -n churn
```

## Déploiement et accès

Le manifeste final utilise 2.0. Pour suivre la mise à jour du TP, passer temporairement son image à churn-api:1.0 avant le premier déploiement. Charger ensuite 2.0 comme indiqué plus bas.

```powershell
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
kubectl rollout status -n churn deployment/churn-api
kubectl get deployment,replicaset,pods -n churn
kubectl exec -n churn deploy/churn-api -- printenv MODEL_URI
kubectl apply -f k8s/service.yaml
kubectl get service,endpointslices -n churn
minikube service churn-api -n churn --url
```

Garder le terminal du tunnel ouvert. Dans un second terminal, remplacer le port par celui affiché.

```powershell
python client_k8s.py http://127.0.0.1:53712
kubectl logs -n churn -l app=churn-api --prefix --tail=-1 | Select-String "POST /predict"
```

La répartition dépend des connexions et du réseau. Vérifier les journaux de chaque Pod.

## Mise à jour et retour arrière

```powershell
docker tag churn-api:1.0 churn-api:2.0
minikube image load churn-api:2.0
```

Modifier l’image dans k8s/deployment.yaml en churn-api:2.0, puis appliquer et suivre.

```powershell
kubectl apply -f k8s/deployment.yaml
kubectl rollout status -n churn deployment/churn-api
kubectl rollout history -n churn deployment/churn-api
kubectl set image -n churn deployment/churn-api api=churn-api:9.9
kubectl rollout status -n churn deployment/churn-api --timeout=30s
kubectl get pods -n churn
kubectl rollout undo -n churn deployment/churn-api
kubectl rollout status -n churn deployment/churn-api
```

Le délai d’attente de la version 9.9 est attendu. Vérifier que le fichier contient toujours 2.0 après le retour arrière. La version 2.0 est ici une nouvelle étiquette de la même image.

## Échelle et pannes de démonstration

```powershell
kubectl scale -n churn deployment/churn-api --replicas=4
kubectl get pods -n churn
```

Supprimer un seul Pod du Deployment avec son nom affiché, puis observer son remplacement. Réappliquer deployment.yaml pour revenir à deux réplicas.

Pour simuler une configuration incorrecte, remplacer temporairement MODEL_URI par un chemin inexistant dans configmap.yaml, appliquer ce fichier et lancer `kubectl rollout restart -n churn deployment/churn-api`. Observer les Pods et leurs logs. Restaurer MODEL_URI à model, appliquer et relancer le Deployment.

Pour simuler une sonde incorrecte, remplacer temporairement le chemin de readinessProbe par /sante dans deployment.yaml. Appliquer et consulter `kubectl describe pod -n churn -l app=churn-api`. Restaurer /health et appliquer. Vérifier que le rollout aboutit avant de versionner.

## Réponses de compréhension

1. Un Pod exécute les conteneurs. Un Deployment maintient les réplicas et remplace les Pods supprimés.
2. Readiness contrôle la réception du trafic. Liveness entraîne un redémarrage après des échecs répétés.
3. Un Service fournit une adresse stable malgré les changements d’IP des Pods.
4. Le selector choisit les Pods selon leurs labels. Sans correspondance, le Service ne dispose d’aucun endpoint.
5. Les variables injectées sont lues au démarrage. Relancer le Deployment pour prendre en compte la modification.
6. maxUnavailable: 0 maintient les anciens Pods disponibles pendant la mise à jour. Une image introuvable bloque le remplacement.
7. Vérifier deployment.yaml après un rollback pour éviter de réappliquer une ancienne erreur.
8. Le manifeste fixe replicas à 2. Son application rétablit deux réplicas après un scale à 4.
9. Kubernetes apporte la gestion des réplicas, le remplacement automatique et les mises à jour progressives.
10. Les requests servent au placement. Les limits plafonnent les ressources. Un dépassement mémoire peut entraîner un arrêt OOMKilled.

## Fin du TP

Vérifier les résultats réels et le diff avant de commiter. Pour conserver 2.0, modifier et appliquer le manifeste comme indiqué plus haut. Versionner les fichiers du TP sur tp7-kubernetes, puis fusionner dans develop selon les consignes du cours. Ne pas ajouter de fichiers contenant des identifiants.

Après les essais, fermer le tunnel avec Ctrl+C. Si le namespace churn est réservé à ce TP, le supprimer avec `kubectl delete namespace churn`, puis arrêter Minikube avec `minikube stop`.


## Validation complémentaire

Les tests locaux se lancent avec `python -m pytest test_ci.py test_k8s.py -q` après installation de requirements-dev.txt. Ils vérifient l’API et la cohérence des manifestes.

Pour exécuter les essais Kubernetes depuis le terminal de VS Code, démarrer Docker Desktop, installer Minikube et vérifier que `docker info` répond. Puis lancer `python essais_tp7.py` depuis TP1. Le script crée un profil Minikube dédié tp7-churn, construit les images et exécute les étapes de déploiement, mise à jour, retour arrière, mise à l’échelle et pannes simulées. Il refuse de réutiliser un profil existant. La création du profil modifie le contexte kubectl courant. Les étiquettes Docker churn-api:1.0 et 2.0 sont utilisées par ces essais.

Le script laisse le profil disponible pour inspection. Pour l’arrêter après les essais, lancer `python essais_tp7.py --cleanup`. Cette commande conserve le profil et ses données. Le transfert local vers le Service utilise un seul Pod par session, ce qui limite la vérification de la répartition de charge. Pour cette partie, utiliser l’adresse de `minikube service churn-api -p tp7-churn -n churn --url` et consulter les journaux des Pods.

Le script d’essais a été vérifié syntaxiquement. Son exécution complète nécessite un moteur Docker accessible et reste à valider sur le poste.
