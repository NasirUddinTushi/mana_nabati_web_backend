from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Q
from apps.events.models import Event
from .serializers import ArtistEventListSerializer, ArtistEventDetailSerializer


# ----------------------------------------------------
# COMMON RESPONSE (Placed inside this views.py)
# ----------------------------------------------------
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


# ----------------------------------------------------
# ARTIST — EVENT LIST VIEW
# ----------------------------------------------------
class ArtistEventListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != "artist":
            return api_response(403, False, "Not allowed for this user.")

        qs = Event.objects.filter(artist=request.user).order_by("start_datetime")

        # ----------- DATE FILTER (YYYY-MM) -----------
        date = request.query_params.get("date")
        if date:
            try:
                year, month = date.split("-")
                qs = qs.filter(
                    start_datetime__year=int(year),
                    start_datetime__month=int(month)
                )
            except:
                return api_response(400, False, "Invalid date format. Use YYYY-MM.")

        # ----------- SEARCH FILTER -----------
        search = request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(venue__icontains=search) |
                Q(promoter__first_name__icontains=search)
            )

        serializer = ArtistEventListSerializer(qs, many=True)

        return api_response(
            200,
            True,
            "Artist events fetched successfully.",
            serializer.data
        )


# ----------------------------------------------------
# ARTIST — EVENT DETAIL VIEW
# ----------------------------------------------------
class ArtistEventDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id, artist=request.user)
        except Event.DoesNotExist:
            return api_response(404, False, "Event not found.")

        serializer = ArtistEventDetailSerializer(event)

        return api_response(
            200,
            True,
            "Event details loaded.",
            serializer.data
        )


# ----------------------------------------------------
# ARTIST — AI ASSISTANT
# ----------------------------------------------------
class ArtistAssistantView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        message = request.data.get("message", "").strip()

        if not message:
            return api_response(400, False, "Message is required.")

        msg_lower = message.lower()

        # ----------- FLIGHT INFO LOGIC -----------
        if "flight" in msg_lower or "travel" in msg_lower:
            next_event = Event.objects.filter(
                artist=request.user,
                start_datetime__gte=timezone.now()
            ).first()

            if next_event and hasattr(next_event, "travelinfo"):
                t = next_event.travelinfo

                reply = (
                    f"Your next flight is {t.travel_in_flight_no} "
                    f"from {t.travel_in_from} to {t.travel_in_to} "
                    f"at {t.travel_in_time}."
                )

                return api_response(
                    200,
                    True,
                    "AI reply generated.",
                    {"reply": reply}
                )

        # ----------- DEFAULT REPLY -----------
        return api_response(
            200,
            True,
            "AI reply generated.",
            {
                "reply": "I'm here to help! Ask me about your travel, event schedule, or hotel info."
            }
        )
