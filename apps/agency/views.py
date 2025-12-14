from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from django.db.models import Q
from apps.events.models import Event
from .permissions import IsAgencyUser
from .serializers import ArtistSerializer, PromoterSerializer

User = get_user_model()



# Common api_response 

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

def percentage_change(current, previous):
    if previous == 0:
        return 100 if current > 0 else 0
    return round(((current - previous) / previous) * 100)


# Dashboard (top cards + simple charts data)

class AgencyDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAgencyUser]

    def get(self, request):
        now = timezone.now()
        last_month = now - timezone.timedelta(days=30)

        # ---------------------------
        # MAIN VALUES
        # ---------------------------
        upcoming_events = Event.objects.filter(start_datetime__gte=now).count()
        completed_events = Event.objects.filter(status="completed").count()
        booking_requests = Event.objects.filter(status="pending").count()
        total_artists = User.objects.filter(role="artist").count()

        # ---------------------------
        # PREVIOUS MONTH VALUES
        # ---------------------------
        prev_upcoming = Event.objects.filter(
            start_datetime__gte=last_month,
            start_datetime__lt=now
        ).count()

        prev_completed = Event.objects.filter(
            updated_at__gte=last_month,
            updated_at__lt=now,
            status="completed"
        ).count()

        prev_booking = Event.objects.filter(
            updated_at__gte=last_month,
            updated_at__lt=now,
            status="pending"
        ).count()

        prev_artists = User.objects.filter(
            date_joined__gte=last_month,
            date_joined__lt=now,
            role="artist"
        ).count()

        # ---------------------------
        # PERCENT CALCULATION
        # ---------------------------
        upcoming_percent = percentage_change(upcoming_events, prev_upcoming)
        completed_percent = percentage_change(completed_events, prev_completed)
        booking_percent = percentage_change(booking_requests, prev_booking)
        artist_percent = percentage_change(total_artists, prev_artists)

        # ---------------------------
        # MONTHLY CHART (SALES)
        # ---------------------------
        from django.db.models.functions import TruncMonth
        from django.db.models import Sum

        monthly_revenue_qs = (
            Event.objects.filter(start_datetime__year=now.year)
            .annotate(month=TruncMonth("start_datetime"))
            .values("month")
            .annotate(total_sales=Sum("sales"))
            .order_by("month")
        )

        monthly_revenue = [
            {
                "month": item["month"].strftime("%Y-%m"),
                "total_sales": float(item["total_sales"] or 0),
            }
            for item in monthly_revenue_qs
        ]

        # FINAL RESPONSE STRUCTURE
        data = {
            "stats": {
                "upcoming_events": upcoming_events,
                "upcoming_percent": upcoming_percent,

                "events_completed": completed_events,
                "completed_percent": completed_percent,

                "booking_requests": booking_requests,
                "booking_percent": booking_percent,

                "total_artists": total_artists,
                "artist_percent": artist_percent,
            },
            "monthly_revenue": monthly_revenue,
        }

        return api_response(
            code=200,
            success=True,
            message="Dashboard data fetched successfully.",
            data=data,
        )



# ------------------------------------------------
# Artists CRUD
# ------------------------------------------------
class ArtistListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Agency + Promoter both can view artists
        search = request.query_params.get("search", "").strip()

        qs = User.objects.filter(role="artist")
        if search:
            from django.db.models import Q
            qs = qs.filter(
                Q(email__icontains=search) |
                Q(name__icontains=search)
            )

        qs = qs.order_by("-id")
        serializer = ArtistSerializer(qs, many=True)

        return api_response(
            200,
            True,
            "Artist list fetched successfully.",
            serializer.data
        )

    def post(self, request):
        # Only agency can create artist
        if request.user.role != "agency" and not request.user.is_superuser:
            return api_response(
                403,
                False,
                "Only agency can create artists.",
                http_status=403
            )

        serializer = ArtistSerializer(data=request.data)
        if not serializer.is_valid():
            return api_response(
                400,
                False,
                "Validation error.",
                {"errors": serializer.errors},
                http_status=400
            )

        artist = serializer.save()
        return api_response(
            201,
            True,
            "Artist created successfully.",
            ArtistSerializer(artist).data
        )



class ArtistDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_artist(self, artist_id):
        try:
            return User.objects.get(id=artist_id, role="artist")
        except User.DoesNotExist:
            raise NotFound("Artist not found.")

    def get(self, request, artist_id):
        # Agency + Promoter both can view
        if request.user.role not in ["agency", "promoter"]:
            return api_response(403, False, "Not allowed.")

        artist = self._get_artist(artist_id)
        serializer = ArtistSerializer(artist)

        return api_response(200, True, "Artist fetched successfully.", serializer.data)

    def put(self, request, artist_id):
        # Only agency can update
        if request.user.role != "agency":
            return api_response(403, False, "Only agency can update artists.")

        artist = self._get_artist(artist_id)
        serializer = ArtistSerializer(artist, data=request.data)
        if not serializer.is_valid():
            return api_response(
                400, False, "Validation error.", {"errors": serializer.errors}
            )

        artist = serializer.save()
        return api_response(200, True, "Artist updated successfully.", ArtistSerializer(artist).data)

    def delete(self, request, artist_id):
        # Only agency can delete
        if request.user.role != "agency":
            return api_response(403, False, "Only agency can delete artists.")

        artist = self._get_artist(artist_id)
        artist.delete()

        return api_response(200, True, "Artist deleted successfully.")



