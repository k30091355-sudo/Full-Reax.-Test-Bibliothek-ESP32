# 12 – SD-Karte: Dateien, CSV-Messprotokoll, Dateiauswahl am LCD
import lcdlib
from lcdlib import sd

lcdlib.init(cols=20, rows=4, address=0x27, sda=21, scl=22)
lcdlib.buttons(up=32, down=33, left=25, right=26, ok=27)

sd.init(sck=18, miso=19, mosi=23, cs=5)        # ohne Karte zum Testen: sd.init(folder="/daten")

sd.write("hallo.txt", "Hallo SD-Karte!\n")
sd.append("hallo.txt", "Zweite Zeile\n")
print(sd.read("hallo.txt"))
print(sd.listdir())

# Messprotokoll für Excel (Datum und Uhrzeit automatisch)
log = sd.CSVFile("messung.csv", ["Datum", "Uhrzeit", "Temperatur", "Feuchte"])
log.add({"Temperatur": 22.5, "Feuchte": 48})
print("Letzte Messung:", log.last(1))

sd.show_info()                  # Speicherplatz am LCD
lcdlib.wait_ok()

datei = sd.choose_file(ending=".txt")      # Datei per Menü wählen
if datei:
    sd.show_file(datei)          # mit ↑/↓ blättern, OK = zurück

name = sd.input_filename("NEUE DATEI")     # Dateiname mit der Tastatur
if name:
    sd.create(name)
    lcdlib.message("ANGELEGT: " + name, 2)

# Formatieren nur mit doppelter Sicherheitsabfrage am LCD:
# sd.format()
