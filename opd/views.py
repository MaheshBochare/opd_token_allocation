from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import transaction

from opd.models import Slot, Token, OverflowToken
from opd.serializers import DoctorListSerializer, TokenCreateSerializer
from opd.constants import PRIORITY_MAP
from opd.services.tokenallocator import allocate_token

class CreateTokenView(APIView):

    @transaction.atomic
    def post(self, request):
        serializer = TokenCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        slot = Slot.objects.select_for_update().get(
            id=serializer.validated_data["slot_id"]
        )

        source = serializer.validated_data["source"]
        priority = PRIORITY_MAP[source]

        token = Token.objects.create(
            patient_id=serializer.validated_data["patient_id"],
            slot=slot,
            source=source,
            priority=priority,
            status="REQUESTED"
        )

        result = allocate_token(slot, token)

        return Response({
            "token_id": token.id,
            "status": result
        })
class EmergencyTokenView(APIView):

    @transaction.atomic
    def post(self, request):
        slot = Slot.objects.select_for_update().get(
            id=request.data["slot_id"]
        )

        token = Token.objects.create(
            patient_id=request.data["patient_id"],
            slot=slot,
            source="EMERGENCY",
            priority=100,
            status="REQUESTED"
        )

        result = allocate_token(slot, token)

        return Response({
            "token_id": token.id,
            "status": result
        })
class CancelTokenView(APIView):

    @transaction.atomic
    def post(self, request, token_id):
        token = Token.objects.select_for_update().get(id=token_id)

        if token.status != "ALLOCATED":
            return Response({"error": "Invalid state"}, status=400)

        token.status = "CANCELLED"
        token.save()

        slot = token.slot
        slot.current_allocated -= 1
        slot.save()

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

        return Response({"status": "CANCELLED"})

from django.shortcuts import get_object_or_404
from opd.models import Slot, Doctor
from opd.serializers import SlotCreateSerializer

class CreateSlotView(APIView):

    def post(self, request):
        serializer = SlotCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        doctor = get_object_or_404(
            Doctor,
            id=serializer.validated_data["doctor_id"]
        )

        slot = Slot.objects.create(
            doctor=doctor,
            date=serializer.validated_data["date"],
            start_time=serializer.validated_data["start_time"],
            end_time=serializer.validated_data["end_time"],
            max_capacity=serializer.validated_data["max_capacity"]
        )

        return Response({
            "slot_id": slot.id,
            "doctor": doctor.name,
            "date": slot.date,
            "time": f"{slot.start_time} - {slot.end_time}",
            "max_capacity": slot.max_capacity
        })
class ListSlotsView(APIView):

    def get(self, request):
        slots = Slot.objects.select_related("doctor").all()

        data = []
        for slot in slots:
            data.append({
                "slot_id": slot.id,
                "doctor": slot.doctor.name,
                "date": slot.date,
                "time": f"{slot.start_time} - {slot.end_time}",
                "max_capacity": slot.max_capacity,
                "allocated": slot.current_allocated
            })

        return Response(data)
from opd.models import Token, OverflowToken

class SlotDetailView(APIView):

    def get(self, request, slot_id):
        slot = get_object_or_404(Slot, id=slot_id)

        allocated = Token.objects.filter(
            slot=slot,
            status="ALLOCATED"
        ).count()

        waitlisted = OverflowToken.objects.filter(
            slot=slot
        ).count()

        return Response({
            "slot_id": slot.id,
            "doctor": slot.doctor.name,
            "date": slot.date,
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "max_capacity": slot.max_capacity,
            "allocated": allocated,
            "waitlisted": waitlisted
        })
from opd.serializers import DoctorCreateSerializer
from opd.models import Doctor

class CreateDoctorView(APIView):

    def post(self, request):
        serializer = DoctorCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        doctor = Doctor.objects.create(
            name=serializer.validated_data["name"],
            specialization=serializer.validated_data["specialization"]
        )

        return Response({
            "doctor_id": doctor.id,
            "name": doctor.name,
            "specialization": doctor.specialization
        })
class ListDoctorsView(APIView):

    def get(self, request):
        doctors = Doctor.objects.filter(is_active=True)

        serializer = DoctorListSerializer(doctors, many=True)
        return Response(serializer.data)
from django.shortcuts import get_object_or_404

class DoctorDetailView(APIView):

    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, id=doctor_id)

        return Response({
            "doctor_id": doctor.id,
            "name": doctor.name,
            "specialization": doctor.specialization,
            "is_active": doctor.is_active
        })
from opd.models import Slot, Token
from opd.serializers import SlotTokenListSerializer

class SlotTokensView(APIView):

    def get(self, request, slot_id):
        slot = get_object_or_404(Slot, id=slot_id)

        tokens = Token.objects.filter(
            slot=slot
        ).order_by(
            "-priority", "created_at"
        )

        serializer = SlotTokenListSerializer(tokens, many=True)

        return Response({
            "slot_id": slot.id,
            "doctor": slot.doctor.name,
            "date": slot.date,
            "time": f"{slot.start_time} - {slot.end_time}",
            "tokens": serializer.data
        })
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response

from opd.models import Doctor, Slot, Token, OverflowToken
from django.db import models



