"""
Credential management with Fernet symmetric encryption.
Stores platform credentials securely in a local encrypted config file.
"""

import json
import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".config")
CREDS_FILE = os.path.join(CONFIG_DIR, "platforms.enc")
SALT_FILE = os.path.join(CONFIG_DIR, "salt.bin")

# Using a machine-local passphrase derived from hostname + fixed seed.
# For production you'd prompt the user for a master password.
_PASSPHRASE = f"bookgen-{os.environ.get('USER', 'default')}-local"


class CredentialsManager:
    def __init__(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        self._fernet = self._init_fernet()

    def _init_fernet(self) -> Fernet:
        """Derive a Fernet key from the passphrase + salt."""
        if os.path.exists(SALT_FILE):
            with open(SALT_FILE, "rb") as f:
                salt = f.read()
        else:
            salt = os.urandom(16)
            with open(SALT_FILE, "wb") as f:
                f.write(salt)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=480_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(_PASSPHRASE.encode()))
        return Fernet(key)

    def _load_all(self) -> dict:
        """Load and decrypt all stored credentials."""
        if not os.path.exists(CREDS_FILE):
            return {}
        with open(CREDS_FILE, "rb") as f:
            encrypted = f.read()
        try:
            decrypted = self._fernet.decrypt(encrypted)
            return json.loads(decrypted)
        except Exception:
            return {}

    def _save_all(self, data: dict):
        """Encrypt and save all credentials."""
        raw = json.dumps(data).encode()
        encrypted = self._fernet.encrypt(raw)
        with open(CREDS_FILE, "wb") as f:
            f.write(encrypted)

    def save_credential(self, platform: str, creds: dict):
        """Store credentials for a platform."""
        all_creds = self._load_all()
        all_creds[platform] = creds
        self._save_all(all_creds)

    def get_credential(self, platform: str) -> dict | None:
        """Retrieve credentials for a platform."""
        all_creds = self._load_all()
        return all_creds.get(platform)

    def has_credential(self, platform: str) -> bool:
        """Check if credentials exist for a platform."""
        return self.get_credential(platform) is not None

    def delete_credential(self, platform: str):
        """Remove credentials for a platform."""
        all_creds = self._load_all()
        all_creds.pop(platform, None)
        self._save_all(all_creds)

    def list_platforms(self) -> list[str]:
        """List platforms with stored credentials."""
        return list(self._load_all().keys())
