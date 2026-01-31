import random
from django.core.management.base import BaseCommand

from opd.models import Slot, Token
from opd.services.token_cancellation import TokenCancellationService
from opd.services.token_calling_service import get_next_tokens_to_call
from opd.services.emergency_service import create_emergency_token


class Command(BaseCommand):
    help = "Simulate one full OPD day with cancellations, no-shows, emergencies"

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS("\n🧪 Simulating OPD Day\n"))

        for slot in Slot.objects.all():
            self.stdout.write(
                self.style.WARNING(
                    f"\n🩺 Slot {slot.id} ({slot.doctor.name})"
                )
            )

            allocated = list(
                Token.objects.filter(slot=slot, status="ALLOCATED")
            )

            # -------------------------
            # CANCELLATIONS (20%)
            # -------------------------
            for token in allocated:
                if random.random() < 0.2:
                    TokenCancellationService.cancel_by_token_id(
                        token.id, "Random cancellation"
                    )
                    self.stdout.write(f"❌ Cancelled {token.patient_id}")

            # -------------------------
            # NO-SHOWS (10%)
            # -------------------------
            for token in Token.objects.filter(
                slot=slot, status="ALLOCATED"
            ):
                if random.random() < 0.1:
                    token.status = "NO_SHOW"
                    token.save()
                    self.stdout.write(f"🚫 No-show {token.patient_id}")

            # -------------------------
            # EMERGENCY (50% chance)
            # -------------------------
            if random.random() < 0.5:
                create_emergency_token(
                    patient_id=f"EMG_SIM_{slot.id}",
                    slot=slot
                )
                self.stdout.write("🚑 Emergency arrived")

            # -------------------------
            # CALL NEXT
            # -------------------------
            called = get_next_tokens_to_call(slot, count=5)
            self.stdout.write(
                f"📢 Calling {[t.patient_id for t in called]}"
            )

        self.stdout.write(
            self.style.SUCCESS("\n✅ OPD Day Simulation Completed\n")
        )
