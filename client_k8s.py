"""Envoie 20 prédictions au service Kubernetes."""
import argparse

import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="Adresse affichée par minikube service --url")
    args = parser.parse_args()
    customer = {
        "age": 35,
        "salaire": 2500,
        "abonnement": "Standard",
        "anciennete": 1,
        "consommation": 10,
    }
    for i in range(1, 21):
        response = requests.post(args.url.rstrip("/") + "/predict", json=customer, timeout=30)
        response.raise_for_status()
        print(i, response.status_code, response.json())


if __name__ == "__main__":
    main()
