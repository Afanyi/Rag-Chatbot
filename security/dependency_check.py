# Importation des modules nécessaires
import subprocess  # Pour exécuter des commandes système
import sys         # Pour accéder aux fonctions système (exit)
import json        # Pour traiter les données JSON


def run_dependency_check():
    # Display informative message for the user
    print(" Starting Dependency Vulnerability Scan (pip-audit)...\n")

    # Check if pip-audit is installed on the system
    try:
        # Attempt to run pip-audit --version to test presence
        subprocess.run(["pip-audit", "--version"], capture_output=True)
    except FileNotFoundError:
        # If pip-audit is not found, display error message
        print("pip-audit is not installed.")
        print("Please install with:")
        print("   pip install pip-audit")
        # Stop script with error code 1
        sys.exit(1)

    # Define filename to save the report
    report_file = "dependency_report.json"

    # Run pip-audit with JSON format
    result = subprocess.run(
        ["pip-audit", "-f", "json"],  # -f json : JSON output format
        capture_output=True,           # Capture stdout and stderr
        text=True                      # Return results as text
    )

    # Save result to file
    try:
        # Open file in write mode
        with open(report_file, "w") as f:
            # Write standard output to file
            f.write(result.stdout)
        print(f" Report saved to: {report_file}")
    except Exception as e:
        # Handle save errors
        print(f" Error saving report: {e}")
        return

    # Display summary of results in terminal
    try:
        # Convert JSON output to Python object
        findings = json.loads(result.stdout)
        # Check if vulnerabilities were found
        if not findings:
            print("\n No security vulnerabilities found!")
        else:
            # Display number of problems found
            print(
                f"\n {len(findings)} potential security issues found.")
            print("  Details in dependency_report.json")
    except json.JSONDecodeError:
        # Handle JSON decoding errors
        print(" Could not read JSON output from pip-audit.")


# Point d'entrée du script - exécute la fonction si le fichier est lancé directement
if __name__ == "__main__":
    run_dependency_check()
