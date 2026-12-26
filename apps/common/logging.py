import json
import logging
import re
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    def format(self, record):
        # Avoid request bodies, cookies, headers and exception text containing secrets.
        event = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": "request_failed" if record.exc_info else re.sub(
                r"(/accounts/(?:verify|invites)/)[^/\s]+", r"\1[redacted]", record.getMessage()
            ),
        }
        if record.exc_info:
            event["exception_type"] = record.exc_info[0].__name__
        return json.dumps(event, ensure_ascii=False)
