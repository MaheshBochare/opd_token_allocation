from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from opd.models import Token, OverflowToken
from opd.services.tokenallocator import allocate_token


class TokenCancellationService:
    """
    Handles token cancellation by token_id or patient_id.
    """

    @staticmethod
    @transaction.atomic
    def cancel_by_token_id(token_id, reason=None):
        token = get_object_or_404(Token, id=token_id)
        return TokenCancellationService._cancel(token, reason)

    @staticmethod
    @transaction.atomic
    def cancel_by_patient_id(patient_id, slot_id, reason=None):
        token = get_object_or_404(
            Token,
            patient_id=patient_id,
            slot_id=slot_id,
            status__in=["ALLOCATED", "WAITLISTED"]
        )
        return TokenCancellationService._cancel(token, reason)

    @staticmethod
    def _cancel(token, reason=None):
        # Idempotent check
        if token.status in ["CANCELLED", "COMPLETED"]:
            return "ALREADY_CANCELLED"

        slot = token.slot

        # Free capacity if allocated
        if token.status == "ALLOCATED":
            slot.current_allocated -= 1
            slot.save()

        token.status = "CANCELLED"
        token.cancellation_reason = reason
        token.cancelled_at = timezone.now()
        token.save()

        # Reallocate from waitlist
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

        return "CANCELLED"
