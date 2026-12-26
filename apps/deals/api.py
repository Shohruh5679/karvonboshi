from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.permissions import IsVerifiedUser

from .models import Deal
from .services import transition_deal, visible_deals


class DealSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deal
        fields = [
            "id",
            "load",
            "customer",
            "carrier",
            "driver",
            "vehicle",
            "status",
            "agreed_price",
            "currency",
            "created_at",
        ]
        read_only_fields = ["customer", "carrier", "status"]


class DealViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DealSerializer
    permission_classes = [IsVerifiedUser]

    def get_queryset(self):
        return visible_deals(self.request.user)

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        deal = self.get_object()
        target = request.data.get("status")
        try:
            deal = transition_deal(deal=deal, target=target, actor=request.user, request=request)
        except (ValueError, PermissionError) as exc:
            return Response({"detail": str(exc)}, status=400 if isinstance(exc, ValueError) else 403)
        return Response(self.get_serializer(deal).data)
