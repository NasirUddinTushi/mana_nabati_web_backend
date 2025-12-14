from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied

from .models import (
    Event,
    RunningOrderStage,
    RunningOrderSlot,
    Rider,
    TravelInfo,
    TravelingMember,
    Guest,
    HotelDinner,
    TransportLeg,
    EventVenue,
    EventContacts,
)

from .serializers import (
    EventListSerializer,
    EventDetailSerializer,
    EventCreateSerializer,
    EventUpdateSerializer,

    RiderSerializer,
    TravelInfoSerializer,
    TravelingMemberSerializer,
    GuestSerializer,
    HotelDinnerSerializer,
    TransportLegSerializer,
    EventVenueSerializer,
    EventContactsSerializer,
    RunningOrderStageSerializer,
    RunningOrderSlotSerializer,
)


# Common helpers

def api_response(code: int, success: bool, message: str, data=None, http_status=None):

    if http_status is None:
        http_status = code

    payload = {
        "code": code,
        "success": success,
        "message": message,
    }
    if data is not None:
        payload["data"] = data

    return Response(payload, status=http_status)


def get_event_for_user(event_id, user):

    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        raise NotFound("Event not found.")

    # Superuser can see everything
    if getattr(user, "is_superuser", False):
        return event

    if user.role == "agency":
        if event.agency_id != user.id:
            raise PermissionDenied("You are not allowed to access this event.")
    elif user.role == "promoter":
        if event.promoter_id != user.id:
            raise PermissionDenied("You are not allowed to access this event.")
    elif user.role == "artist":
        if event.artist_id != user.id:
            raise PermissionDenied("You are not allowed to access this event.")
    else:
        raise PermissionDenied("You are not allowed to access this event.")

    return event


def ensure_agency_owner(event, user):
    if getattr(user, "is_superuser", False):
        return
    if user.role != "agency" or event.agency_id != user.id:
        raise PermissionDenied("Only agency can perform this action.")


def ensure_promoter_owner(event, user):
    if getattr(user, "is_superuser", False):
        return
    if user.role != "promoter" or event.promoter_id != user.id:
        raise PermissionDenied("Only promoter can perform this action.")


# -------------------------------------------------------------------
# Event List + Create
# -------------------------------------------------------------------

class EventListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if getattr(user, "is_superuser", False):
            qs = Event.objects.all()
        elif user.role == "agency":
            qs = Event.objects.filter(agency=user)
        elif user.role == "promoter":
            qs = Event.objects.filter(promoter=user)
        elif user.role == "artist":
            qs = Event.objects.filter(artist=user)
        else:
            qs = Event.objects.none()

        qs = qs.order_by("start_datetime")

        serializer = EventListSerializer(qs, many=True)
        return api_response(
            code=200,
            success=True,
            message="Event list fetched successfully.",
            data=serializer.data,
        )

    def post(self, request):

        user = request.user

        # Only agency (or superuser) can create event
        if not (getattr(user, "is_superuser", False) or user.role == "agency"):
            return api_response(
                code=403,
                success=False,
                message="Only agency can create events.",
                http_status=status.HTTP_403_FORBIDDEN,
            )

        serializer = EventCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        # serializer.create() already creates Event
        event = serializer.save()

        # Ensure agency field is set to current user if empty
        if event.agency_id is None and user.role == "agency":
            event.agency = user
            event.save(update_fields=["agency"])

        detail_ser = EventDetailSerializer(event)

        return api_response(
            code=201,
            success=True,
            message="Event created successfully.",
            data=detail_ser.data,
            http_status=status.HTTP_201_CREATED,
        )


# -------------------------------------------------------------------
# Event Detail + Update + Delete
# -------------------------------------------------------------------

