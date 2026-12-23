from apps.autofill.views import (
    AutofillProfileView,
    CustomAnswerDetailView,
    CustomAnswerListCreateView,
)
from apps.core.api.routing import slash_path

autofill_urlpatterns = [
    *slash_path("profile", AutofillProfileView.as_view(), name="autofill-profile"),
    *slash_path(
        "custom-answers",
        CustomAnswerListCreateView.as_view(),
        name="autofill-custom-answers",
    ),
    *slash_path(
        "custom-answers/<uuid:public_id>",
        CustomAnswerDetailView.as_view(),
        name="autofill-custom-answer-detail",
    ),
]

urlpatterns = autofill_urlpatterns
