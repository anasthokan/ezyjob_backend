"""Import jobs from jobs.csv into the Job model."""

from __future__ import annotations

import ast
import csv
import json
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.jobs.models import Company, Job


def _parse_skills(raw: str) -> list:
    value = (raw or "").strip()
    if not value or value.upper() == "NULL":
        return []
    for loader in (json.loads, ast.literal_eval):
        try:
            parsed = loader(value)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
            if isinstance(parsed, str):
                return [parsed]
        except Exception:
            continue
    # Fallback: strip brackets/quotes and split
    cleaned = value.strip("[]")
    parts = [part.strip().strip("\"'") for part in cleaned.split(",") if part.strip()]
    return parts


def _parse_dt(raw: str):
    value = (raw or "").strip()
    if not value or value.upper() == "NULL":
        return None
    # Unix timestamp (seconds)
    if value.isdigit():
        try:
            return datetime.fromtimestamp(int(value), tz=dt_timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    parsed = parse_datetime(value.replace(" ", "T") if " " in value and "T" not in value else value)
    if parsed is None:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(value, fmt)
                break
            except ValueError:
                continue
    if parsed is None:
        return None
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _clean(value: str) -> str:
    text = (value or "").strip()
    if text.upper() == "NULL":
        return ""
    return text


class Command(BaseCommand):
    help = "Import jobs from a CSV file matching jobs.csv columns."

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default=str(Path(settings.BASE_DIR) / "jobs.csv"),
            help="Path to jobs CSV (default: BASE_DIR/jobs.csv)",
        )
        parser.add_argument(
            "--deactivate-missing",
            action="store_true",
            help="Mark jobs not present in CSV as inactive.",
        )

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"CSV not found: {path}")

        created = updated = skipped = 0
        seen_ids: set[str] = set()
        now = timezone.now()

        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {
                "id",
                "title",
                "company",
                "skills",
                "state",
                "location",
                "platform",
                "days_ago",
                "url",
                "posted_at",
                "first_seen_at",
                "last_seen_at",
                "e_verified",
                "e_verify_name",
            }
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                raise CommandError(
                    f"CSV missing required columns. Found: {reader.fieldnames}"
                )

            for row in reader:
                source_id = _clean(row.get("id", ""))
                title = _clean(row.get("title", ""))
                company_name = _clean(row.get("company", ""))
                if not source_id or not title or not company_name:
                    skipped += 1
                    continue
                seen_ids.add(source_id)

                company_ref, _ = Company.objects.get_or_create(
                    normalized_name=company_name.lower(),
                    defaults={"name": company_name},
                )
                days_raw = _clean(row.get("days_ago", ""))
                try:
                    days_ago = int(days_raw) if days_raw != "" else None
                except ValueError:
                    days_ago = None

                defaults = {
                    "title": title,
                    "company": company_name,
                    "company_ref": company_ref,
                    "skills": _parse_skills(row.get("skills", "")),
                    "state": _clean(row.get("state", "")),
                    "location": _clean(row.get("location", "")),
                    "platform": _clean(row.get("platform", "")),
                    "days_ago": days_ago,
                    "url": _clean(row.get("url", "")),
                    "posted_at": _parse_dt(row.get("posted_at", "")) or now,
                    "first_seen_at": _parse_dt(row.get("first_seen_at", "")) or now,
                    "last_seen_at": _parse_dt(row.get("last_seen_at", "")) or now,
                    "e_verified": _clean(row.get("e_verified", "")) or "unknown",
                    "e_verify_name": _clean(row.get("e_verify_name", "")),
                    "is_active": True,
                }
                _, was_created = Job.objects.update_or_create(
                    source_id=source_id,
                    defaults=defaults,
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

        deactivated = 0
        if options["deactivate_missing"] and seen_ids:
            deactivated = Job.objects.exclude(source_id__in=seen_ids).filter(is_active=True).update(
                is_active=False
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete. created={created} updated={updated} "
                f"skipped={skipped} deactivated={deactivated}"
            )
        )
