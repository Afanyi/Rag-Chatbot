from analytics_engine import ChatbotAnalytics
import webbrowser
import os

def create_demo_report():
    print("--- Starte ChatN8 Analytics Modul ---")
    
    # 1. Initialisierung (Erstellt automatisch Dummy-Daten)
    engine = ChatbotAnalytics()
    print("[Check] Engine initialisiert.")

    # 2. Generierung der Charts (Simulation der Agenten-Calls)
    print("[Work] Generiere Sales Chart...")
    sales_chart_b64 = engine.get_sales_chart()
    
    print("[Work] Generiere HR Chart...")
    hr_chart_b64 = engine.get_hr_stats_chart()

    # 3. Ergebnis-Ausgabe als HTML (damit wir es sehen können)
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>ChatN8 Analytics Demo</title>
        <style>
            body {{ font-family: 'Segoe UI', sans-serif; max_width: 800px; margin: 0 auto; padding: 40px; background-color: #f4f4f9; }}
            .card {{ background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 30px; }}
            h1 {{ color: #333; text-align: center; }}
            h2 {{ color: #4F46E5; border-bottom: 2px solid #eee; padding-bottom: 10px; }}
            img {{ max_width: 100%; height: auto; border: 1px solid #eee; border-radius: 8px; }}
            .footer {{ text-align: center; color: #888; margin-top: 50px; font-size: 0.9em; }}
        </style>
    </head>
    <body>
        <h1>ChatN8 Analytics Extension</h1>
        <p style="text-align: center;">Dies ist der Output, den das Frontend empfangen würde.</p>
        
        <div class="card">
            <h2>Scenario 1: "Wie entwickeln sich unsere Umsätze?"</h2>
            <p>Agent Response:</p>
            <img src="{sales_chart_b64}" alt="Sales Chart">
        </div>

        <div class="card">
            <h2>Scenario 2: "Was sind die häufigsten HR-Themen?"</h2>
            <p>Agent Response:</p>
            <img src="{hr_chart_b64}" alt="HR Chart">
        </div>
        
        <div class="footer">Generiert von ChatN8 Analytics Module</div>
    </body>
    </html>
    """

    # Datei speichern
    output_file = "demo_result.html"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"[Success] Fertig! Öffne {output_file} im Browser...")
    
    # Automatisch im Browser öffnen
    webbrowser.open('file://' + os.path.realpath(output_file))

if __name__ == "__main__":
    create_demo_report()