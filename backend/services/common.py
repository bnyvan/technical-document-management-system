from datetime import datetime, timezone
import uuid

def now():
    return datetime.now(timezone.utc).isoformat()


def uid():
    return str(uuid.uuid4())
