from django.core.management.base import BaseCommand
from opd.models import Slot, Token
from opd.constants import PRIORITY_MAP, MAX_WAITLIST_PER_SLOT


class Command(BaseCommand):
    help = "Seed load test data safely"

    def handle(self, *args, **kwargs):
        for slot in Slot.objects.all():
            self.stdout.write(f"\n🩺 Slot {slot.id} | Doctor: {slot.doctor.name}")

            existing_waitlist = Token.objects.filter(
                slot=slot,
                status="WAITLISTED"
            ).count()

            remaining = MAX_WAITLIST_PER_SLOT - existing_waitlist

            if remaining <= 0:
                self.stdout.write("⚠️ Waitlist already full")
                continue

            for i in range(1, remaining + 1):
                Token.objects.create(
                    patient_id=f"LOAD_{slot.id}_{i}",
                    slot=slot,
                    source="WALK_IN",
                    priority=PRIORITY_MAP["WALK_IN"],
                    status="WAITLISTED"
                )

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Added {remaining} waitlist patients safely"
                )
            )
