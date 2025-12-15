import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
import os
import numpy as np
from datetime import datetime, timedelta

# --- Konfiguration & Styling ---
# Wir setzen das globale Design passend zum "Chatbot" Branding (bläulich/clean)
sns.set_theme(style="whitegrid")
plt.rcParams['font.family'] = 'sans-serif'

class ChatbotAnalytics:
    """
    Diese Klasse kapselt die Logik für Datenabruf und Visualisierung.
    Sie arbeitet unabhängig vom Hauptsystem mit lokalen Mock-Daten.
    """

    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self._ensure_data_exists()

    def _ensure_data_exists(self):
        """Erstellt Dummy-CSVs, falls diese noch nicht existieren (Self-Healing)."""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        # 1. Sales Dummy Data
        sales_path = os.path.join(self.data_dir, "mock_sales.csv")
        if not os.path.exists(sales_path):
            dates = pd.date_range(start="2024-01-01", periods=12, freq='ME')

            # Simulieren von realistischen Business-Daten mit etwas Zufall
            revenue = [12000, 13500, 12800, 15000, 18000, 19500, 22000, 21000, 24000, 26500, 29000, 31000]
            df_sales = pd.DataFrame({'Datum': dates, 'Umsatz': revenue})
            df_sales.to_csv(sales_path, index=False)
            print(f"[Info] Generiere Mock-Daten: {sales_path}")

        # 2. HR Dummy Data
        hr_path = os.path.join(self.data_dir, "mock_hr_issues.csv")
        if not os.path.exists(hr_path):
            data_hr = {
                'Kategorie': ['Login Probleme', 'Hardware Defekt', 'Software Lizenz', 'VPN Zugang', 'Urlaubsantrag', 'Gehaltsabrechnung'],
                'Anzahl': [45, 12, 28, 35, 80, 15]
            }
            df_hr = pd.DataFrame(data_hr)
            df_hr.to_csv(hr_path, index=False)
            print(f"[Info] Generiere Mock-Daten: {hr_path}")

    def _fig_to_base64(self, fig):
        """Konvertiert ein Matplotlib-Figure-Objekt in einen Base64-String für HTML/Markdown."""
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', dpi=120)
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)  # Speicher freigeben!
        return f"data:image/png;base64,{img_str}"

    def get_sales_chart(self):
        """Liest Sales-Daten und gibt einen Linien-Graphen zurück."""
        try:
            # Daten laden
            df = pd.read_csv(os.path.join(self.data_dir, "mock_sales.csv"))
            df['Datum'] = pd.to_datetime(df['Datum'])

            # Plot erstellen
            fig, ax = plt.subplots(figsize=(8, 5))
            
            # Chatbot Branding Farbe (Dunkelblau/Lila)
            sns.lineplot(data=df, x='Datum', y='Umsatz', marker='o', linewidth=2.5, color='#4F46E5', ax=ax)
            
            # Bereich unter der Kurve füllen für modernen Look
            ax.fill_between(df['Datum'], df['Umsatz'], alpha=0.1, color='#4F46E5')

            # Formatierung
            ax.set_title('Umsatzentwicklung 2024', fontsize=14, pad=20, fontweight='bold')
            ax.set_ylabel('Umsatz (€)', fontsize=10)
            ax.set_xlabel('')
            
            # Zahlen formatieren (Tausender-Punkte vermeiden, wir nutzen K für Tausend)
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{int(x/1000)}k'))
            
            return self._fig_to_base64(fig)
        
        except Exception as e:
            return f"Fehler bei der Sales-Chart Generierung: {str(e)}"

    def get_hr_stats_chart(self):
        """Liest HR-Daten und gibt einen Balken-Graphen zurück."""
        try:
            df = pd.read_csv(os.path.join(self.data_dir, "mock_hr_issues.csv"))
            
            # Sortieren für bessere Lesbarkeit
            df = df.sort_values('Anzahl', ascending=False)

            fig, ax = plt.subplots(figsize=(8, 5))
            
            # Barplot mit Farbverlauf
            sns.barplot(data=df, x='Anzahl', y='Kategorie', palette='viridis', ax=ax, hue='Kategorie', legend=False)

            ax.set_title('Top HR & IT Anfragen (Letzte 30 Tage)', fontsize=14, pad=20, fontweight='bold')
            ax.set_xlabel('Anzahl der Tickets')
            ax.set_ylabel('')

            # Werte direkt an die Balken schreiben
            for i, v in enumerate(df['Anzahl']):
                ax.text(v + 1, i, str(v), color='black', va='center', fontweight='bold')

            return self._fig_to_base64(fig)

        except Exception as e:
            return f"Fehler bei der HR-Chart Generierung: {str(e)}"