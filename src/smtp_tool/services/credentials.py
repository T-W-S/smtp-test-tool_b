"""Local encryption key management for SMTP credentials."""
import os
from pathlib import Path

from cryptography.fernet import Fernet


def load_key(config_dir: Path, testing: bool = False) -> Fernet:
    configured = os.environ.get("SMTP_CREDENTIAL_KEY")
    if configured:
        return Fernet(configured.encode("ascii"))
    if testing:
        return Fernet(Fernet.generate_key())
    path = config_dir / ".credential-key"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return Fernet(path.read_bytes().strip())
    with os.fdopen(fd, "wb") as stream:
        key = Fernet.generate_key()
        stream.write(key)
    return Fernet(key)
