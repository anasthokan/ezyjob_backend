from apps.core.api.routing import slash_path
from apps.jobs.views import (
    ApplyFromJobView,
    BookmarkListView,
    CandidateJobMatchView,
    CompanySearchView,
    CompanySponsorshipView,
    JobBookmarkView,
    JobCompanyView,
    JobDetailView,
    JobFiltersView,
    JobListView,
    JobSearchSuggestionsView,
    JobViewRecordView,
    RecommendedJobsView,
    RecommendationListView,
    RecommendationRefreshView,
    SavedSearchAlertView,
    SavedSearchDetailView,
    SavedSearchListCreateView,
    SavedSearchRunView,
    SimilarJobsView,
)

job_urlpatterns = [
    *slash_path("", JobListView.as_view(), name="jobs"),
    *slash_path("recommended", RecommendedJobsView.as_view(), name="jobs-recommended"),
    *slash_path("bookmarks", BookmarkListView.as_view(), name="jobs-bookmarks"),
    *slash_path("saved", BookmarkListView.as_view(), name="jobs-saved"),
    *slash_path("filters", JobFiltersView.as_view(), name="jobs-filters"),
    *slash_path(
        "search-suggestions",
        JobSearchSuggestionsView.as_view(),
        name="jobs-search-suggestions",
    ),
    *slash_path("<uuid:public_id>", JobDetailView.as_view(), name="job-detail"),
    *slash_path(
        "<uuid:public_id>/company",
        JobCompanyView.as_view(),
        name="job-company",
    ),
    *slash_path(
        "<uuid:public_id>/candidate-match",
        CandidateJobMatchView.as_view(),
        name="job-candidate-match",
    ),
    *slash_path("<uuid:public_id>/similar", SimilarJobsView.as_view(), name="job-similar"),
    *slash_path("<uuid:public_id>/view", JobViewRecordView.as_view(), name="job-view"),
    *slash_path("<uuid:public_id>/bookmark", JobBookmarkView.as_view(), name="job-bookmark"),
    *slash_path("<uuid:public_id>/save", JobBookmarkView.as_view(), name="job-save"),
    *slash_path(
        "<uuid:public_id>/applications",
        ApplyFromJobView.as_view(),
        name="job-apply",
    ),
]

company_urlpatterns = [
    *slash_path("search", CompanySearchView.as_view(), name="companies-search"),
    *slash_path(
        "<uuid:public_id>/sponsorship",
        CompanySponsorshipView.as_view(),
        name="company-sponsorship",
    ),
]

saved_search_urlpatterns = [
    *slash_path("", SavedSearchListCreateView.as_view(), name="saved-searches"),
    *slash_path("<uuid:public_id>", SavedSearchDetailView.as_view(), name="saved-search-detail"),
    *slash_path("<uuid:public_id>/run", SavedSearchRunView.as_view(), name="saved-search-run"),
    *slash_path("<uuid:public_id>/alert", SavedSearchAlertView.as_view(), name="saved-search-alert"),
]

recommendation_urlpatterns = [
    *slash_path("jobs", RecommendationListView.as_view(), name="recommendations-jobs"),
    *slash_path("refresh", RecommendationRefreshView.as_view(), name="recommendations-refresh"),
]
