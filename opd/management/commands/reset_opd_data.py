from django.core.management.base import BaseCommand
from opd.models import Doctor, Slot, Token, OverflowToken


class Command(BaseCommand):
    help = "Reset all OPD data (doctors, slots, tokens, waitlist)"

    def handle(self, *args, **kwargs):
        OverflowToken.objects.all().delete()
        Token.objects.all().delete()
        Slot.objects.all().delete()
        Doctor.objects.all().delete()

        self.stdout.write(
            self.style.SUCCESS("✅ OPD database reset completed.")
        )
