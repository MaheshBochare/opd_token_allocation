from rest_framework.test import APITestCase
from datetime import date, time
from opd.models import Doctor, Slot, Token


class TokenAllocationTest(APITestCase):

    def setUp(self):
        self.doctor = Doctor.objects.create(
            name="Dr B", specialization="General"
        )

        self.slot = Slot.objects.create(
            doctor=self.doctor,
            date=date.today(),
            start_time=time(9, 0),
            end_time=time(10, 0),
            max_capacity=2
        )

    def test_waitlist_when_slot_full(self):
        for i in range(1, 4):
            self.client.post(
                "/api/tokens/",
                {
                    "patient_id": f"PAT{i}",
                    "slot_id": self.slot.id,
                    "source": "ONLINE"
                },
                format="json"
            )

        allocated = Token.objects.filter(status="ALLOCATED").count()
        waitlisted = Token.objects.filter(status="WAITLISTED").count()

        self.assertEqual(allocated, 2)
        self.assertEqual(waitlisted, 1)
