"""Create a PBKDF2 password hash for the Streamlit admin secrets."""

import getpass
import hashlib
import secrets
import hmac


password = getpass.getpass("Admin password (at least 12 characters): ")
confirmation = getpass.getpass("Confirm password: ")
if len(password) < 12:
    raise SystemExit("Choose a password with at least 12 characters.")
if not hmac.compare_digest(password, confirmation):
    raise SystemExit("The passwords do not match.")

salt = secrets.token_bytes(16)
digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000).hex()
print(f"{salt.hex()}:{digest}")
