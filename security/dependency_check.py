# Importation des modules nécessaires
import subprocess  # Pour exécuter des commandes système
import sys         # Pour accéder aux fonctions système (exit)
import json        # Pour traiter les données JSON


def run_dependency_check():
    # Affichage d'un message informatif pour l'utilisateur
    print(" Starte Dependency Vulnerability Scan (pip-audit)...\n")

    # Vérification si pip-audit est installé sur le système
    try:
        # Tentative d'exécution de pip-audit --version pour tester la présence
        subprocess.run(["pip-audit", "--version"], capture_output=True)
    except FileNotFoundError:
        # Si pip-audit n'est pas trouvé, affichage d'un message d'erreur
        print("pip-audit ist nicht installiert.")
        print("Bitte installieren mit:")
        print("   pip install pip-audit")
        # Arrêt du script avec code d'erreur 1
        sys.exit(1)

    # Définition du nom du fichier pour sauvegarder le rapport
    report_file = "dependency_report.json"

    # Exécution de pip-audit avec format JSON
    result = subprocess.run(
        ["pip-audit", "-f", "json"],  # -f json : format de sortie JSON
        capture_output=True,           # Capture stdout et stderr
        text=True                      # Retourne les résultats en texte
    )

    # Sauvegarde du résultat dans un fichier
    try:
        # Ouverture du fichier en mode écriture
        with open(report_file, "w") as f:
            # Écriture de la sortie standard dans le fichier
            f.write(result.stdout)
        print(f" Report gespeichert unter: {report_file}")
    except Exception as e:
        # Gestion des erreurs de sauvegarde
        print(f" Fehler beim Speichern des Reports: {e}")
        return

    # Affichage d'un résumé des résultats dans le terminal
    try:
        # Conversion de la sortie JSON en objet Python
        findings = json.loads(result.stdout)
        # Vérification s'il y a des vulnérabilités trouvées
        if not findings:
            print("\n Keine Sicherheitslücken gefunden!")
        else:
            # Affichage du nombre de problèmes trouvés
            print(
                f"\n {len(findings)} potenzielle Sicherheitsprobleme gefunden.")
            print("  Details in dependency_report.json")
    except json.JSONDecodeError:
        # Gestion des erreurs de décodage JSON
        print(" Konnte JSON-Ausgabe von pip-audit nicht lesen.")


# Point d'entrée du script - exécute la fonction si le fichier est lancé directement
if __name__ == "__main__":
    run_dependency_check()
