"""Browser security headers and privacy protection."""

from flask import request, current_app


CONTENT_SECURITY_POLICY = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob:",
    "connect-src 'self'",
    "object-src 'none'",
    "frame-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "worker-src 'self' blob:",
])


def register_browser_security(app):

    @app.after_request
    def apply_security_headers(response):

        response.headers["Content-Security-Policy"] = (
            CONTENT_SECURITY_POLICY
        )

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        response.headers["X-Frame-Options"] = (
            "DENY"
        )

        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), "
            "geolocation=(), payment=(), usb=()"
        )

        response.headers["Cross-Origin-Opener-Policy"] = (
            "same-origin"
        )

        response.headers["Cross-Origin-Resource-Policy"] = (
            "same-origin"
        )

        if request.path.startswith("/api/") or request.path == "/chat":

            response.headers["Cache-Control"] = (
                "no-store, private, max-age=0"
            )

            response.headers["Pragma"] = "no-cache"

            response.headers["Expires"] = "0"

        if (
            request.is_secure
            and current_app.config.get("ENABLE_HSTS", False)
        ):

            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000"
            )

        return response
