"""Shared authentication helpers for automated backend tests (real auth mode)."""

from services.auth_service import create_enrollment_token, enroll_with_token
from services.token_service import issue_token_pair


def provision_and_login(
    app,
    student_id="test_admin",
    username=None,
    password="StrongPassword!123",
    role="admin",
):
    """Create a real enrolled account in SQLite and return an active Bearer token."""
    db_path = app.config["DATABASE_PATH"]
    uname = (username or f"user_{student_id}").lower()
    tok = create_enrollment_token(db_path, student_id=student_id, role=role)
    account = enroll_with_token(
        db_path,
        enrollment_token=tok["enrollment_token"],
        username=uname,
        password=password,
    )
    issued = issue_token_pair(
        db_path,
        account_id=account["account_id"],
        access_ttl_seconds=int(app.config.get("ACCESS_TOKEN_TTL_SECONDS", 900)),
        refresh_ttl_seconds=int(app.config.get("REFRESH_TOKEN_TTL_SECONDS", 604800)),
    )
    return {
        "account": account,
        "access_token": issued["access_token"],
        "refresh_token": issued["refresh_token"],
        "headers": {"Authorization": f"Bearer {issued['access_token']}"},
    }


class AuthenticatedTestClient:
    """Thin FlaskClient proxy that attaches a real Bearer token to requests."""

    def __init__(self, raw_client, token):
        self._client = raw_client
        self._token = token

    def _inject_headers(self, kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        has_auth = any(k.lower() == "authorization" for k in headers)
        has_svc = any(k.lower() == "x-internal-service-key" for k in headers)
        if not has_auth and not has_svc:
            headers["Authorization"] = f"Bearer {self._token}"
        kwargs["headers"] = headers
        return kwargs

    def get(self, *args, **kwargs):
        return self._client.get(*args, **self._inject_headers(kwargs))

    def post(self, *args, **kwargs):
        return self._client.post(*args, **self._inject_headers(kwargs))

    def put(self, *args, **kwargs):
        return self._client.put(*args, **self._inject_headers(kwargs))

    def patch(self, *args, **kwargs):
        return self._client.patch(*args, **self._inject_headers(kwargs))

    def delete(self, *args, **kwargs):
        return self._client.delete(*args, **self._inject_headers(kwargs))

    def __getattr__(self, name):
        return getattr(self._client, name)


def make_authenticated_client(app, student_id="test_suite_admin", role="admin"):
    """Provision a real account on app's DB and return an authenticated test client."""
    session = provision_and_login(app, student_id=student_id, role=role)
    return AuthenticatedTestClient(app.test_client(), session["access_token"])
