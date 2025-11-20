# Importation de la bibliothèque requests pour effectuer des requêtes HTTP
import requests

# URL de base du backend à tester - à adapter selon votre configuration
BASE_URL = "http://localhost:3000"  # adapte selon ton backend


def test_ping():
    # Test de l'endpoint ping pour vérifier que le serveur répond
    r = requests.get(f"{BASE_URL}/ping")
    # Affichage du code de statut HTTP retourné
    print("GET /ping:", r.status_code)


def test_invalid_input():
    # Test avec des données invalides pour vérifier la gestion d'erreur
    # Envoie un nombre au lieu d'une chaîne de caractères
    r = requests.post(f"{BASE_URL}/message", json={"text": 123})
    # Affichage du code de statut (devrait être 400 pour une erreur de validation)
    print("POST /message invalid:", r.status_code)


# Point d'entrée du script - exécute les tests si le fichier est lancé directement
if __name__ == "__main__":
    print("Running basic endpoint smoke tests...\n")
    # Exécution des tests de base
    test_ping()
    test_invalid_input()
