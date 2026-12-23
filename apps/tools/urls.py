from apps.core.api.routing import slash_path
from apps.tools.views import (
    ATSDetailView,
    ATSListCreateView,
    AutofillProfileView,
    ConversionCreateView,
    ConversionDetailView,
    ConversionDownloadView,
    SponsorshipCheckView,
)

urlpatterns = [
    *slash_path("ats-analysis", ATSListCreateView.as_view(), name="tools-ats"),
    *slash_path(
        "ats-analysis/<uuid:public_id>", ATSDetailView.as_view(), name="tools-ats-detail"
    ),
    *slash_path("conversions", ConversionCreateView.as_view(), name="tools-conversions"),
    *slash_path(
        "conversions/<uuid:public_id>",
        ConversionDetailView.as_view(),
        name="tools-conversion-detail",
    ),
    *slash_path(
        "conversions/<uuid:public_id>/download",
        ConversionDownloadView.as_view(),
        name="tools-conversion-download",
    ),
    *slash_path("sponsorship-check", SponsorshipCheckView.as_view(), name="tools-sponsorship"),
    *slash_path("autofill-profile", AutofillProfileView.as_view(), name="tools-autofill"),
]
