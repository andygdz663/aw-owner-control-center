"""Cookie sessions and request boundaries. No secrets in browser storage."""
import hashlib
import hmac
import os
import re
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlsplit

COOKIE = '__Host-aw_owner'

def session_token(headers):
    try:
        cookies = SimpleCookie()
        cookies.load(headers.get('Cookie', ''))
        value = cookies[COOKIE].value if COOKIE in cookies else ''
        return value if re.fullmatch(r'[A-Za-z0-9_-]{43}', value) else ''
    except CookieError:
        return ''

def cookie(value='', *, clear=False):
    return f'{COOKIE}={value}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={0 if clear else 1800}'

def csrf(token):
    return hmac.new(token.encode(), b'aw-owner-csrf-v1', hashlib.sha256).hexdigest()

def allowed_origin(headers):
    expected = os.environ.get('AW_OWNER_ORIGIN', '')
    try:
        u = urlsplit(expected)
        return bool(u.scheme == 'https' and u.netloc and not u.username and
                    u.path == '' and not u.query and not u.fragment and
                    headers.get('Origin', '') == expected and
                    headers.get('Sec-Fetch-Site', '') in ('', 'same-origin'))
    except ValueError:
        return False

def check_write(headers, token, *, login=False):
    supplied=headers.get('X-CSRF-Token','')
    return (allowed_origin(headers) and
            headers.get('Content-Type', '').split(';')[0].strip() == 'application/json' and
            (login or bool(token) and bool(re.fullmatch('[a-f0-9]{64}',supplied)) and hmac.compare_digest(supplied, csrf(token))))
