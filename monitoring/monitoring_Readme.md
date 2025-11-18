# Monitoring -- Anleitung zum lokalen Testen mit Dummy-Daten

Mit dieser Anleitung kannst du das Monitoring-System lokal starten und
mit Test-Requests überprüfen.

------------------------------------------------------------------------

## 1. Virtuelle Umgebung (venv) vorbereiten

Zuerst prüfen, ob bereits ein *venv*-Ordner existiert.

1.  Öffne dein Terminal und gib folgenden Befehl ein:

```{=html}
<!-- -->
```
    ls

Wenn du einen Ordner namens **venv** siehst, kannst du direkt weiter
machen.\
Falls nicht, erstelle die virtuelle Umgebung mit:

    python -m venv venv

### Aktivieren der venv

**Windows (PowerShell):**

    .env\Scripts\Activate.ps1

Falls dieser Befehl nicht funktioniert, vorher einmalig:

    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

Danach erneut den Aktivierungsbefehl ausführen.

------------------------------------------------------------------------

## 2. FastAPI und Uvicorn installieren

Installiere die benötigten Pakete **in der aktiven venv**:

    pip install fastapi uvicorn

------------------------------------------------------------------------

## 3. Server starten

Starte den Monitoring-Server mit:

    python -m uvicorn monitoring.main:app --reload

------------------------------------------------------------------------

## 4. Monitoring-Dashboard öffnen

Nach dem Start erreichst du das Dashboard unter:

👉 **http://127.0.0.1:8000/monitoring/dashboard**

Dort werden live folgende Werte angezeigt:

-   Anzahl der Requests\
-   Anzahl der Fehler\
-   Gesamte Latenz\
-   Durchschnittliche Latenz\
-   Error Logs\
-   weitere Metriken

------------------------------------------------------------------------

## 5. Monitoring testen (Ping, Crash, Health, Stats)

Lass das Dashboard geöffnet und öffne ein zweites Browserfenster.

Dort kannst du folgende Test-Endpoints ausführen:

### ✔ Ping-Test

http://127.0.0.1:8000/ping

### ❌ Fehler absichtlich erzeugen

http://127.0.0.1:8000/crash

### ✔ Health Check

http://127.0.0.1:8000/monitoring/health

### ✔ Statistiken abrufen

http://127.0.0.1:8000/monitoring/stats

Alle diese Aktionen werden **live** im Dashboard aktualisiert.

------------------------------------------------------------------------

## 6. API-Routen ansehen

Eine Übersicht aller verfügbaren Routen findest du hier:

👉 **http://127.0.0.1:8000/docs**

------------------------------------------------------------------------

## 7. Logs einsehen

Alle Requests und Fehler werden in Log-Dateien gespeichert.\
Diese findest du im Ordner:

    logs/

------------------------------------------------------------------------

## 8. Server stoppen

Beende den Server jederzeit mit:

    Strg + C

------------------------------------------------------------------------

## Ziel des Monitorings

Das Monitoring wird später im Chatbot dazu verwendet:

-   Nachverfolgen eingehender Anfragen\
-   Erkennen, wann eine Antwort generiert wurde\
-   Fehler automatisch dokumentieren\
-   Hohe Antwortzeiten sichtbar machen\
-   Erhöhte Systemlast analysieren

### Kurzschema

    Chatbot erhält eine Anfrage → Monitoring zählt mit
    Fehler entsteht → Dashboard zeigt rote Error-Messages
    Antwort dauert lange → Durchschnittslatenz steigt
    Viele Anfragen → Requests pro Sekunde steigen
    Admin öffnet Dashboard → sieht alles live



