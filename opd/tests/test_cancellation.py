from rest_framework.test import APITestCase
from datetime import date, time
from opd.models import Doctor, Slot, Token


class CancellationTest(APITestCase):

    def setUp(self):
        self.doctor = Doctor.objects.create(
            name="Dr C", specialization="Medicine"
        )

        self.slot = Slot.objects.create(
            doctor=self.doctor,
            date=date.today(),
            start_time=time(9, 0),
            end_time=time(10, 0),
            max_capacity=1
        )

        # Allocated
        self.client.post("/api/tokens/", {
            "patient_id": "PAT1",
            "slot_id": self.slot.id,
            "source": "ONLINE"
        }, format="json")

        # Waitlisted
        self.client.post("/api/tokens/", {
            "patient_id": "PAT2",
            "slot_id": self.slot.id,
            "source": "PAID"
        }, format="json")

    def test_reallocation_on_cancel(self):
        token = Token.objects.get(patient_id="PAT1")

        self.client.post(
            f"/api/tokens/{token.id}/cancel/",
            format="json"
        )

        promoted = Token.objects.get(patient_id="PAT2")
        self.assertEqual(promoted.status, "ALLOCATED")
