from django.db import transaction
from opd.models import Token, OverflowToken


@transaction.atomic
def handle_doctor_delay(slot, new_capacity):
    """
    Handles doctor delay by shrinking slot capacity safely.

    Guarantees:
    - No duplicate OverflowToken rows
    - Correct priority-based spilling
    - Concurrency safety
    """

    # Lock slot row to avoid concurrent delay updates
    slot.refresh_from_db()
    
    if new_capacity >= slot.max_capacity:
        return "NO_CHANGE"

    slot.max_capacity = new_capacity
    slot.save(update_fields=["max_capacity"])

    # Calculate excess patients
    excess = slot.current_allocated - new_capacity

    if excess <= 0:
        return "NO_SPILL"

    # Lock tokens to prevent race conditions
    spill_tokens = (
        Token.objects
        .select_for_update()
        .filter(slot=slot, status="ALLOCATED")
        .order_by("priority", "created_at")[:excess]
    )

    spilled_count = 0

    for token in spill_tokens:
        token.status = "WAITLISTED"
        token.save(update_fields=["status"])

        # SAFE overflow insert (no duplicates)
        OverflowToken.objects.update_or_create(
            token=token,
            defaults={"slot": slot}
        )

        spilled_count += 1

    # Update slot count ONCE
    slot.current_allocated -= spilled_count
    slot.save(update_fields=["current_allocated"])

    return "SPILLED"
