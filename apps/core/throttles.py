"""Named DRF throttle scopes used by the product API."""

from __future__ import annotations

import logging

from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle

logger = logging.getLogger("apps.core")


class FailOpenThrottleMixin:
    def allow_request(self, request, view):
        try:
            return super().allow_request(request, view)
        except Exception:
            logger.exception("Throttle backend unavailable; allowing request.")
            return True


class FailOpenAnonRateThrottle(FailOpenThrottleMixin, AnonRateThrottle):
    pass


class FailOpenUserRateThrottle(FailOpenThrottleMixin, UserRateThrottle):
    pass


class ScopedRateThrottle(FailOpenThrottleMixin, SimpleRateThrottle):
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class RegisterThrottle(ScopedRateThrottle):
    scope = "register"


class LoginThrottle(ScopedRateThrottle):
    scope = "login"


class PasswordResetThrottle(ScopedRateThrottle):
    scope = "password_reset"


class ResendVerificationThrottle(ScopedRateThrottle):
    scope = "resend_verification"


class AIAnalysisThrottle(ScopedRateThrottle):
    scope = "ai_analysis"


class ConversionThrottle(ScopedRateThrottle):
    scope = "conversion"


class ExtensionIngestThrottle(ScopedRateThrottle):
    scope = "extension_ingest"


class SponsorshipCheckThrottle(ScopedRateThrottle):
    scope = "sponsorship_check"