class EventDetailView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
 
        event = get_event_for_user(event_id, request.user)

        # Basic event info
        event_data = EventDetailSerializer(event).data

        stages = event.stages.prefetch_related("slots")
        running_data = RunningOrderStageSerializer(stages, many=True).data


        # Rider
        rider_obj = getattr(event, "rider", None)
        rider_data = RiderSerializer(rider_obj).data if rider_obj else None

        # Travel info + members
        travel_obj = getattr(event, "travel_info", None)
        travel_data = TravelInfoSerializer(travel_obj).data if travel_obj else None

        members_qs = event.travel_members.all().order_by("created_at")
        members_data = TravelingMemberSerializer(members_qs, many=True).data

        # Guests
        guests_qs = event.guests.all().order_by("list_type", "name")
        guests_data = GuestSerializer(guests_qs, many=True).data

        # Hotel & Dinner
        hd_obj = getattr(event, "hotel_dinner", None)
        hd_data = HotelDinnerSerializer(hd_obj).data if hd_obj else None

        # Transportation
        legs_qs = event.transport_legs.all().order_by("leg_type")
        legs_data = TransportLegSerializer(legs_qs, many=True).data

        # Venue
        venue_obj = getattr(event, "venue", None)
        venue_data = EventVenueSerializer(venue_obj).data if venue_obj else None

        # Contacts
        contacts_obj = getattr(event, "contacts", None)
        contacts_data = EventContactsSerializer(contacts_obj).data if contacts_obj else None

        return api_response(
            code=200,
            success=True,
            message="Event details fetched successfully.",
            data={
                "event": event_data,
                "running_order": running_data,
                "rider": rider_data,
                "travel_info": travel_data,
                "travel_members": members_data,
                "guests": guests_data,
                "hotel_dinner": hd_data,
                "transport_legs": legs_data,
                "venue": venue_data,
                "contacts": contacts_data,
            },
        )

    def put(self, request, event_id):

        event = get_event_for_user(event_id, request.user)
        ensure_agency_owner(event, request.user)

        serializer = EventUpdateSerializer(
            event,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        event = serializer.save()
        detail_ser = EventDetailSerializer(event)

        return api_response(
            code=200,
            success=True,
            message="Event updated successfully.",
            data=detail_ser.data,
        )

    def delete(self, request, event_id):
   
        event = get_event_for_user(event_id, request.user)
        ensure_agency_owner(event, request.user)

        event.delete()

        return api_response(
            code=200,
            success=True,
            message="Event deleted successfully.",
        )


# Event Status Update (Agency Only)


class EventStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)

        # Only agency can update status
        ensure_agency_owner(event, request.user)

        new_status = request.data.get("status")

        if new_status not in ["pending", "confirmed", "cancelled"]:
            return api_response(400, False, "Invalid status value.")

        # If confirming → all steps must be completed
        if new_status == "confirmed":
            if not (
                event.running_order_complete and
                event.rider_complete and
                event.travel_complete and
                event.guest_list_complete and
                event.hotel_dinner_complete and
                event.transport_complete and
                event.venue_complete and
                event.contacts_complete
            ):
                return api_response(
                    400,
                    False,
                    "Cannot confirm event until all booking steps are completed."
                )

        event.status = new_status
        event.save(update_fields=["status"])

        return api_response(
            200,
            True,
            f"Event status updated to '{new_status}'."
        )


# -------------------------------------------------------------------
# 1. Running Order tab
# -------------------------------------------------------------------

class RunningOrderView(APIView):
    permission_classes = [IsAuthenticated]

   
    #  fetch all stages + slots

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        stages = event.stages.all()
        serializer = RunningOrderStageSerializer(stages, many=True)

        return api_response(
            200, True, "Running order fetched successfully.",
            {
                "stages": serializer.data,
                "running_order_complete": event.running_order_complete,
            },
        )

    # ------------------------------
    # PUT → create + update (both)
    # ------------------------------
    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        stages_data = request.data.get("stages", [])
        received_stage_ids = set()

        for stage_item in stages_data:
            stage_id = stage_item.get("id")

            # -------------------- CREATE NEW STAGE ------------------------
            if not stage_id:
                stage = RunningOrderStage.objects.create(
                    event=event,
                    stage_name=stage_item["stage_name"]
                )
            else:
                # -------------------- UPDATE EXISTING STAGE ----------------
                try:
                    stage = RunningOrderStage.objects.get(id=stage_id, event=event)
                except RunningOrderStage.DoesNotExist:
                    return api_response(404, False, "Stage not found.")

                stage.stage_name = stage_item["stage_name"]
                stage.save()

            received_stage_ids.add(str(stage.id))

            # -------------------- SLOTS ------------------------
            existing_slots = {str(s.id) for s in stage.slots.all()}
            received_slot_ids = set()

            for slot_item in stage_item.get("slots", []):
                slot_id = slot_item.get("id")

                # CREATE SLOT
                if not slot_id:
                    slot = RunningOrderSlot.objects.create(
                        stage=stage,
                        date=slot_item["date"],
                        time_from=slot_item["time_from"],
                        time_to=slot_item["time_to"],
                        artist_id=slot_item.get("artist")
                    )
                    received_slot_ids.add(str(slot.id))

                else:
                    # UPDATE SLOT
                    try:
                        slot = RunningOrderSlot.objects.get(id=slot_id, stage=stage)
                    except RunningOrderSlot.DoesNotExist:
                        return api_response(404, False, "Slot not found.")

                    slot.date = slot_item["date"]
                    slot.time_from = slot_item["time_from"]
                    slot.time_to = slot_item["time_to"]
                    slot.artist_id = slot_item.get("artist")
                    slot.save()
                    received_slot_ids.add(slot_id)

            

        

        # ---------------- SAVE COMPLETE FLAG ------------------
        complete_flag = request.data.get("running_order_complete")
        if isinstance(complete_flag, bool):
            event.running_order_complete = complete_flag
            event.save(update_fields=["running_order_complete"])

        return api_response(200, True, "Running order saved successfully.")




class RunningOrderDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, event_id):
        
        event = get_event_for_user(event_id, request.user)

        # Only promoter can delete running order items
        ensure_promoter_owner(event, request.user)

       
        stage_id = request.query_params.get("stage_id")
        slot_id = request.query_params.get("slot_id")

       
        # DELETE STAGE
        
        if stage_id:
            try:
                stage = RunningOrderStage.objects.get(id=stage_id, event=event)
            except RunningOrderStage.DoesNotExist:
                return api_response(
                    404, False, "Stage not found for this event."
                )

            stage.delete()  
            return api_response(
                200,
                True,
                "Stage deleted successfully."
            )

        
        # DELETE SLOT
        
        if slot_id:
            try:
                slot = RunningOrderSlot.objects.get(id=slot_id, stage__event=event)
            except RunningOrderSlot.DoesNotExist:
                return api_response(
                    404, False, "Slot not found for this event."
                )

            slot.delete()
            return api_response(
                200,
                True,
                "Slot deleted successfully."
            )

        
        # NO PARAM PROVIDED
       
        return api_response(
            400,
            False,
            "Please provide either stage_id or slot_id."
        )






# -------------------------------------------------------------------
# 2. Rider tab (Agency: files, Promoter: notes)
# -------------------------------------------------------------------

class RiderView(APIView):
    permission_classes = [IsAuthenticated]

    # ---------------------------------
    # GET → Fetch rider
    # ---------------------------------
    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        rider, _ = Rider.objects.get_or_create(event=event)

        serializer = RiderSerializer(rider)

        return api_response(
            code=200,
            success=True,
            message="Rider fetched successfully.",
            data={
                "rider": serializer.data,
                "rider_complete": event.rider_complete,
            },
        )

    # ---------------------------------
    # COMMON SAVE HANDLER
    # ---------------------------------
    def _save_rider(self, event, data, complete_flag, user):
        rider, _ = Rider.objects.get_or_create(event=event)

        serializer = RiderSerializer(rider, data=data, partial=True)
        if not serializer.is_valid():
            return None, serializer.errors

        validated = dict(serializer.validated_data)

        # ---------- ROLE BASED FIELD ACCESS ----------
        if getattr(user, "is_superuser", False):
            pass

        elif user.role == "promoter":
            validated.pop("hospitality_file", None)
            validated.pop("tech_file", None)

        elif user.role == "agency":
            validated.pop("hospitality_notes", None)
            validated.pop("tech_notes", None)

        else:
            raise PermissionDenied("You are not allowed to update rider.")
        # ---------------------------------------------

        for attr, value in validated.items():
            setattr(rider, attr, value)
        rider.save()

        # ✅ FIXED COMPLETE FLAG
        if complete_flag is not None:
            event.rider_complete = complete_flag
            event.save(update_fields=["rider_complete"])

        return True, None

    # ---------------------------------
    # POST → Create / Update rider
    # ---------------------------------
    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("rider", request.data)

        raw_flag = request.data.get("rider_complete")

        if isinstance(raw_flag, bool):
            complete_flag = raw_flag
        elif isinstance(raw_flag, str):
            complete_flag = raw_flag.lower() == "true"
        else:
            complete_flag = None

        ok, errors = self._save_rider(
            event=event,
            data=data,
            complete_flag=complete_flag,
            user=request.user,
        )

        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Rider created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    # ---------------------------------
    # PUT → Update rider
    # ---------------------------------
    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("rider", request.data)

        raw_flag = request.data.get("rider_complete")

        if isinstance(raw_flag, bool):
            complete_flag = raw_flag
        elif isinstance(raw_flag, str):
            complete_flag = raw_flag.lower() == "true"
        else:
            complete_flag = None

        ok, errors = self._save_rider(
            event=event,
            data=data,
            complete_flag=complete_flag,
            user=request.user,
        )

        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Rider updated successfully.",
        )

    # ---------------------------------
    # DELETE → Clear rider
    # ---------------------------------
    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)

        if not (
            getattr(request.user, "is_superuser", False)
            or request.user.role in ["agency", "promoter"]
        ):
            raise PermissionDenied("You are not allowed to clear rider.")

        Rider.objects.filter(event=event).delete()
        event.rider_complete = False
        event.save(update_fields=["rider_complete"])

        return api_response(
            code=200,
            success=True,
            message="Rider information cleared successfully.",
        )



