from apps.core.api.routing import slash_path
from apps.offers.views import (
    BenchmarkView,
    ComponentDetailView,
    ComponentListCreateView,
    OfferCompareView,
    OfferDetailView,
    OfferListCreateView,
)

offer_urlpatterns = [
    *slash_path("", OfferListCreateView.as_view(), name="offers"),
    *slash_path("compare", OfferCompareView.as_view(), name="offers-compare"),
    *slash_path("<uuid:public_id>", OfferDetailView.as_view(), name="offer-detail"),
    *slash_path(
        "<uuid:public_id>/components",
        ComponentListCreateView.as_view(),
        name="offer-components",
    ),
    *slash_path(
        "<uuid:public_id>/components/<uuid:component_id>",
        ComponentDetailView.as_view(),
        name="offer-component-detail",
    ),
]

compensation_urlpatterns = [
    *slash_path("benchmarks", BenchmarkView.as_view(), name="compensation-benchmarks"),
]
