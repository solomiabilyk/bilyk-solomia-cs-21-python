from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from enum import Enum
import json
from typing import Iterable


class LicenseStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


@dataclass(frozen=True)
class License:
    license_id: str
    holder: str
    expires_on: date
    revoked: bool = False

    def evaluate_status(self, as_of: date) -> LicenseStatus:
        if self.revoked:
            return LicenseStatus.REVOKED
        if self.expires_on < as_of:
            return LicenseStatus.EXPIRED
        return LicenseStatus.ACTIVE


# --- Ports (абстракції / DIP) ---

class LicenseRepository(ABC):
    @abstractmethod
    def get_by_id(self, license_id: str) -> License | None:
        raise NotImplementedError

    @abstractmethod
    def save(self, license_obj: License) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> list[License]:
        raise NotImplementedError


class ReportExporter(ABC):
    @abstractmethod
    def export(self, rows: list[dict[str, str]]) -> str:
        raise NotImplementedError


class Clock(ABC):
    @abstractmethod
    def today(self) -> date:
        raise NotImplementedError


# --- Domain / Application Core ---

class LicenseValidationError(ValueError):
    pass


class LicenseValidator:
    def validate_for_registration(
        self,
        license_obj: License,
        existing: License | None,
    ) -> None:
        if not license_obj.license_id.strip():
            raise LicenseValidationError("license_id is required")
        if not license_obj.holder.strip():
            raise LicenseValidationError("holder is required")
        if existing is not None:
            raise LicenseValidationError(f"License {license_obj.license_id} already exists")


class LicenseService:
    def __init__(
        self,
        repository: LicenseRepository,
        exporter: ReportExporter,
        clock: Clock,
        validator: LicenseValidator | None = None,
    ) -> None:
        self._repo = repository
        self._exporter = exporter
        self._clock = clock
        self._validator = validator or LicenseValidator()

    def register_license(self, license_obj: License) -> None:
        existing = self._repo.get_by_id(license_obj.license_id)
        self._validator.validate_for_registration(license_obj, existing)
        self._repo.save(license_obj)

    def revoke_license(self, license_id: str) -> License:
        current = self._repo.get_by_id(license_id)
        if current is None:
            raise KeyError(f"License {license_id} not found")
        updated = License(
            license_id=current.license_id,
            holder=current.holder,
            expires_on=current.expires_on,
            revoked=True,
        )
        self._repo.save(updated)
        return updated

    def build_report(self, licenses: Iterable[License] | None = None) -> str:
        today = self._clock.today()
        items = list(licenses) if licenses is not None else self._repo.list_all()
        rows = [
            {
                "id": item.license_id,
                "holder": item.holder,
                "status": item.evaluate_status(today).value,
                "expires_on": item.expires_on.isoformat(),
            }
            for item in items
        ]
        return self._exporter.export(rows)


# --- Adapters (замінні без зміни ядра) ---

class InMemoryLicenseRepository(LicenseRepository):
    def __init__(self) -> None:
        self._items: dict[str, License] = {}

    def get_by_id(self, license_id: str) -> License | None:
        return self._items.get(license_id)

    def save(self, license_obj: License) -> None:
        self._items[license_obj.license_id] = license_obj

    def list_all(self) -> list[License]:
        return list(self._items.values())


class CsvReportExporter(ReportExporter):
    def export(self, rows: list[dict[str, str]]) -> str:
        if not rows:
            return "id,holder,status,expires_on\n"
        header = ",".join(rows[0].keys())
        lines = [",".join(row.values()) for row in rows]
        return "\n".join([header, *lines]) + "\n"


class JsonReportExporter(ReportExporter):
    def export(self, rows: list[dict[str, str]]) -> str:
        return json.dumps(rows, ensure_ascii=False, indent=2)


class FixedClock(Clock):
    def __init__(self, fixed_date: date) -> None:
        self._date = fixed_date

    def today(self) -> date:
        return self._date
