from math import floor
from opd.models import Token
from opd.constants import  CALL_WEIGHT_MAP


def get_next_tokens_to_call(slot, count=1):
    called_tokens = []

    # 1️⃣ Emergency always first (FIFO)
    emergencies = Token.objects.filter(
        slot=slot,
        status="ALLOCATED",
        source="EMERGENCY"
    ).order_by("created_at")

    for t in emergencies:
        if len(called_tokens) >= count:
            return called_tokens
        called_tokens.append(t)

    remaining = count - len(called_tokens)
    if remaining <= 0:
        return called_tokens

    # 2️⃣ Build FIFO queues
    queues = {
        source: list(
            Token.objects.filter(
                slot=slot,
                status="ALLOCATED",
                source=source
            ).order_by("created_at")
        )
        for source in  CALL_WEIGHT_MAP
    }

    total_weight = sum( CALL_WEIGHT_MAP.values())

    # 3️⃣ Initial proportional allocation
    allocation_plan = {
        source: floor(( CALL_WEIGHT_MAP[source] / total_weight) * remaining)
        for source in  CALL_WEIGHT_MAP
    }

    # 4️⃣ Redistribute remainder
    allocated = sum(allocation_plan.values())
    remainder = remaining - allocated

    for source, _ in sorted(
        CALL_WEIGHT_MAP.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        if remainder <= 0:
            break
        allocation_plan[source] += 1
        remainder -= 1

    # 5️⃣ Pull tokens + redistribute unused slots
    unused_slots = 0

    for source, _ in sorted(
        CALL_WEIGHT_MAP.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        queue = queues[source]
        limit = allocation_plan[source]

        for _ in range(limit):
            if queue:
                called_tokens.append(queue.pop(0))
            else:
                unused_slots += 1

    # 6️⃣ Fill unused slots from any remaining queues
    if unused_slots > 0:
        for source in sorted(
            CALL_WEIGHT_MAP,
            key=lambda x:  CALL_WEIGHT_MAP[x],
            reverse=True
        ):
            queue = queues[source]
            while queue and unused_slots > 0:
                called_tokens.append(queue.pop(0))
                unused_slots -= 1

    return called_tokens
