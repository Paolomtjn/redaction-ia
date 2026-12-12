"""Capture d'écran d'une page (pour vérifier la plateforme). Usage : capture_page.py URL sortie.png [largeur] [hauteur] [pleine]"""
import sys
from playwright.sync_api import sync_playwright

url, out = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 1440
h = int(sys.argv[4]) if len(sys.argv) > 4 else 900
full = len(sys.argv) > 5
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1 if w > 800 else 2)
    pg.goto(url, wait_until="load", timeout=20000)
    pg.wait_for_timeout(1500)
    pg.screenshot(path=out, full_page=full)
    b.close()
