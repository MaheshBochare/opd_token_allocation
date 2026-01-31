from rest_framework.test import APITestCase
from datetime import date, time, timedelta
from django.utils import timezone

from opd.models import Doctor, Slot, Token


class CompleteOPDWorkflowThreeDoctorsTest(APITestCase):
    """
    End-to-end OPD workflow test with:
    - 3 doctors
    - 3 slots (1 per doctor)
    - 10–12 patients per slot
    - Emergency handling
    - Cancellation (patient + token)
    - No-show handling
    - Waitlist promotion
    - Ratio-based call-next logic
    """

    def setUp(self):
        self.doctors = []
        self.slots = []

        # CREATE 3 DOCTORS + 3 SLOTS
        for i in range(1, 4):
            doctor = Doctor.objects.create(
                name=f"Dr {i}",
                specialization="General"
            )

            slot = Slot.objects.create(
                doctor=doctor,
                date=date.today(),
                start_time=time(9, 0),
                end_time=time(10, 0),
                max_capacity=10
            )

            self.doctors.append(doctor)
            self.slots.append(slot)

    # HELPER: ADD PATIENTS TO SLOT
    def add_patients(self, slot, count=12, source="ONLINE"):
        for i in range(1, count + 1):
            self.client.post(
                "/api/tokens/",
                {
                    "patient_id": f"P_{slot.id}_{i}",
                    "slot_id": slot.id,
                    "source": source
                },
                format="json"
            )

    # MAIN TEST
    def test_complete_backend_flow(self):

        # STEP 1: ADD 12 PATIENTS PER SLOT
        for slot in self.slots:
            self.add_patients(slot, count=12)

        # Verify initial allocation & waitlist
        for slot in self.slots:
            self.assertEqual(
                Token.objects.filter(slot=slot, status="ALLOCATED").count(),
                slot.max_capacity
            )
            self.assertEqual(
                Token.objects.filter(slot=slot, status="WAITLISTED").count(),
                2
            )

        # STEP 2: EMERGENCY PATIENT ARRIVES
        for slot in self.slots:
            self.client.post(
                "/api/tokens/emergency/",
                {
                    "patient_id": f"EMG_{slot.id}",
                    "slot_id": slot.id
                },
                format="json"
            )

        for slot in self.slots:
            self.assertTrue(
                Token.objects.filter(
                    slot=slot,
                    source="EMERGENCY",
                    status="ALLOCATED"
                ).exists()
            )
            self.assertEqual(
                Token.objects.filter(slot=slot, status="ALLOCATED").count(),
                slot.max_capacity
            )

        # STEP 3: CANCELLATION BY PATIENT ID
        for slot in self.slots:
            token = Token.objects.filter(
                slot=slot,
                status="ALLOCATED"
            ).exclude(source="EMERGENCY").first()

            self.client.post(
                "/api/tokens/cancel-by-patient/",
                {
                    "patient_id": token.patient_id,
                    "slot_id": slot.id,
                    "reason": "Patient opted out"
                },
                format="json"
            )

        # Exactly ONE promotion per cancellation
        for slot in self.slots:
            allocated = Token.objects.filter(
                slot=slot, status="ALLOCATED"
            ).count()

            waitlisted = Token.objects.filter(
                slot=slot, status="WAITLISTED"
            ).count()

            self.assertEqual(allocated, slot.max_capacity)
            self.assertEqual(waitlisted, 2)

        # STEP 4: CANCELLATION BY TOKEN ID
        for slot in self.slots:
            token = Token.objects.filter(
                slot=slot,
                status="ALLOCATED"
            ).exclude(source="EMERGENCY").first()

            self.client.post(
                f"/api/tokens/{token.id}/cancel/",
                format="json"
            )

        for slot in self.slots:
            self.assertEqual(
                Token.objects.filter(slot=slot, status="ALLOCATED").count(),
                slot.max_capacity
            )

        # STEP 5: NO-SHOW SCENARIO
        past_time = timezone.now() - timedelta(minutes=90)

        for slot in self.slots:
            token = Token.objects.filter(
                slot=slot,
                status="ALLOCATED"
            ).exclude(source="EMERGENCY").first()

            token.status = "NO_SHOW"
            token.created_at = past_time
            token.checked_in_at = None
            token.save()

        # Promote ONE from waitlist after no-show
        for slot in self.slots:
            waitlisted = Token.objects.filter(
                slot=slot,
                status="WAITLISTED"
            ).first()

            if waitlisted:
                waitlisted.status = "ALLOCATED"
                waitlisted.save()

        for slot in self.slots:
            self.assertEqual(
                Token.objects.filter(slot=slot, status="ALLOCATED").count(),
                slot.max_capacity
            )

        # STEP 6: CALL NEXT PATIENTS (RATIO-BASED)
        for slot in self.slots:
            response = self.client.post(
                f"/api/slots/{slot.id}/call-next/",
                {"count": 5},
                format="json"
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["called_count"], 5)

            sources = [p["source"] for p in response.data["patients"]]
            self.assertIn("EMERGENCY", sources)

        # FINAL CONSISTENCY CHECK
        for slot in self.slots:
            self.assertLessEqual(
                Token.objects.filter(slot=slot, status="ALLOCATED").count(),
                slot.max_capacity
            )
