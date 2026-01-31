from rest_framework import serializers
from opd.constants import PRIORITY_MAP

from opd.constants import TOKEN_SOURCE_CHOICES

class TokenCreateSerializer(serializers.Serializer):
    patient_id = serializers.CharField()
    slot_id = serializers.IntegerField()
    source = serializers.ChoiceField(choices=TOKEN_SOURCE_CHOICES)

from rest_framework import serializers
from opd.models import Doctor , Slot

class SlotCreateSerializer(serializers.Serializer):
    doctor_id = serializers.IntegerField()
    date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    max_capacity = serializers.IntegerField(min_value=1)

from rest_framework import serializers
from opd.models import Doctor

class DoctorCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    specialization = serializers.CharField(max_length=100)

class DoctorListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ["id", "name", "specialization", "is_active"]
from opd.models import Token

class SlotTokenListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Token
        fields = [
            "id",
            "patient_id",
            "source",
            "priority",
            "status",
            "created_at",
        ]
from rest_framework import serializers

class CancelByPatientSerializer(serializers.Serializer):
    patient_id = serializers.CharField()
    slot_id = serializers.IntegerField()
    reason = serializers.CharField(required=False, allow_blank=True)
from rest_framework import serializers
from opd.models import Slot


class DoctorSlotListSerializer(serializers.ModelSerializer):
    allocated = serializers.IntegerField(source="current_allocated", read_only=True)

    class Meta:
        model = Slot
        fields = [
            "id",
            "date",
            "start_time",
            "end_time",
            "max_capacity",
            "allocated",
        ]
from rest_framework import serializers


class DoctorDelaySerializer(serializers.Serializer):
    new_capacity = serializers.IntegerField(min_value=0)
