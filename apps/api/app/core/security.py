from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
import jwt
import bcrypt
from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN_TYPE = "access"


def decode_access_token(token: str) -> dict:
    """Decode a JWT and accept it only if it was issued as an access token.

    MFA challenge tokens and invitation tokens are signed with the same key and
    also carry a user id in `sub`, so the signature alone must never be enough
    to authenticate a request.
    """
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise jwt.InvalidTokenError("Not an access token")
    return payload

import re

def create_access_token(
    subject: Union[str, Any],
    session_id: Optional[str] = None,
    expires_delta: timedelta = None,
    tenant_id: Optional[str] = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        # access token expires in 15 minutes as per requirement
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
        
    to_encode = {"exp": expire, "sub": str(subject), "type": ACCESS_TOKEN_TYPE}
    if tenant_id:
        to_encode["tenant_id"] = str(tenant_id)
    if session_id:
        to_encode["session_id"] = str(session_id)
        
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def validate_password_complexity(password: str) -> None:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one number.")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        raise ValueError("Password must contain at least one special character.")
        
    common_passwords = {"password123", "1234567890", "arborai2026", "admin123", "password"}
    if password.lower() in common_passwords:
        raise ValueError("Password is too common.")

import socket
import ipaddress
from urllib.parse import urlparse
from fastapi import HTTPException

def validate_public_url(url: str) -> None:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise HTTPException(status_code=400, detail="Invalid URL scheme. Only HTTP and HTTPS are allowed.")
        
        hostname = parsed.hostname
        if not hostname:
            raise HTTPException(status_code=400, detail="Invalid URL. Hostname is missing.")
            
        try:
            ips = socket.getaddrinfo(hostname, None)
        except Exception:
            raise HTTPException(status_code=400, detail="Could not resolve hostname.")
            
        for ip in ips:
            ip_str = ip[4][0]
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast:
                    raise HTTPException(status_code=400, detail="Outbound requests to private or local IP ranges are forbidden.")
            except ValueError:
                # If we fail to parse as IP address, treat as unsafe/invalid
                raise HTTPException(status_code=400, detail="Invalid IP address resolved.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"URL validation failed: {str(e)}")

