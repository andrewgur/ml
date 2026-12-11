from datetime import datetime, timezone
from enum import Enum
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import List, Optional
from uuid import uuid4

from bank.common.validators import validate_non_empty_string, validate_time

class LogLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class AuditLog:
    entries: List[dict]
    file_path: str

    def __init__(self, file_path: str = "logs/log.json") -> None:
        self.file_path = validate_non_empty_string(file_path, "file_path")
        self.entries = []

    def add_entry(
        self,
        level: LogLevel,
        message: str,
        client_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
    ) -> dict:
        if not isinstance(level, LogLevel):
            raise TypeError("level должен быть LogLevel")
        message = validate_non_empty_string(message, "message")
        if client_id is not None:
            client_id = validate_non_empty_string(client_id, "client_id")
        if transaction_id is not None:
            transaction_id = validate_non_empty_string(transaction_id, "transaction_id")

        entry = {
            "entry_id": uuid4().hex,
            "created_at": datetime.now(timezone.utc),
            "level": level.value,
            "message": message,
            "client_id": client_id,
            "transaction_id": transaction_id,
        }
        self.entries.append(entry)
        return dict(entry)

    def save_to_file(self) -> None:
        entries = []
        for entry in self.entries:
            saved_entry = dict(entry)
            saved_entry["created_at"] = entry["created_at"].isoformat()
            entries.append(saved_entry)

        file_path = Path(self.file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None

        try:
            with NamedTemporaryFile(
                mode = "w",
                encoding = "utf-8",
                dir = file_path.parent,
                prefix = ".audit-",
                suffix = ".tmp",
                delete = False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(entries, file, ensure_ascii = False, indent = 4)

            temporary_path.replace(file_path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok = True)

    def get_entries(self) -> List[dict]:
        entries = []
        for entry in self.entries:
            entries.append(dict(entry))
        return entries

    def get_error_statistics(self) -> dict:
        counts = {"error": 0, "critical": 0}
        for entry in self.entries:
            if entry["level"] in counts:
                counts[entry["level"]] += 1
        return {"total": counts["error"] + counts["critical"], "levels": counts}

    def filter_entries(
        self,
        level: Optional[LogLevel] = None,
        client_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[dict]:
        if level is not None and not isinstance(level, LogLevel):
            raise TypeError("level должен быть LogLevel")
        if client_id is not None:
            client_id = validate_non_empty_string(client_id, "client_id")
        if transaction_id is not None:
            transaction_id = validate_non_empty_string( transaction_id, "transaction_id")
        if start_time is not None:
            validate_time(start_time)
        if end_time is not None:
            validate_time(end_time)
        if start_time is not None and end_time is not None:
            if start_time > end_time:
                raise ValueError("начало периода должно быть не позже конца")

        entries = []
        for entry in self.entries:
            if level is not None and entry["level"] != level.value:
                continue
            if client_id is not None and entry["client_id"] != client_id:
                continue
            if transaction_id is not None and entry["transaction_id"] != transaction_id:
                continue
            if start_time is not None and entry["created_at"] < start_time:
                continue
            if end_time is not None and entry["created_at"] > end_time:
                continue
            entries.append(dict(entry))

        return entries
