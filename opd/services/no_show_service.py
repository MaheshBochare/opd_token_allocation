from django.utils import timezone
from django.db import transaction
from datetime import timedelta

from opd.models import Token, OverflowToken
from opd.services.tokenallocator import allocate_token


@transaction.atomic
def mark_no_shows(slot, grace_minutes=10):
    """
    Marks tokens as NO_SHOW if not checked in within grace period.
    """

    cutoff_time = timezone.now() - timedelta(minutes=grace_minutes)

    no_show_tokens = Token.objects.filter(
        slot=slot,
        status="ALLOCATED",
        checked_in_at__isnull=True,
        created_at__lte=cutoff_time
    )

    for token in no_show_tokens:
        token.status = "NO_SHOW"
        token.save()

        slot.current_allocated -= 1
        slot.save()

        # Promote from waitlist
        next_waiting = (
            OverflowToken.objects
            .filter(slot=slot)
            .select_related("token")
            .order_by("-token__priority", "queued_at")
            .first()
        )

        if next_waiting:
            allocate_token(slot, next_waiting.token)
            next_waiting.delete()
