from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, case_sensitive=False)

    app_env: str = "dev"
    app_runtime_profile: str = "dev"
    database_url: str = "postgresql+psycopg://planner:planner@localhost:5432/planner"
    redis_url: str = "redis://localhost:6379/0"
    # Accept either JSON list (e.g. '["http://localhost:3000"]') or a comma-separated string
    cors_origins: list[str] | str = ["http://localhost:3000"]
    storage_root: str = "/data/uploads"
    storage_backend: str = "local"
    s3_bucket: str | None = None
    s3_region: str | None = None
    s3_endpoint_url: str | None = None
    auth_mode: str = "bearer"
    auth_jwt_secret: str = ""
    integrations_secret: str = ""
    auth_oauth_state_secret: str = ""
    auth_jwt_algorithm: str = "HS256"
    auth_jwt_issuer: str | None = None
    auth_jwt_audience: str | None = None
    auth_jwt_leeway_seconds: int = 30
    auth_jwt_ttl_hours: int = 1
    auth_refresh_ttl_days: int = 30
    telemetry_enabled: bool = False
    telemetry_service_name: str = "academic-os-api"
    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = 60
    rate_limit_max_requests: int = 120
    rate_limit_auth_max_requests: int = 20
    rate_limit_ai_max_requests: int = 30

    # AI isolation and free-tier caps.
    # TODO(owner): exact free-tier AI cap numbers are not set (OWNER_DECISIONS.md §4.1).
    # Placeholder defaults below are configuration only and are not owner-approved limits.
    ai_agent_cwd_root: str = ""
    ai_request_timeout_seconds: int = 45
    ai_max_tokens_per_request: int = 4096
    ai_max_cost_usd_per_request: float = 0.50
    ai_estimated_usd_per_1k_tokens: float = 0.01
    ai_free_tier_daily_request_cap: int = 20
    ai_free_tier_monthly_request_cap: int = 200
    ai_free_tier_daily_token_cap: int = 40000

    # Billing / entitlements. Default is test mode; no live payment keys.
    billing_mode: str = "test"
    billing_trial_days: int = 14
    billing_test_hmac_secret: str = "studyflows-billing-test-hmac-not-for-production"
    # TODO: owner has not set exact free-tier AI cap numbers. Placeholders only.
    billing_free_ai_requests_per_day: int = 8
    billing_calendar_ai_requests_per_day: int = 40
    billing_complete_ai_requests_per_day: int = 200
    apple_iap_bundle_id: str = "com.studyflows.app"
    apple_iap_calendar_monthly_id: str = "com.studyflows.app.calendar.monthly"
    apple_iap_calendar_yearly_id: str = "com.studyflows.app.calendar.yearly"
    apple_iap_complete_monthly_id: str = "com.studyflows.app.complete.monthly"
    apple_iap_complete_yearly_id: str = "com.studyflows.app.complete.yearly"

    # Canvas OAuth (developer key). Required for Connect with OAuth.
    canvas_oauth_client_id: str = ""
    canvas_oauth_client_secret: str = ""
    canvas_oauth_redirect_uri: str = "http://localhost:8000/integrations/canvas/oauth/callback"
    canvas_oauth_success_url: str = "http://localhost:3000/?canvas=connected"
    canvas_oauth_failure_url: str = "http://localhost:3000/courses?canvas=error"
    canvas_default_base_url: str = "https://canvas.tamu.edu"
    canvas_allowed_hosts: str = "canvas.tamu.edu,.instructure.com"
    # Optional space-separated Canvas OAuth scopes. Leave empty for unscoped developer keys.
    canvas_oauth_scopes: str = ""

    # Google Drive OAuth (Google Cloud OAuth client).
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/integrations/google/oauth/callback"
    google_oauth_success_url: str = "http://localhost:3000/courses?google=connected"
    google_oauth_failure_url: str = "http://localhost:3000/courses?google=error"
    google_oauth_scopes: str = "https://www.googleapis.com/auth/drive.readonly"
    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, v):
        if v is None:
            return ["http://localhost:3000"]
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        if isinstance(v, str):
            s = v.strip()
            # Allow single origin without JSON syntax
            if s and not s.startswith("["):
                return [p.strip() for p in s.split(",") if p.strip()]
        return v

    def is_production_profile(self) -> bool:
        env = str(self.app_env or "").strip().lower()
        profile = str(self.app_runtime_profile or "").strip().lower()
        return env in {"prod", "production"} or profile == "prod"

    def billing_mode_normalized(self) -> str:
        mode = str(self.billing_mode or "test").strip().lower()
        if mode in {"test", "sandbox", "production"}:
            return mode
        return "test"


@lru_cache
def get_settings() -> Settings:
    return Settings()

