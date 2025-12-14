from datetime import datetime

from django.utils import timezone
from django.db.models import Q, Count
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.events.models import Event
from apps.events.serializers import EventDetailSerializer
from .serializers import PromoterEventListSerializer



# Common helper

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


def ensure_promoter(user):
    
    return getattr(user, "role", None) == "promoter"



# 1. Dashboard stats (top cards + right sidebar er jonno)


class PromoterDashboardView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not ensure_promoter(user):
            return api_response(
                code=403,
                success=False,
                message="Only promoters can access this endpoint.",
                http_status=status.HTTP_403_FORBIDDEN,
            )

        now = timezone.now()

        base_qs = Event.objects.filter(promoter=user)

        total_events = base_qs.count()
        upcoming_events = base_qs.filter(
            start_datetime__gte=now,
            status__in=["pending", "confirmed"],
        ).count()
        completed_events = base_qs.filter(status="completed").count()
        pending_events = base_qs.filter(status="pending").count()
        cancelled_events = base_qs.filter(status="cancelled").count()

        total_artists = (
            base_qs.exclude(artist__isnull=True)
            .values("artist")
            .distinct()
            .count()
        )

        # Right side "Upcoming event" list – next 5
        upcoming_list_qs = (
            base_qs.filter(start_datetime__gte=now)
            .order_by("start_datetime")[:5]
        )
        upcoming_ser = PromoterEventListSerializer(upcoming_list_qs, many=True)

        data = {
            "cards": {
                "total_events": total_events,
                "upcoming_events": upcoming_events,
                "completed_events": completed_events,
                "pending_events": pending_events,
                "cancelled_events": cancelled_events,
                "total_artists": total_artists,
            },
            "upcoming_events": upcoming_ser.data,
        }

        return api_response(
            code=200,
            success=True,
            message="Promoter dashboard data fetched successfully.",
            data=data,
        )


# -----------------------------
# 2. Event list with filters
# -----------------------------

class PromoterEventListView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not ensure_promoter(user):
            return api_response(
                code=403,
                success=False,
                message="Only promoters can access this endpoint.",
                http_status=status.HTTP_403_FORBIDDEN,
            )

        qs = Event.objects.filter(promoter=user)

        # ---------- filters ----------
        search = request.query_params.get("search")
        status_param = request.query_params.get("status")
        venue = request.query_params.get("venue")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        ordering = request.query_params.get("ordering", "recent")

        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(code__icontains=search)
                | Q(venue_name__icontains=search)
                | Q(artist__first_name__icontains=search)
                | Q(artist__last_name__icontains=search)
                | Q(promoter__first_name__icontains=search)
                | Q(promoter__last_name__icontains=search)
            )

        if status_param and status_param != "all":
            qs = qs.filter(status=status_param)

        if venue:
            qs = qs.filter(venue_name__icontains=venue)

        # date range (filter by event start date)
        if date_from:
            try:
                dt_from = datetime.strptime(date_from, "%Y-%m-%d").date()
                qs = qs.filter(start_datetime__date__gte=dt_from)
            except ValueError:
                pass

        if date_to:
            try:
                dt_to = datetime.strptime(date_to, "%Y-%m-%d").date()
                qs = qs.filter(start_datetime__date__lte=dt_to)
            except ValueError:
                pass

        # ordering
        if ordering == "oldest":
            qs = qs.order_by("start_datetime")
        else:  # "recent" or anything else
            qs = qs.order_by("-start_datetime")

        serializer = PromoterEventListSerializer(qs, many=True)

        return api_response(
            code=200,
            success=True,
            message="Promoter events fetched successfully.",
            data={"events": serializer.data},
        )



# 3. Single event detail (READ ONLY shortcut)


class PromoterEventDetailView(APIView):


    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        user = request.user
        if not ensure_promoter(user):
            return api_response(
                code=403,
                success=False,
                message="Only promoters can access this endpoint.",
                http_status=status.HTTP_403_FORBIDDEN,
            )

        try:
            event = Event.objects.get(id=event_id, promoter=user)
        except Event.DoesNotExist:
            return api_response(
                code=404,
                success=False,
                message="Event not found.",
                http_status=status.HTTP_404_NOT_FOUND,
            )

        ser = EventDetailSerializer(event)
        return api_response(
            code=200,
            success=True,
            message="Event details fetched successfully.",
            data=ser.data,
        )