class SlotSummaryView(APIView):

    def get(self, request, doctor_id, slot_id):
        doctor = get_object_or_404(
            Doctor,
            id=doctor_id,
            is_active=True
        )

        slot = get_object_or_404(
            Slot,
            id=slot_id,
            doctor=doctor
        )

        allocated_tokens = Token.objects.filter(
            slot=slot,
            status="ALLOCATED"
        )

        waitlisted_tokens = OverflowToken.objects.filter(
            slot=slot
        ).select_related("token")

        # Priority-wise breakdown
        priority_breakdown = (
            allocated_tokens
            .values("source")
            .order_by("source")
            .annotate(count=models.Count("id"))
        )

        emergency_count = allocated_tokens.filter(
            source="EMERGENCY"
        ).count()

        return Response({
            "doctor": {
                "id": doctor.id,
                "name": doctor.name,
                "specialization": doctor.specialization
            },
            "slot": {
                "id": slot.id,
                "date": slot.date,
                "start_time": slot.start_time,
                "end_time": slot.end_time,
                "max_capacity": slot.max_capacity,
                "allocated": slot.current_allocated,
                "available_capacity": slot.max_capacity - slot.current_allocated,
                "is_full": slot.current_allocated >= slot.max_capacity
            },
            "summary": {
                "allocated_tokens": allocated_tokens.count(),
                "waitlisted_tokens": waitlisted_tokens.count(),
                "emergency_tokens": emergency_count,
                "priority_distribution": list(priority_breakdown)
            }
        })
from opd.services.token_cancellation import TokenCancellationService

class CancelTokenView(APIView):

    def post(self, request, token_id):
        reason = request.data.get("reason")

        result = TokenCancellationService.cancel_by_token_id(
            token_id=token_id,
            reason=reason
        )

        return Response({
            "token_id": token_id,
            "status": result
        })
from opd.serializers import CancelByPatientSerializer

class CancelByPatientView(APIView):

    def post(self, request):
        serializer = CancelByPatientSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = TokenCancellationService.cancel_by_patient_id(
            patient_id=serializer.validated_data["patient_id"],
            slot_id=serializer.validated_data["slot_id"],
            reason=serializer.validated_data.get("reason")
        )

        return Response({
            "patient_id": serializer.validated_data["patient_id"],
            "slot_id": serializer.validated_data["slot_id"],
            "status": result
        })
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from opd.models import Doctor, Slot
from opd.serializers import DoctorSlotListSerializer
from opd.services.doctor_delay_service import handle_doctor_delay


class DoctorSlotsView(APIView):

    def get(self, request, doctor_id):
        doctor = get_object_or_404(
            Doctor,
            id=doctor_id,
            is_active=True
        )

        # 👇 query param, not serializer field
        date_param = request.query_params.get("date")

        slots = Slot.objects.filter(doctor=doctor)

        if date_param:
            slots = slots.filter(date=date_param)

        serializer = DoctorSlotListSerializer(slots, many=True)

        return Response({
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "slots": serializer.data
        })
class DoctorDelayView(APIView):

    def post(self, request, slot_id):
        new_capacity = request.data.get("new_capacity")

        slot = get_object_or_404(Slot, id=slot_id)

        result = handle_doctor_delay(slot, new_capacity)

        return Response({
            "slot_id": slot.id,
            "status": result,
            "new_capacity": new_capacity
        })
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from opd.models import Slot
from opd.services.emergency_service import allocate_emergency_token


class EmergencyTokenView(APIView):

    def post(self, request):
        patient_id = request.data.get("patient_id")
        slot_id = request.data.get("slot_id")

        slot = get_object_or_404(Slot, id=slot_id)

        token, status = allocate_emergency_token(
            slot=slot,
            patient_id=patient_id
        )

        return Response({
            "token_id": token.id,
            "patient_id": patient_id,
            "status": status,
            "priority": token.priority
        })
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction

from opd.models import Slot, Token
from opd.services.token_calling_service import get_next_tokens_to_call


class CallNextPatientsView(APIView):
    """
    Calls the next N patients for a slot using
    ratio-based weighted scheduling.
    """

    @transaction.atomic
    def post(self, request, slot_id):
        # Number of patients to call
        count = int(request.data.get("count", 1))

        # Lock slot row to avoid concurrent calls
        slot = get_object_or_404(
            Slot.objects.select_for_update(),
            id=slot_id
        )

        # Get next tokens to call
        tokens = get_next_tokens_to_call(slot, count=count)

        called_patients = []

        for token in tokens:
            # Safety check (idempotency)
            if token.status != "ALLOCATED":
                continue

            token.status = "CALLED"
            token.save(update_fields=["status"])

            called_patients.append({
                "token_id": token.id,
                "patient_id": token.patient_id,
                "source": token.source,
                "priority": token.priority
            })

        return Response({
            "slot_id": slot.id,
            "called_count": len(called_patients),
            "patients": called_patients
        })
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from opd.models import Slot
from opd.serializers import DoctorDelaySerializer
from opd.services.doctor_delay_service import handle_doctor_delay


class DoctorDelayView(APIView):
    """
    Handles doctor delay by reducing slot capacity
    and spilling excess allocated tokens.
    """

    def post(self, request, slot_id):
        serializer = DoctorDelaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_capacity = serializer.validated_data["new_capacity"]

        try:
            slot = Slot.objects.get(id=slot_id)
        except Slot.DoesNotExist:
            return Response(
                {"error": "Slot not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        result = handle_doctor_delay(slot, new_capacity)

        return Response(
            {
                "slot_id": slot.id,
                "new_capacity": new_capacity,
                "result": result
            },
            status=status.HTTP_200_OK
        )
