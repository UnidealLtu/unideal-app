"""
För att köra testerna kör först följande kommandon i terminalen:

cd load-testing
python -m pip install -r requirements.txt
python -m locust -f locustfile.py

Öppna sen http://localhost:8089 för att köra testerna, välj antal användare och tryck Start.

Miljövariabler:
    BASE_URL      adress till systemet (standard: produktion)
"""

import os
import random

from locust import HttpUser, between, task

BASE_URL = os.getenv("BASE_URL", "https://unideal-prod.group-6-m7011e-ltu.se")

class UnidealUser(HttpUser):
    host = BASE_URL
    wait_time = between(0.1, 2.0)  # slumpad paus mellan anrop

    def on_start(self):
        # Hämta befintliga annons-id:n en gång per användare
        response = self.client.get("/api/listings")
        self.ids = [l["id"] for l in response.json()] if response.ok else []

    @task
    def generate_traffic(self):
        choice = random.random()

        # 50 %: lista alla annonser
        if choice < 0.5:
            self.client.get("/api/listings")

        # 30 %: visa en slumpvis annons
        elif choice < 0.8 and self.ids:
            listing_id = random.choice(self.ids)
            self.client.get(f"/api/listings/{listing_id}", name="/api/listings/[id]")

        # 20 %: startsidan
        else:
            self.client.get("/")