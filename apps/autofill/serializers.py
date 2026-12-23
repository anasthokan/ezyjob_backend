from rest_framework import serializers

from apps.autofill.models import AutofillProfile, CustomAnswer


class AutofillProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = AutofillProfile
        fields = (
            "public_id",
            "data",
            "phone",
            "address_line1",
            "address_line2",
            "city",
            "region",
            "postal_code",
            "country",
        )


class CustomAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomAnswer
        fields = ("public_id", "question", "keywords", "answer", "category")
