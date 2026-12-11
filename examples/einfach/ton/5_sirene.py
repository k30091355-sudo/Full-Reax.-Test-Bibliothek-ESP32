# Ton 5 – Sirene (Tatü-Tata)
from lcdlib import tone

LAUTSPRECHER = 4

for i in range(5):                  # 5 Mal
    tone(LAUTSPRECHER, 600, 400)    # Ta-
    tone(LAUTSPRECHER, 800, 400)    # tü
