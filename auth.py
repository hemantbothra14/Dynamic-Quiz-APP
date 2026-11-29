"""Password hashing and a small, standards-compatible HS256 JWT helper."""
import base64
import binascii
import hashlib
import hmac
import json
import os
import time
from functools import wraps
from flask import current_app, g, jsonify, redirect, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import database


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def create_token(user_id):
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64(json.dumps({"sub": user_id, "exp": int(time.time()) + 60 * 60 * 24}, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}"
    signature = _b64(hmac.new(current_app.config["JWT_SECRET"].encode(), signing_input.encode(), hashlib.sha256).digest())
    return f"{signing_input}.{signature}"


def decode_token(token):
    try:
        header, payload, signature = token.split(".")
        token_header = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if token_header.get("alg") != "HS256" or token_header.get("typ") != "JWT":
            return None
        signing_input = f"{header}.{payload}"
        expected = _b64(hmac.new(current_app.config["JWT_SECRET"].encode(), signing_input.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if claims.get("exp", 0) < time.time() or not isinstance(claims.get("sub"), int):
            return None
        return claims
    except (ValueError, TypeError, binascii.Error, json.JSONDecodeError):
        return None


def current_user():
    if not hasattr(g, "user"):
        token = request.cookies.get("access_token", "")
        claims = decode_token(token) if token else None
        g.user = database.find_user_by_id(claims["sub"]) if claims else None
    return g.user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            if request.path.startswith("/api/"):
                return jsonify(error="Please log in to continue."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def set_auth_cookie(response, user_id):
    response.set_cookie("access_token", create_token(user_id), httponly=True,
                        secure=current_app.config["COOKIE_SECURE"], samesite="Lax",
                        max_age=60 * 60 * 24, path="/")
    return response


def clear_auth_cookie(response):
    response.delete_cookie("access_token", path="/")
    return response


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)