# -------------------------------------------------------------------
# 3. Travel Information tab (Agency only)
# -------------------------------------------------------------------

class TravelInfoView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        info, _ = TravelInfo.objects.get_or_create(event=event)
        members = event.travel_members.all().order_by("created_at")

        info_ser = TravelInfoSerializer(info)
        members_ser = TravelingMemberSerializer(members, many=True)

        return api_response(
            code=200,
            success=True,
            message="Travel information fetched successfully.",
            data={
                "travel_info": info_ser.data,
                "travel_members": members_ser.data,
                "travel_complete": event.travel_complete,
            },
        )

    def _save_travel(self, event, info_data, members_data, complete_flag, user):
        # Agency only
        ensure_agency_owner(event, user)

        # Travel info
        info, _ = TravelInfo.objects.get_or_create(event=event)
        info_ser = TravelInfoSerializer(info, data=info_data, partial=True)
        if not info_ser.is_valid():
            return None, {"travel_info": info_ser.errors}
        info_ser.save()

        # Members
        members_ser = TravelingMemberSerializer(data=members_data, many=True)
        if not members_ser.is_valid():
            return None, {"travel_members": members_ser.errors}

        event.travel_members.all().delete()
        for item in members_ser.validated_data:
            TravelingMember.objects.create(event=event, **item)

        if isinstance(complete_flag, bool):
            event.travel_complete = complete_flag
            event.save(update_fields=["travel_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        info_data = request.data.get("travel_info", {})
        members_data = request.data.get("travel_members", [])
        complete_flag = request.data.get("travel_complete")

        ok, errors = self._save_travel(
            event, info_data, members_data, complete_flag, request.user
        )
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Travel information created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        info_data = request.data.get("travel_info", {})
        members_data = request.data.get("travel_members", [])
        complete_flag = request.data.get("travel_complete")

        ok, errors = self._save_travel(
            event, info_data, members_data, complete_flag, request.user
        )
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Travel information updated successfully.",
        )

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_agency_owner(event, request.user)

        TravelInfo.objects.filter(event=event).delete()
        event.travel_members.all().delete()
        event.travel_complete = False
        event.save(update_fields=["travel_complete"])

        return api_response(
            code=200,
            success=True,
            message="Travel information cleared successfully.",
        )


# -------------------------------------------------------------------
# 4. Guest List tab (Promoter)
# -------------------------------------------------------------------

class GuestListView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        guests = event.guests.all().order_by("list_type", "name")
        guests_ser = GuestSerializer(guests, many=True)

        data = {
            "allocations": {
                "aaa": event.alloc_aaa,
                "vip": event.alloc_vip,
                "ga": event.alloc_ga,
            },
            "guests": guests_ser.data,
            "guest_list_complete": event.guest_list_complete,
        }
        return api_response(
            code=200,
            success=True,
            message="Guest list fetched successfully.",
            data=data,
        )

    def _save_guests(self, event, allocations, guests_data, complete_flag, user):
        ensure_promoter_owner(event, user)

        # allocations
        event.alloc_aaa = allocations.get("aaa", event.alloc_aaa)
        event.alloc_vip = allocations.get("vip", event.alloc_vip)
        event.alloc_ga = allocations.get("ga", event.alloc_ga)
        event.save(update_fields=["alloc_aaa", "alloc_vip", "alloc_ga"])

        # guest list
        guests_ser = GuestSerializer(data=guests_data, many=True)
        if not guests_ser.is_valid():
            return None, guests_ser.errors

        event.guests.all().delete()
        for item in guests_ser.validated_data:
            Guest.objects.create(event=event, **item)

        if isinstance(complete_flag, bool):
            event.guest_list_complete = complete_flag
            event.save(update_fields=["guest_list_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)

        allocations = request.data.get("allocations", {})
        guests_data = request.data.get("guests", [])
        complete_flag = request.data.get("guest_list_complete")

        ok, errors = self._save_guests(
            event, allocations, guests_data, complete_flag, request.user
        )
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Guest list created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)

        allocations = request.data.get("allocations", {})
        guests_data = request.data.get("guests", [])
        complete_flag = request.data.get("guest_list_complete")

        ok, errors = self._save_guests(
            event, allocations, guests_data, complete_flag, request.user
        )
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Guest list updated successfully.",
        )

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        event.guests.all().delete()
        event.alloc_aaa = 0
        event.alloc_vip = 0
        event.alloc_ga = 0
        event.guest_list_complete = False
        event.save(
            update_fields=[
                "alloc_aaa",
                "alloc_vip",
                "alloc_ga",
                "guest_list_complete",
            ]
        )

        return api_response(
            code=200,
            success=True,
            message="Guest list cleared successfully.",
        )


# -------------------------------------------------------------------
# 5. Hotel & Dinner tab (Promoter)
# -------------------------------------------------------------------

class HotelDinnerView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        hd, _ = HotelDinner.objects.get_or_create(event=event)
        ser = HotelDinnerSerializer(hd)
        return api_response(
            code=200,
            success=True,
            message="Hotel & dinner fetched successfully.",
            data={
                "hotel_dinner": ser.data,
                "hotel_dinner_complete": event.hotel_dinner_complete,
            },
        )

    def _save_hotel_dinner(self, event, data, complete_flag, user):
        ensure_promoter_owner(event, user)

        hd, _ = HotelDinner.objects.get_or_create(event=event)
        ser = HotelDinnerSerializer(hd, data=data, partial=True)
        if not ser.is_valid():
            return None, ser.errors
        ser.save()

        if isinstance(complete_flag, bool):
            event.hotel_dinner_complete = complete_flag
            event.save(update_fields=["hotel_dinner_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("hotel_dinner", request.data)
        complete_flag = request.data.get("hotel_dinner_complete")

        ok, errors = self._save_hotel_dinner(event, data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Hotel & dinner created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("hotel_dinner", request.data)
        complete_flag = request.data.get("hotel_dinner_complete")

        ok, errors = self._save_hotel_dinner(event, data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Hotel & dinner updated successfully.",
        )

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        HotelDinner.objects.filter(event=event).delete()
        event.hotel_dinner_complete = False
        event.save(update_fields=["hotel_dinner_complete"])

        return api_response(
            code=200,
            success=True,
            message="Hotel & dinner information cleared successfully.",
        )


# -------------------------------------------------------------------
# 6. Transportation tab (Promoter)
# -------------------------------------------------------------------

class TransportationView(APIView):
 

    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        legs = event.transport_legs.all().order_by("leg_type")
        ser = TransportLegSerializer(legs, many=True)
        return api_response(
            code=200,
            success=True,
            message="Transportation fetched successfully.",
            data={
                "legs": ser.data,
                "transport_complete": event.transport_complete,
            },
        )

    def _save_transport(self, event, legs_data, complete_flag, user):
        ensure_promoter_owner(event, user)

        ser = TransportLegSerializer(data=legs_data, many=True)
        if not ser.is_valid():
            return None, ser.errors

        event.transport_legs.all().delete()
        for item in ser.validated_data:
            TransportLeg.objects.create(event=event, **item)

        if isinstance(complete_flag, bool):
            event.transport_complete = complete_flag
            event.save(update_fields=["transport_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        legs_data = request.data.get("legs", [])
        complete_flag = request.data.get("transport_complete")

        ok, errors = self._save_transport(event, legs_data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Transportation created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        legs_data = request.data.get("legs", [])
        complete_flag = request.data.get("transport_complete")

        ok, errors = self._save_transport(event, legs_data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Transportation updated successfully.",
        )

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        event.transport_legs.all().delete()
        event.transport_complete = False
        event.save(update_fields=["transport_complete"])

        return api_response(
            code=200,
            success=True,
            message="Transportation information cleared successfully.",
        )


# -------------------------------------------------------------------
# 7. Venue tab (Promoter)
# -------------------------------------------------------------------

class VenueView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        venue, _ = EventVenue.objects.get_or_create(
            event=event,
            defaults={"name": event.venue_name, "address": ""},
        )
        ser = EventVenueSerializer(venue)
        return api_response(
            code=200,
            success=True,
            message="Venue fetched successfully.",
            data={
                "venue": ser.data,
                "venue_complete": event.venue_complete,
            },
        )

    def _save_venue(self, event, data, complete_flag, user):
        ensure_promoter_owner(event, user)

        venue, _ = EventVenue.objects.get_or_create(
            event=event,
            defaults={"name": event.venue_name, "address": ""},
        )
        ser = EventVenueSerializer(venue, data=data, partial=True)
        if not ser.is_valid():
            return None, ser.errors

        ser.save()

        # --------------------------------------------------
        # AUTO UPDATE EVENT.VENUE_NAME
        # --------------------------------------------------
        if "name" in data:
            event.venue_name = data["name"]
            event.save(update_fields=["venue_name"])
        # --------------------------------------------------

        if isinstance(complete_flag, bool):
            event.venue_complete = complete_flag
            event.save(update_fields=["venue_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("venue", request.data)
        complete_flag = request.data.get("venue_complete")

        ok, errors = self._save_venue(event, data, complete_flag, request.user)
        if not ok:
            return api_response(400, False, "Validation error.", {"errors": errors})

        return api_response(201, True, "Venue created/updated successfully.")

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("venue", request.data)
        complete_flag = request.data.get("venue_complete")

        ok, errors = self._save_venue(event, data, complete_flag, request.user)
        if not ok:
            return api_response(400, False, "Validation error.", {"errors": errors})

        return api_response(200, True, "Venue updated successfully.")

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        EventVenue.objects.filter(event=event).delete()
        event.venue_complete = False
        event.save(update_fields=["venue_complete"])

        return api_response(200, True, "Venue information cleared successfully.")



# -------------------------------------------------------------------
# 8. Contacts tab (Promoter)
# -------------------------------------------------------------------

class ContactsView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        contacts, _ = EventContacts.objects.get_or_create(
            event=event,
            defaults={
                "promoter_name": "",
                "promoter_phone": "",
                "promoter_email": "",
            },
        )
        ser = EventContactsSerializer(contacts)
        return api_response(
            code=200,
            success=True,
            message="Contacts fetched successfully.",
            data={
                "contacts": ser.data,
                "contacts_complete": event.contacts_complete,
            },
        )

    def _save_contacts(self, event, data, complete_flag, user):
        ensure_promoter_owner(event, user)

        contacts, _ = EventContacts.objects.get_or_create(
            event=event,
            defaults={
                "promoter_name": "",
                "promoter_phone": "",
                "promoter_email": "",
            },
        )
        ser = EventContactsSerializer(contacts, data=data, partial=True)
        if not ser.is_valid():
            return None, ser.errors
        ser.save()

        if isinstance(complete_flag, bool):
            event.contacts_complete = complete_flag
            event.save(update_fields=["contacts_complete"])

        return True, None

    def post(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("contacts", request.data)
        complete_flag = request.data.get("contacts_complete")

        ok, errors = self._save_contacts(event, data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=201,
            success=True,
            message="Contacts created/updated successfully.",
            http_status=status.HTTP_201_CREATED,
        )

    def put(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        data = request.data.get("contacts", request.data)
        complete_flag = request.data.get("contacts_complete")

        ok, errors = self._save_contacts(event, data, complete_flag, request.user)
        if not ok:
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        return api_response(
            code=200,
            success=True,
            message="Contacts updated successfully.",
        )

    def delete(self, request, event_id):
        event = get_event_for_user(event_id, request.user)
        ensure_promoter_owner(event, request.user)

        EventContacts.objects.filter(event=event).delete()
        event.contacts_complete = False
        event.save(update_fields=["contacts_complete"])

        return api_response(
            code=200,
            success=True,
            message="Contacts information cleared successfully.",
        )
