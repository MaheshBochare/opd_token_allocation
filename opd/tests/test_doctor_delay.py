from rest_framework.test import APITestCase
from datetime import date, time
from opd.models import Doctor, Slot, Token


class DoctorDelayAPITest(APITestCase):

    def setUp(self):
        self.doctor = Doctor.objects.create(
            name="Dr Delay",
            specialization="General"
        )

        self.slot = Slot.objects.create(
            doctor=self.doctor,
            date=date.today(),
            start_time=time(9, 0),
            end_time=time(10, 0),
            max_capacity=5,
            current_allocated=5
        )

        # Fill slot completely
        for i in range(5):
            Token.objects.create(
                patient_id=f"P{i}",
                slot=self.slot,
                status="ALLOCATED",
                priority=i
            )

    def test_doctor_delay_spills_tokens(self):
        response = self.client.post(
            f"/api/slots/{self.slot.id}/delay/",
            {"new_capacity": 3},
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["result"], "SPILLED")

        self.slot.refresh_from_db()
        self.assertEqual(self.slot.current_allocated, 3)
