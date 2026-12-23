from rest_framework import serializers

from apps.documents.models import CoverLetterTemplate, Document, DocumentVersion


class DocumentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "public_id",
            "name",
            "document_type",
            "mime_type",
            "size_bytes",
            "is_default",
            "original_filename",
            "created_at",
            "updated_at",
            "download_url",
        )

    def get_download_url(self, obj):
        return f"/api/v1/documents/{obj.public_id}/download/"


class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ("public_id", "version_number", "mime_type", "size_bytes", "created_at")


class CoverLetterTemplateSerializer(serializers.ModelSerializer):
    set_as_default = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = CoverLetterTemplate
        fields = (
            "public_id",
            "name",
            "body",
            "is_default",
            "created_at",
            "updated_at",
            "set_as_default",
        )

    def create(self, validated_data):
        set_default = validated_data.pop("set_as_default", False)
        template = CoverLetterTemplate.objects.create(**validated_data)
        if set_default:
            from apps.documents.services import set_default_template

            set_default_template(template)
        return template


class RenderTemplateSerializer(serializers.Serializer):
    hiring_manager_name = serializers.CharField(required=False, allow_blank=True)
    company_name = serializers.CharField(required=False, allow_blank=True)
    job_title = serializers.CharField(required=False, allow_blank=True)
    years_of_experience = serializers.CharField(required=False, allow_blank=True)
    key_technical_skill = serializers.CharField(required=False, allow_blank=True)


class BulkDeleteSerializer(serializers.Serializer):
    document_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)
