from django.urls import path
from opd.views import CancelByPatientView, CreateTokenView, EmergencyTokenView, CancelTokenView, ListDoctorsView
from opd.views import ListSlotsView, CreateSlotView, SlotDetailView, SlotTokensView
from opd.views import CreateDoctorView, DoctorDetailView,ListDoctorsView
from opd.views import SlotSummaryView
from opd.views import DoctorSlotsView
from opd.views import CallNextPatientsView
from opd.views import DoctorDelayView
urlpatterns = [
    path("tokens/", CreateTokenView.as_view()),
    path("tokens/emergency/", EmergencyTokenView.as_view()),
    path("tokens/<int:token_id>/cancel/", CancelTokenView.as_view()),
        # Slot APIs
    path("slots/", ListSlotsView.as_view()),
    path("slots/create/", CreateSlotView.as_view()),
    path("slots/<int:slot_id>/", SlotDetailView.as_view()),
    path("doctors/", ListDoctorsView.as_view()),
    path("doctors/create/", CreateDoctorView.as_view()),
    path("doctors/<int:doctor_id>/", DoctorDetailView.as_view()),
    path("slots/<int:slot_id>/tokens/", SlotTokensView.as_view()),
    path(
        "doctors/<int:doctor_id>/slots/<int:slot_id>/summary/",
        SlotSummaryView.as_view()
    ),
    path("doctors/<int:doctor_id>/slots/", DoctorSlotsView.as_view()),
    path(
    "tokens/<int:token_id>/cancel/",
    CancelTokenView.as_view()
    ),
    path(
        "tokens/cancel-by-patient/",
        CancelByPatientView.as_view()
    ),
    path(
        "slots/<int:slot_id>/call-next/",
        CallNextPatientsView.as_view()
    ),
    path(
        "slots/<int:slot_id>/delay/",
        DoctorDelayView.as_view(),
        name="doctor-delay"
    ),

]
