from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.jobs.filters import recommended_jobs_for
from apps.jobs.models import RecommendationSnapshot

User = get_user_model()


@shared_task
def refresh_recommendations(user_public_id: str) -> int:
    user = User.objects.filter(public_id=user_public_id).first()
    if user is None:
        return 0
    job_ids = [
        str(job.public_id) for job in recommended_jobs_for(user)[:50]
    ]
    snapshot, _ = RecommendationSnapshot.objects.get_or_create(user=user)
    snapshot.job_ids = job_ids
    snapshot.refreshed_at = timezone.now()
    snapshot.save(update_fields=["job_ids", "refreshed_at", "updated_at"])
    return len(job_ids)
