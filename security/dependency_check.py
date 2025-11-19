import subprocess
import sys
import json


def run_dependency_check():
    print(" Starte Dependency Vulnerability Scan (pip-audit)...\n")

    # Überprüfen, ob pip-audit installiert ist
    try:
        subprocess.run(["pip-audit", "--version"], capture_output=True)
    except FileNotFoundError:
        print(" pip-audit ist nicht installiert.")
        print("Bitte installieren mit:")
        print("   pip install pip-audit")
        sys.exit(1)

    # Datei für den Report
    report_file = "dependency_report.json"

    # pip-audit ausführen
    result = subprocess.run(
        ["pip-audit", "-f", "json"],
        capture_output=True,
        text=True
    )

    # Resultat speichern
    try:
        with open(report_file, "w") as f:
            f.write(result.stdout)
        print(f" Report gespeichert unter: {report_file}")
    except Exception as e:
        print(f" Fehler beim Speichern des Reports: {e}")
        return

    # Kurze Zusammenfassung im Terminal
    try:
        findings = json.loads(result.stdout)
        if not findings:
            print("\n✅ Keine Sicherheitslücken gefunden!")
        else:
            print(
                f"\n {len(findings)} potenzielle Sicherheitsprobleme gefunden.")
            print("  Details in dependency_report.json")
    except json.JSONDecodeError:
        print(" Konnte JSON-Ausgabe von pip-audit nicht lesen.")


if __name__ == "__main__":
    run_dependency_check()
