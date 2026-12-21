# État de validation du TP7

## Vérifications effectuées

- Quatre tests de l’API passent avec le modèle local.
- Quatre tests des manifestes passent. Ils vérifient le namespace, les sélecteurs, les ports, la configuration, les sondes et la stratégie de mise à jour.
- L’API démarrée localement répond à /health avec HTTP 200. Le client du TP a obtenu 20 réponses HTTP 200 sur /predict.
- La syntaxe du script essais_tp7.py est valide.

## Essais restant à exécuter

Docker a renvoyé un refus d’accès au moteur depuis l’environnement de travail. Minikube n’était pas disponible dans ce terminal. Les essais sur cluster, la répartition entre Pods, le rollback et les pannes restent à vérifier.

Les instructions figurent dans TP7.md. Le script essais_tp7.py permet de lancer les essais sur un profil dédié depuis le terminal de VS Code.
