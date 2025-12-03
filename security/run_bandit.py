# Importation du module subprocess pour exécuter des commandes système
import subprocess


def run_bandit():
    # Affichage d'un message informatif pour l'utilisateur
    print(" Running Bandit Security Analysis...\n")
    # Exécution de Bandit avec les paramètres :
    # -r : analyse récursive du répertoire courant
    # -f json : format de sortie en JSON
    # -o : fichier de sortie pour sauvegarder le rapport
    subprocess.run(["bandit", "-r", ".", "-f", "json",
                   "-o", "bandit_report.json"])


# Point d'entrée du script - exécute la fonction si le fichier est lancé directement
if __name__ == "__main__":
    run_bandit()
