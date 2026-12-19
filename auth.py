"""Sign up and sign in.

Passwords are scrambled with scrypt and a random salt before they are stored,
so nobody who reads the database can see them.
"""
import hashlib
import hmac
import os
import re
import time

import streamlit as st

import db

MAX_TRIES, WAIT_SECONDS = 5, 15 * 60


def _scramble(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)


def hash_password(password):
    salt = os.urandom(16)
    return f"{salt.hex()}${_scramble(password, salt).hex()}"


def check_password(password, stored):
    salt, expected = stored.split("$")
    return hmac.compare_digest(_scramble(password, bytes.fromhex(salt)), bytes.fromhex(expected))


_UNKNOWN_USER = hash_password(os.urandom(16).hex())


@st.cache_resource
def _failed_tries():
    return {}


def current_user():
    return st.session_state.get("user")


def sign_out():
    for key in ("user", "draft", "done"):
        st.session_state.pop(key, None)


def sign_up(username, password, repeated):
    """Returns an error message, or None if it worked."""
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
        return "Choose a username with 3 to 20 letters, numbers or underscores."
    if not 8 <= len(password) <= 128:
        return "Use a password with at least 8 characters."
    if password != repeated:
        return "The two passwords don't match."
    if not db.create_user(username, hash_password(password)):
        return "That username is taken. Please try another."
    st.session_state["user"] = username
    return None


def sign_in(username, password):
    """Returns an error message, or None if it worked."""
    username = username.strip().lower()[:50]
    tries, now = _failed_tries(), time.time()
    recent = [t for t in tries.get(username, []) if now - t < WAIT_SECONDS]
    if len(recent) >= MAX_TRIES:
        return "Too many wrong tries. Please wait 15 minutes."
    stored = db.get_password_hash(username)
    # Unknown names take the same time to check, so they can't be guessed from the delay.
    correct = check_password(password[:128], stored or _UNKNOWN_USER)
    if stored is None or not correct:
        tries[username] = recent + [now]
        return "Wrong username or password."
    tries.pop(username, None)
    st.session_state["user"] = username
    return None
