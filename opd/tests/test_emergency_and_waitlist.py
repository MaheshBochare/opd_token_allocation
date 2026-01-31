from rest_framework.test import APITestCase
from datetime import date, time
from opd.models import Doctor, Slot, Token


class EmergencyTest(APITestCase):

    def setUp(self):
        self.doctor = Doctor.objects.create(
            name="Dr D", specialization="Trauma"
        )

        self.slot = Slot.objects.create(
            doctor=self.doctor,
            date=date.today(),
            start_time=time(9, 0),
            end_time=time(10, 0),
            max_capacity=1
        )

        self.client.post("/api/tokens/", {
            "patient_id": "NORMAL",
            "slot_id": self.slot.id,
            "source": "WALK_IN"
        }, format="json")

    def test_emergency_preempts(self):
        self.client.post("/api/tokens/emergency/", {
            "patient_id": "EMG1",
            "slot_id": self.slot.id
        }, format="json")

        self.assertTrue(
            Token.objects.filter(
                patient_id="EMG1",
                status="ALLOCATED"
            ).exists()
        )
