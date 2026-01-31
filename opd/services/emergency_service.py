from django.db import transaction
from opd.models import Token, OverflowToken
from opd.services.tokenallocator import allocate_token


@transaction.atomic
def allocate_emergency_token(slot, patient_id):
    """
    Always allocates emergency token.
    Preempts lowest-priority allocated token if slot is full.
    """

    emergency_token = Token.objects.create(
        patient_id=patient_id,
        slot=slot,
        source="EMERGENCY",
        priority=100,
        status="REQUESTED"
    )

    # Reuse core allocation logic
    result = allocate_token(slot, emergency_token)

    return emergency_token, result
