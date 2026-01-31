TOKEN_SOURCE_CHOICES = [
    ("EMERGENCY", "Emergency"),
    ("PAID", "Paid Priority"),
    ("FOLLOW_UP", "Follow-up"),
    ("ONLINE", "Online"),
    ("WALK_IN", "Walk-in"),
]
# HARD business rule
MAX_WAITLIST_PER_SLOT = 30

PRIORITY_MAP = {
    "EMERGENCY": 100,
    "PAID": 80,
    "FOLLOW_UP": 60,
    "ONLINE": 40,
    "WALK_IN": 20,
}
CALL_WEIGHT_MAP = {
    "PAID": 8,
    "FOLLOW_UP": 6,
    "ONLINE": 4,
    "WALK_IN": 2,
}

