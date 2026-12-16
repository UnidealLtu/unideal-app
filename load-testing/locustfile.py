"""
För att köra testerna kör först följande kommandon i terminalen:

cd load-testing
python -m pip install -r requirements.txt
python -m locust -f locustfile.py

Öppna sen http://localhost:8089 för att köra testerna, välj antal användare och tryck Start.

Miljövariabler:
    BASE_URL      adress till systemet (standard: produktion)
    ACCESS_TOKEN  Keycloak-token; om satt skapas och tas annonser bort,
                  vilket skickar listing.deleted-events via RabbitMQ
"""

import os
import random

from locust import HttpUser, between, task

BASE_URL = os.getenv("BASE_URL", "http://unideal-dev.group-6-m7011e-ltu.se")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")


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

        # 10 % (20 % utan token): startsidan
        elif choice < 0.9 or not ACCESS_TOKEN:
            self.client.get("/")

        # 10 % med token: skapa och ta bort en annons.
        # Borttagningen skickar ett listing.deleted-event via RabbitMQ.
        else:
            self.create_and_delete_listing()

    def create_and_delete_listing(self):
        headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
        listing = {"title": "Lasttest", "price": 100, "location": "Test"}

        response = self.client.post("/api/listings", json=listing, headers=headers)
        if response.status_code != 201:
            return

        listing_id = response.json()["id"]
        self.client.delete(
            f"/api/listings/{listing_id}",
            headers=headers,
            name="/api/listings/[id]",
        )