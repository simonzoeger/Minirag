"""Erstellt eine Beispiel-PDF für Tests."""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def create_test_pdf(path: str = "data/test_handbuch.pdf"):
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    # Seite 1: Titel
    c.setFont("Helvetica-Bold", 24)
    c.drawString(50 * mm, height - 50 * mm, "Musterfirma Handbuch")
    c.setFont("Helvetica", 12)
    c.drawString(50 * mm, height - 70 * mm, "Version 2.0 - Dezember 2026")
    c.drawString(50 * mm, height - 80 * mm, "Erstellt von: Max Mustermann")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(50 * mm, height - 110 * mm, "Inhaltsverzeichnis")
    c.setFont("Helvetica", 11)
    c.drawString(50 * mm, height - 125 * mm, "1. Einleitung")
    c.drawString(50 * mm, height - 135 * mm, "2. Rückgaberichtlinie")
    c.drawString(50 * mm, height - 145 * mm, "3. Support und Kontakt")
    c.showPage()

    # Seite 2: Einleitung
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50 * mm, height - 30 * mm, "1. Einleitung")
    c.setFont("Helvetica", 11)
    text_lines = [
        "Willkommen beim Musterfirma Handbuch.",
        "",
        "Dieses Handbuch beschreibt die Produkte und Services der Musterfirma GmbH.",
        "Die Musterfirma GmbH wurde 2020 in Berlin gegründet.",
        "",
        "Unser Team besteht aus 25 Mitarbeitern.",
        "Hauptsitz: Berlin, Germany",
        "Gründungsdatum: 15. März 2020",
    ]
    y = height - 50 * mm
    for line in text_lines:
        c.drawString(50 * mm, y, line)
        y -= 7 * mm
    c.showPage()

    # Seite 3: Rückgaberichtlinie
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50 * mm, height - 30 * mm, "2. Rückgaberichtlinie")
    c.setFont("Helvetica", 11)
    text_lines = [
        "Wir bieten eine 30-tägige Geld-zurück-Garantie.",
        "",
        "Bedingungen:",
        "- Kauf muss innerhalb der letzten 30 Tage occurred sein",
        "- Ware muss im Originalzustand zurückgesendet werden",
        "- Originalverpackung muss presente sein",
        "",
        "Rücksendung an:",
        "Musterfirma GmbH",
        "Returns Department",
        "Berliner Str. 123",
        "10115 Berlin",
        "Germany",
        "",
        "Erstattungsdauer: 14 Tage nach Wareneingang.",
    ]
    y = height - 50 * mm
    for line in text_lines:
        c.drawString(50 * mm, y, line)
        y -= 7 * mm
    c.showPage()

    # Seite 4: Support
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50 * mm, height - 30 * mm, "3. Support und Kontakt")
    c.setFont("Helvetica", 11)
    text_lines = [
        "Unser Support-Team ist erreichbar:",
        "",
        "Email: support@musterfirma.de",
        "Telefon: +49 30 12345678",
        "Web: www.musterfirma.de/support",
        "",
        "Öffnungszeiten:",
        "Montag - Freitag: 9:00 - 17:00 Uhr",
        "Samstag: 10:00 - 14:00 Uhr",
        "Sonntag: Geschlossen",
        "",
        "Notfall-Support (24/7): +49 30 99999999",
    ]
    y = height - 50 * mm
    for line in text_lines:
        c.drawString(50 * mm, y, line)
        y -= 7 * mm
    c.showPage()

    c.save()
    print(f"Test-PDF erstellt: {path}")


if __name__ == "__main__":
    create_test_pdf()