# ------------------------------------------------
# Promoters CRUD
# ------------------------------------------------
class PromoterListCreateView(APIView):


    permission_classes = [IsAuthenticated, IsAgencyUser]

    def get(self, request):
        search = request.query_params.get("search", "").strip()
        qs = User.objects.filter(role="promoter")

        if search:
            from django.db.models import Q

            q_filter = Q(email__icontains=search)
            for field in ["name", "full_name", "first_name", "username"]:
                try:
                    if field in {f.name for f in User._meta.get_fields()}:
                        q_filter |= Q(**{f"{field}__icontains": search})
                        break
                except Exception:
                    pass

            qs = qs.filter(q_filter)

        qs = qs.order_by("-id")
        serializer = PromoterSerializer(qs, many=True)

        return api_response(
            code=200,
            success=True,
            message="Promoter list fetched successfully.",
            data=serializer.data,
        )

    def post(self, request):
        serializer = PromoterSerializer(data=request.data)
        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        promoter = serializer.save()

        return api_response(
            code=201,
            success=True,
            message="Promoter created successfully.",
            data=PromoterSerializer(promoter).data,
            http_status=status.HTTP_201_CREATED,
        )


class PromoterDetailView(APIView):


    permission_classes = [IsAuthenticated, IsAgencyUser]

    def _get_promoter(self, promoter_id):
        try:
            return User.objects.get(id=promoter_id, role="promoter")
        except User.DoesNotExist:
            raise NotFound("Promoter not found.")

    def get(self, request, promoter_id):
        promoter = self._get_promoter(promoter_id)
        serializer = PromoterSerializer(promoter)
        return api_response(
            code=200,
            success=True,
            message="Promoter fetched successfully.",
            data=serializer.data,
        )

    def put(self, request, promoter_id):
        promoter = self._get_promoter(promoter_id)
        serializer = PromoterSerializer(promoter, data=request.data)
        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        promoter = serializer.save()
        return api_response(
            code=200,
            success=True,
            message="Promoter updated successfully.",
            data=PromoterSerializer(promoter).data,
        )

    def delete(self, request, promoter_id):
        promoter = self._get_promoter(promoter_id)
        promoter.delete()
        return api_response(
            code=200,
            success=True,
            message="Promoter deleted successfully.",
        )


#Filtering
class AgencyEventListView(APIView):
    permission_classes = [IsAuthenticated, IsAgencyUser]

    def get(self, request):
        search = request.query_params.get("search", "").strip()
        venue = request.query_params.get("venue", "").strip()
        status_filter = request.query_params.get("status", "").strip().lower()

        # NEW → Date Range Filters
        from_date = request.query_params.get("from_date", "").strip()
        to_date = request.query_params.get("to_date", "").strip()

        qs = Event.objects.all().select_related("artist", "promoter").order_by("-created_at")

        # -----------------------
        # SEARCH FILTER
        # -----------------------
        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(artist__first_name__icontains=search)
                | Q(artist__last_name__icontains=search)
                | Q(promoter__first_name__icontains=search)
                | Q(promoter__last_name__icontains=search)
                | Q(code__icontains=search)
            )

        # -----------------------
        # VENUE FILTER
        # -----------------------
        if venue:
            qs = qs.filter(venue_name__icontains=venue)

        # -----------------------
        # STATUS FILTER
        # -----------------------
        if status_filter:
            qs = qs.filter(status=status_filter)

        # -----------------------
        # DATE RANGE FILTER (FIXED)
        # -----------------------
        # DATE RANGE FILTER (robust version)
        if from_date and to_date:
            qs = qs.filter(
            start_datetime__date__gte=from_date,
            start_datetime__date__lte=to_date
    )
        elif from_date:
            qs = qs.filter(start_datetime__date__gte=from_date)
        elif to_date:
            qs = qs.filter(start_datetime__date__lte=to_date)


        # -----------------------
        # RESPONSE FORMAT
        # -----------------------
        data = []
        for e in qs:
            artist_name = f"{e.artist.first_name} {e.artist.last_name}".strip() if e.artist else ""
            promoter_name = f"{e.promoter.first_name} {e.promoter.last_name}".strip() if e.promoter else ""

            start = e.start_datetime.strftime("%Y-%m-%d %H:%M") if e.start_datetime else ""
            end = e.end_datetime.strftime("%Y-%m-%d %H:%M") if e.end_datetime else ""

            data.append({
                "id": str(e.id),
                "title": e.title,
                "code": e.code,
                "artist_name": artist_name,
                "promoter_name": promoter_name,
                "venue": e.venue_name,
                "date_time": f"{start} - {end}" if start else "",
                "sales": float(e.sales),
                "status": e.status,
            })

        return Response({
            "code": 200,
            "success": True,
            "message": "Event list fetched successfully.",
            "data": data,
        })







class AgencyEventByDateView(APIView):
    permission_classes = [IsAuthenticated, IsAgencyUser]

    def get(self, request):
        date = request.query_params.get("date")  # format: YYYY-MM-DD

        if not date:
            return Response({
                "code": 400,
                "success": False,
                "message": "date parameter is required.",
            })

        # match date range: start <= date <= end
        qs = Event.objects.filter(
            start_datetime__date=date
        ).select_related("artist", "promoter")

        data = []

        for e in qs:
            data.append({
                "id": str(e.id),
                "title": e.title,
                "artist_name": getattr(e.artist, "name", ""),
                "promoter_name": getattr(e.promoter, "name", ""),
                "time": f"{e.start_datetime.time()} - {e.end_datetime.time()}",
                "code": e.code,
            })

        return Response({
            "code": 200,
            "success": True,
            "message": "Events for selected date fetched.",
            "data": data
        })