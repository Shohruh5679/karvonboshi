from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, serializers, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.audit.services import record
from apps.common.permissions import IsObjectOwnerOrStaff, IsVerifiedOrReadOnly
from apps.common.transport import transport_catalog

from .models import Load, TruckAvailability
from .services import visible_loads, visible_trucks


@api_view(["GET"])
@permission_classes([AllowAny])
def transport_types(request):
    return Response(transport_catalog())


class LoadSerializer(serializers.ModelSerializer):
    body_type_display = serializers.CharField(source="get_body_type_display", read_only=True)

    class Meta:
        model = Load
        fields = [
            "id",
            "slug",
            "origin",
            "destination",
            "cargo_type",
            "weight_kg",
            "volume_m3",
            "body_type",
            "body_type_display",
            "pickup_date",
            "price",
            "currency",
            "payment_type",
            "notes",
            "status",
            "expires_at",
        ]
        read_only_fields = ["id", "slug", "status"]

    def validate_weight_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError("Og'irlik musbat bo'lishi kerak.")
        return value

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Narx musbat bo'lishi kerak.")
        return value

    def validate_volume_m3(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Hajm musbat bo'lishi kerak.")
        return value

    def validate_pickup_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("Yuklash sanasi o'tmishda bo'lishi mumkin emas.")
        return value

    def validate_expires_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Amal qilish muddati kelajakda bo'lishi kerak.")
        return value

    def create(self, validated_data):
        return Load.objects.create(owner=self.context["request"].user, **validated_data)


class TruckSerializer(serializers.ModelSerializer):
    body_type_display = serializers.CharField(source="get_body_type_display", read_only=True)

    class Meta:
        model = TruckAvailability
        fields = [
            "id",
            "slug",
            "origin",
            "destination",
            "available_date",
            "capacity_kg",
            "body_type",
            "body_type_display",
            "load_type",
            "active",
            "expires_at",
        ]


class LoadViewSet(viewsets.ModelViewSet):
    serializer_class = LoadSerializer
    permission_classes = [IsVerifiedOrReadOnly, IsObjectOwnerOrStaff]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["body_type", "cargo_type", "pickup_date"]
    search_fields = ["origin", "destination", "cargo_type"]

    @transaction.atomic
    def perform_create(self, serializer):
        load = serializer.save()
        record(actor=self.request.user, action="load_created", obj=load, request=self.request)

    @transaction.atomic
    def perform_update(self, serializer):
        load = Load.objects.select_for_update().get(pk=serializer.instance.pk)
        self.check_object_permissions(self.request, load)
        if load.status != Load.Status.OPEN or load.expires_at <= timezone.now():
            raise serializers.ValidationError("Faqat faol, ochiq yukni tahrirlash mumkin.")
        serializer.instance = load
        serializer.save()
        record(actor=self.request.user, action="load_updated", obj=load,
               organization=load.organization, request=self.request)

    @transaction.atomic
    def perform_destroy(self, instance):
        load = Load.objects.select_for_update().get(pk=instance.pk)
        self.check_object_permissions(self.request, load)
        if load.status != Load.Status.OPEN or hasattr(load, "deal"):
            raise serializers.ValidationError("Bitimga bog'langan yukni o'chirish mumkin emas.")
        record(actor=self.request.user, action="load_deleted", obj=load,
               organization=load.organization, request=self.request)
        load.delete()

    def get_queryset(self):
        if self.action == "list":
            return visible_loads().order_by("pickup_date", "pk")
        return Load.objects.select_related("owner", "organization")


class TruckAvailabilityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TruckSerializer
    permission_classes = [IsVerifiedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["body_type", "load_type", "available_date"]
    search_fields = ["origin", "destination"]

    def get_queryset(self):
        return visible_trucks().order_by("available_date", "pk")
