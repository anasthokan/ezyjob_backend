from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.applications.models import Application
from apps.core.exceptions import NotFoundError
from apps.core.query import query_get
from apps.core.responses import created_response, success_response
from apps.offers.models import Offer, OfferComponent


class OfferSerializer(serializers.ModelSerializer):
    application_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    total_compensation = serializers.IntegerField(read_only=True)

    class Meta:
        model = Offer
        fields = (
            "public_id",
            "application_id",
            "company_name",
            "role",
            "currency",
            "base_salary",
            "offer_date",
            "expiration_date",
            "notes",
            "status",
            "total_compensation",
            "created_at",
        )

    def create(self, validated_data):
        application_id = validated_data.pop("application_id", None)
        user = validated_data.pop("user")
        offer = Offer(user=user, **validated_data)
        if application_id:
            offer.application = Application.objects.filter(
                user=user, public_id=application_id
            ).first()
        offer.save()
        return offer


class ComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferComponent
        fields = ("public_id", "type", "amount", "currency", "period", "notes")


class CompareSerializer(serializers.Serializer):
    offer_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)


def _offer(user, public_id) -> Offer:
    obj = Offer.objects.filter(user=user, public_id=public_id).first()
    if obj is None:
        raise NotFoundError("Offer not found.")
    return obj


class OfferListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Offers"])
    def get(self, request):
        items = Offer.objects.filter(user=request.user)
        return success_response(
            data=OfferSerializer(items, many=True).data, message="Offers retrieved."
        )

    @extend_schema(tags=["Offers"], request=OfferSerializer)
    def post(self, request):
        serializer = OfferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class OfferCompareView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Offers"], request=CompareSerializer)
    def post(self, request):
        serializer = CompareSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        offers = Offer.objects.filter(
            user=request.user, public_id__in=serializer.validated_data["offer_ids"]
        )
        rows = [
            {
                **OfferSerializer(offer).data,
                "components": ComponentSerializer(offer.components.all(), many=True).data,
            }
            for offer in offers
        ]
        winner = max(rows, key=lambda item: item.get("total_compensation") or 0, default=None)
        return success_response(
            data={"offers": rows, "highest_total": winner},
            message="Offers compared.",
        )


class OfferDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Offers"])
    def get(self, request, public_id):
        offer = _offer(request.user, public_id)
        data = OfferSerializer(offer).data
        data["components"] = ComponentSerializer(offer.components.all(), many=True).data
        return success_response(data=data, message="Offer retrieved.")

    @extend_schema(tags=["Offers"], request=OfferSerializer)
    def patch(self, request, public_id):
        serializer = OfferSerializer(
            _offer(request.user, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Offer updated.")

    @extend_schema(tags=["Offers"])
    def delete(self, request, public_id):
        _offer(request.user, public_id).delete()
        return success_response(data={}, message="Offer deleted.")


class ComponentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Offers"])
    def get(self, request, public_id):
        offer = _offer(request.user, public_id)
        return success_response(
            data=ComponentSerializer(offer.components.all(), many=True).data,
            message="Offer components retrieved.",
        )

    @extend_schema(tags=["Offers"], request=ComponentSerializer)
    def post(self, request, public_id):
        offer = _offer(request.user, public_id)
        serializer = ComponentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(offer=offer)
        return created_response(data=serializer.data)


class ComponentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, offer_id, component_id):
        offer = _offer(user, offer_id)
        component = offer.components.filter(public_id=component_id).first()
        if component is None:
            raise NotFoundError("Offer component not found.")
        return component

    @extend_schema(tags=["Offers"], request=ComponentSerializer)
    def patch(self, request, public_id, component_id):
        serializer = ComponentSerializer(
            self._get(request.user, public_id, component_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Component updated.")

    @extend_schema(tags=["Offers"])
    def delete(self, request, public_id, component_id):
        self._get(request.user, public_id, component_id).delete()
        return success_response(data={}, message="Component deleted.")


class BenchmarkView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Offers"])
    def get(self, request):
        role = query_get(request, "role") or "Software Engineer"
        level = query_get(request, "level") or "SENIOR"
        return success_response(
            data={
                "role": role,
                "level": level,
                "currency": "USD",
                "percentile_25": 140000,
                "percentile_50": 165000,
                "percentile_75": 195000,
                "source": "internal_estimate",
            },
            message="Compensation benchmarks retrieved.",
        )
