import random
from datetime import date, time

from django.core.management.base import BaseCommand

from opd.models import Doctor, Slot, Token
from opd.constants import PRIORITY_MAP
from opd.services.tokenallocator import allocate_token
from opd.services.emergency_service import allocate_emergency_token


PATIENT_SOURCES = [
    ("PAID", 3),
    ("FOLLOW_UP", 3),
    ("ONLINE", 2),
    ("WALK_IN", 2),
]


def pick_source():
    pool = []
    for source, weight in PATIENT_SOURCES:
        pool.extend([source] * weight)
    return random.choice(pool)


class Command(BaseCommand):
    help = "Seed OPD data: 3 doctors, slots, 12 patients each + emergency"

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS("\n🚀 Seeding OPD data...\n"))

        doctors = []
        slots = []

        # -------------------------
        # CREATE DOCTORS
        # -------------------------
        for i in range(1, 4):
            doctor, _ = Doctor.objects.get_or_create(
                name=f"Dr {i}",
                defaults={"specialization": "General"}
            )
            doctors.append(doctor)
            self.stdout.write(f"👨‍⚕️ Created {doctor.name}")

        # -------------------------
        # CREATE SLOTS
        # -------------------------
        for doctor in doctors:
            slot, _ = Slot.objects.get_or_create(
                doctor=doctor,
                date=date.today(),
                start_time=time(9, 0),
                end_time=time(10, 0),
                defaults={
                    "max_capacity": 10,
                    "current_allocated": 0
                }
            )
            slots.append(slot)
            self.stdout.write(f"🕘 Slot created for {doctor.name}")

        # -------------------------
        # ADD PATIENTS
        # -------------------------
        for slot in slots:
            self.stdout.write(
                self.style.WARNING(
                    f"\n➕ Adding patients for Slot {slot.id} ({slot.doctor.name})"
                )
            )

            for i in range(1, 13):
                source = pick_source()

                token = Token.objects.create(
                    patient_id=f"P_{slot.id}_{i}",
                    slot=slot,
                    source=source,
                    priority=PRIORITY_MAP[source],
                    status="WAITLISTED"
                )

                result = allocate_token(slot, token)

                self.stdout.write(
                    f"  {token.patient_id} [{source}] → {result}"
                )

        # -------------------------
        # ADD EMERGENCY PER SLOT
        # -------------------------
        for slot in slots:
            allocate_emergency_token(
                patient_id=f"EMG_{slot.id}",
                slot=slot
            )

            self.stdout.write(
                self.style.ERROR(
                    f"🚑 Emergency added to Slot {slot.id}"
                )
            )
