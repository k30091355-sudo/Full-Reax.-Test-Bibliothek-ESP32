#!/usr/bin/env python3
"""
send_test.py – Testdaten an receiver.py schicken, ohne ESP32.

    python receiver.py            (in einem Fenster)
    python send_test.py           (in einem zweiten Fenster)

Optionen: --ip 127.0.0.1 --port 5000 --count 3
"""

import argparse
import json
import random
import socket


def send(ip, port, data, device="PC-TEST"):
    msg = {"device": device, "keys": list(data.keys()), "data": data}
    with socket.create_connection((ip, port), timeout=5) as s:
        s.sendall((json.dumps(msg) + "\n").encode())
        return s.recv(16).startswith(b"OK")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ip", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5000)
    p.add_argument("--count", type=int, default=3)
    a = p.parse_args()
    for i in range(a.count):
        data = {"Temperatur": round(random.uniform(18, 25), 1),
                "Luftfeuchtigkeit": random.randint(35, 60),
                "Spannung": round(random.uniform(3.6, 4.2), 2)}
        print("Sende", data, "->", "OK" if send(a.ip, a.port, data) else "FEHLER")


if __name__ == "__main__":
    main()
