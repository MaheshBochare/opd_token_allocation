1. Introduction

This project implements an OPD (Out-Patient Department) Token Allocation Engine using Django and Django REST Framework.
The system manages patient tokens for doctors operating in fixed time slots, while handling real-world OPD challenges such as:

Limited slot capacity

Multiple patient entry sources

Emergency insertions

Cancellations and no-shows

Doctor delays

Fair patient calling

The solution is designed as a robust API-based backend service with strong transactional guarantees and automated reallocation.

2. Problem Statement

Doctors operate OPDs in fixed time slots (e.g., 9–10 AM, 10–11 AM), each having a maximum patient capacity.
Patients can arrive from multiple sources:

Online booking

Walk-in (OPD desk)

Paid priority patients

Follow-up patients

Emergency patients

In real-world scenarios, OPDs face:

Patient cancellations

No-shows

Emergency arrivals

Doctor delays that reduce capacity

The challenge is to allocate tokens dynamically while ensuring:

Slot capacity is never violated

Emergency patients are never blocked

Fairness is maintained across patient types

The system remains safe under concurrent usage

3. System Objectives

The system is designed to:

✅ Enforce per-slot hard limits

✅ Dynamically reallocate tokens when conditions change

✅ Prioritize patients based on source and urgency

✅ Handle cancellations, no-shows, emergencies, and doctor delays

✅ Expose all functionality via REST APIs

✅ Maintain consistency using transactional guarantees
4. High Level Architecture
Client (Browser / OPD Desk / App)
            ↓
Django REST Views (API Layer)
            ↓
Service Layer (Business Logic)
            ↓
Database (SQLite / PostgreSQL)

Key Design Principle
All business rules are implemented in the service layer, not inside views.
Views only handle request validation and response formatting

5. Data Model
5.1 Doctor
Doctor
- id
- name
- specialization
- is_active
- created_at

5.2 Slot
Slot
- id
- doctor_id (FK)
- date
- start_time
- end_time
- max_capacity
- current_allocated

5.3 Token
Token
- id
- patient_id
- slot_id (FK)
- source
- priority
- status (ALLOCATED, WAITLISTED, CANCELLED, NO_SHOW)
- created_at
- checked_in_at

5.4 OverflowToken (Waitlist)
OverflowToken
- token_id (OneToOne)
- slot_id (FK)
- queued_at

6. API Design (Endpoints)
Doctor APIs
Method	Endpoint	Description
POST	/api/doctors/	Create a doctor
GET	/api/doctors/	List all doctors
Slot APIs
Method	Endpoint	Description
POST	/api/slots/create/	Create a slot
GET	/api/doctors/{doctor_id}/slots/	List doctor slots
GET	/api/slots/{slot_id}/summary/	Slot allocation summary
POST	/api/slots/{slot_id}/delay/	Handle doctor delay
Token APIs
Method	Endpoint	Description
POST	/api/tokens/	Create token
POST	/api/tokens/emergency/	Emergency token
POST	/api/tokens/{token_id}/cancel/	Cancel by token ID
POST	/api/tokens/cancel-by-patient/	Cancel by patient ID
GET	/api/slots/{slot_id}/tokens/	List slot tokens
POST	/api/slots/{slot_id}/call-next/	Call next patients

7. Token Sources & Prioritization Logic
Priority Mapping
PRIORITY_MAP = {
    "EMERGENCY": 100,
    "PAID": 80,
    "FOLLOW_UP": 60,
    "ONLINE": 40,
    "WALK_IN": 20,
}

Rules

Higher numeric value = higher priority

Emergency patients always have the highest priority

Preemption occurs only when incoming priority is higher

8. Token Allocation Algorithm (Core Logic)
Case 1: Slot Has Free Capacity

Token is marked ALLOCATED

current_allocated is incremented

Case 2: Slot Is Full

Find the lowest-priority allocated token

If incoming token priority is higher:

Lowest-priority token → WAITLISTED

Incoming token → ALLOCATED

Otherwise:

Incoming token → WAITLISTED

Case 3: Emergency Token

Always accepted

Preempts the lowest-priority allocated token if needed

All operations are wrapped inside transaction.atomic() to prevent race conditions.

7. Token Sources & Prioritization Logic
Priority Mapping
PRIORITY_MAP = {
    "EMERGENCY": 100,
    "PAID": 80,
    "FOLLOW_UP": 60,
    "ONLINE": 40,
    "WALK_IN": 20,
}

Rules

Higher numeric value = higher priority

Emergency patients always have the highest priority

Preemption occurs only when incoming priority is higher

8. Token Allocation Algorithm (Core Logic)
Case 1: Slot Has Free Capacity

Token is marked ALLOCATED

current_allocated is incremented

Case 2: Slot Is Full

Find the lowest-priority allocated token

If incoming token priority is higher:

Lowest-priority token → WAITLISTED

Incoming token → ALLOCATED

Otherwise:

Incoming token → WAITLISTED

Case 3: Emergency Token

Always accepted

Preempts the lowest-priority allocated token if needed

All operations are wrapped inside transaction.atomic() to prevent race conditions.

10. Fair Patient Calling (Ratio-Based)

Emergency patients are always called first.

Remaining calls are distributed proportionally using weights:

CALL_WEIGHTS = {
    "PAID": 3,
    "FOLLOW_UP": 3,
    "ONLINE": 2,
    "WALK_IN": 2,
}


FIFO order is preserved within each category to ensure fairness.

11. Edge Cases Handling
Scenario	Handling
Slot overflow	Extra patients waitlisted
Patient cancellation	Automatic waitlist promotion
No-show	Slot freed and reallocated
Doctor delay	Capacity reduced with spillover
Emergency arrival	Preemption applied
Concurrent requests	Transactions + row locking

12. Failure Handling
Validation Errors

Missing or invalid data → 400 Bad Request

Resource Errors

Invalid slot/token/doctor → 404 Not Found

Method Errors

Unsupported HTTP method → 405 Method Not Allowed

System Safety

Atomic transactions prevent partial updates

Slot capacity invariants are always preserved

Emergency patients are never blocked

13. Simulation of One OPD Day (3 Doctors)
Setup

3 doctors

Each doctor has 1 slot

Slot capacity = 10

12 patients per slot

Simulation Flow

First 10 patients allocated

2 patients waitlisted

Emergency patient arrives → preemption

One patient cancels → waitlist promotion

One no-show → waitlist promotion

Doctor delay reduces capacity → spillover

Call-next API selects patients fairly

Outcome

Capacity never exceeded

Emergencies handled instantly

Automatic reallocation

No manual intervention

13. Simulation of One OPD Day (3 Doctors)
Setup

3 doctors

Each doctor has 1 slot

Slot capacity = 10

12 patients per slot

Simulation Flow

First 10 patients allocated

2 patients waitlisted

Emergency patient arrives → preemption

One patient cancels → waitlist promotion

One no-show → waitlist promotion

Doctor delay reduces capacity → spillover

Call-next API selects patients fairly

Outcome

Capacity never exceeded

Emergencies handled instantly

Automatic reallocation

No manual intervention

15. Conclusion

The OPD Token Allocation Engine accurately models real-world OPD behavior while enforcing strict capacity limits, supporting emergencies, and maintaining fairness.
The system is modular, testable, and production-ready.

15. Conclusion

The OPD Token Allocation Engine accurately models real-world OPD behavior while enforcing strict capacity limits, supporting emergencies, and maintaining fairness.
The system is modular, testable, and production-ready.