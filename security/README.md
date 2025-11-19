1. dependency_check.py

Zweck: Sicherheitsanalyse der installierten Python-Abhängigkeiten.
Dieses Skript prüft, ob Pakete aus pip install bekannte Schwachstellen (CVE) enthalten.

                                            ###Funktionsweise im Detail: ###

                                    1) Überprüfen, ob pip-audit installiert ist

    Das Skript testet zuerst, ob das Tool verfügbar ist. Falls nicht, wird eine klare Fehlermeldung ausgegeben und das Programm beendet.

                                    2) Ausführen des Dependency Vulnerability Scans
    [pip-audit -f json]


    scannt das gesamte Python-Environment

    sucht nach bekannten Sicherheitslücken

                                    3) Speichern des Reports

    Der JSON-Report wird automatisch unter:

    --dependency_report.json


    abgelegt.

                                    4) Zusammenfassung im Terminal

Das Skript gibt direkt aus:

“Keine Sicherheitslücken gefunden”
oder

“X Schwachstellen gefunden”

###Ausführen:
[python dependency_check.py]

                                    I- run_bandit.py

            Zweck: Statische Sicherheitsanalyse des Python-Codes.
            Mit Bandit wird der gesamte Projektcode nach riskanten Mustern durchsucht.

             --Funktionsweise im Detail:
            Bandit prüft unter anderem:

            Unsichere Funktionen (eval, pickle, …)

            Hard-coded Secrets

            Ungeschützte Benutzerinputs

            Gefährliche File-System-Operationen

            Problematische Imports

            Code Smells

            Ausführung:
            [bandit -r . -f json -o bandit_report.json]


            -r . → rekursiv durchsucht das komplette Projekt

            -f json → strukturierter Report

            -o bandit_report.json → Datei wird gespeichert

                             Ergebnis:

Ein vollständiger JSON-Sicherheitsbericht über alle .py Dateien.

                   ▶Ausführen:
              [python run_bandit.py]

II. endpoint_smoketests.py

Zweck: Minimaltests, die sicherstellen, dass das Backend auf grundlegende Anfragen korrekt reagiert.

Dies ist kein vollständiger Test — sondern ein Smoke Test, um sicherzustellen:

Der Server läuft

Er antwortet korrekt

Er stürzt nicht ab bei ungültigen Inputs

' Funktionsweise im Detail:
1) Test des Health Endpoints /ping

Das Skript sendet eine GET-Anfrage und erwartet einen Statuscode:

200 OK

2) Test eines invaliden Inputs für /message

Es wird absichtlich ein falscher Datentyp geschickt:

{"text": 123}


Der Server sollte:

sauber einen Fehler zurückgeben (400 oder 422)

nicht crashen

3) Automatisierter Ablauf

Alle Tests werden nacheinander ausgeführt und die Statuscodes im Terminal ausgegeben.

▶ Ausführen:
python endpoint_smoketests.py

                          Testergebnisse

After running all scripts, you will get:

Datei	Bedeutung
dependency_report.json	Liste der sicheren und unsicheren Python-Abhängigkeiten
bandit_report.json	Analyse sicherheitskritischer Code-Stellen
Terminal-Ausgabe	Ergebnisse der Smoke Tests

                    Damit erhältst du:

                    - Risikoanalyse der Abhängigkeiten

                    - Sicherheitsanalyse des Python-Codes

                    - Stabilitätsprüfung des Backends

▶ Vollständigen Security Check ausführen

Manuelles Ausführen der gesamten Sicherheits-Suite:

-python dependency_check.py
-python run_bandit.py
-python endpoint_smoketests.py

 Hinweise!!

Dieses Toolkit ist bewusst einfach gehalten, um:

-schnell eingesetzt
-leicht verständlich
-gut erweiterbar  zu sein.

Es kann später problemlos in eine GitLab CI/CD Pipeline integriert werden, um automatische Sicherheitschecks zu ermöglichen.