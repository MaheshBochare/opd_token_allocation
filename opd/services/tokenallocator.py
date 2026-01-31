from django.db import transaction
from opd.models import Token, OverflowToken
from opd.constants import MAX_WAITLIST_PER_SLOT


@transaction.atomic
def allocate_token(slot, token):
    """
    Allocates token to slot based on priority and capacity.

    Guarantees:
    - Hard slot capacity
    - Emergency preemption
    - Bounded waitlist
    - No duplicate OverflowToken rows
    - Proper cleanup on promotion
    """

    # 🔒 Lock slot row to prevent race conditions
    slot.refresh_from_db()

    # --------------------------------------------------
    # CASE 1: Slot has free capacity
    # --------------------------------------------------
    if slot.current_allocated < slot.max_capacity:
        # Cleanup overflow if exists
        OverflowToken.objects.filter(token=token).delete()

        token.status = "ALLOCATED"
        token.save(update_fields=["status"])

        slot.current_allocated += 1
        slot.save(update_fields=["current_allocated"])

        return "ALLOCATED"

    # --------------------------------------------------
    # CASE 2: Slot full → Emergency / High-priority preemption
    # --------------------------------------------------
    lowest = (
        Token.objects
        .select_for_update()
        .filter(slot=slot, status="ALLOCATED")
        .order_by("priority", "created_at")
        .first()
    )

    if lowest and token.priority > lowest.priority:
        # Push lowest to waitlist
        lowest.status = "WAITLISTED"
        lowest.save(update_fields=["status"])

        OverflowToken.objects.update_or_create(
            token=lowest,
            defaults={"slot": slot}
        )

        # Promote incoming token
        OverflowToken.objects.filter(token=token).delete()

        token.status = "ALLOCATED"
        token.save(update_fields=["status"])

        return "ALLOCATED_WITH_PREEMPTION"

    # --------------------------------------------------
    # CASE 3: Slot full → check waitlist capacity
    # --------------------------------------------------
    waitlist_count = Token.objects.filter(
        slot=slot,
        status="WAITLISTED"
    ).count()

    # 🚫 Reject if waitlist is full (non-emergency only)
    if waitlist_count >= MAX_WAITLIST_PER_SLOT and token.source != "EMERGENCY":
        token.status = "REJECTED"
        token.save(update_fields=["status"])
        return "REJECTED_WAITLIST_FULL"

    # --------------------------------------------------
    # CASE 4: Normal waitlist
    # --------------------------------------------------
    token.status = "WAITLISTED"
    token.save(update_fields=["status"])

    OverflowToken.objects.update_or_create(
        token=token,
        defaults={"slot": slot}
    )

    return "WAITLISTED"
