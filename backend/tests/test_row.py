"""Unit tests for the storage/wire projection.

`ProductRow` is what keeps the table free to carry columns the frontend must
never see. These tests pin both halves of that: storage-only columns are dropped
on the way out, and the duplicated field list stays in step with the wire model.
"""

import pytest

from app.models.product import ProductAttribute, ProductRecord
from app.repository.row import ROW_COLUMNS, WIRE_COLUMNS, ProductRow
from tests.test_contract import ISO_Z, PRODUCT_RECORD_KEYS

RAW_ROW = {
    "id": "p-abc123",
    "sku": "SIE-3RT2015",
    "category": "Contactors & Relays",
    "title": "SIE-3RT2015 — Contactors & Relay",
    "description": "A contactor.",
    "attributes": {
        "voltage": {
            "value": "24 V DC",
            "confidence": 0.91,
            "source_snippet": "Rated control supply voltage Us: 24 V DC",
            "needs_review": False,
        }
    },
    "certifications": ["IEC 60947-4-1"],
    "overall_confidence": 0.91,
    "status": "approved",
    # PostgREST hands timestamptz back in offset form, not the Z form.
    "created_at": "2026-08-12T10:00:00+00:00",
}


def test_storage_only_columns_never_reach_the_wire() -> None:
    row = ProductRow.model_validate({**RAW_ROW, "version": 7, "updated_at": "2026-08-13T09:00:00+00:00"})
    record = row.to_record()

    assert row.version == 7
    assert set(record.model_dump()) == PRODUCT_RECORD_KEYS


def test_unknown_columns_are_ignored_not_rejected() -> None:
    """A migration that adds a column must not break a running backend."""
    row = ProductRow.model_validate({**RAW_ROW, "some_future_column": "surprise"})
    assert set(row.to_record().model_dump()) == PRODUCT_RECORD_KEYS


def test_created_at_is_normalised_to_the_wire_format() -> None:
    record = ProductRow.model_validate(RAW_ROW).to_record()
    assert record.created_at == "2026-08-12T10:00:00.000Z"
    assert ISO_Z.match(record.created_at)


def test_round_trip_preserves_the_record() -> None:
    original = ProductRow.model_validate(RAW_ROW).to_record()
    assert ProductRow.from_record(original).to_record() == original


def test_to_row_omits_updated_at() -> None:
    """updated_at is the trigger's to own; sending it would let the app lie."""
    row = ProductRow.from_record(ProductRow.model_validate(RAW_ROW).to_record(), version=3)
    written = row.to_row()

    assert "updated_at" not in written
    assert written["version"] == 3


def test_row_covers_every_wire_field() -> None:
    """The field list is duplicated by design; this is what stops it drifting."""
    assert set(ProductRecord.model_fields) <= set(ProductRow.model_fields)


def test_row_is_not_a_record() -> None:
    """Subclassing would let a row satisfy ProductRecord hints and leak `version`."""
    assert not issubclass(ProductRow, ProductRecord)


def test_column_projections() -> None:
    assert set(WIRE_COLUMNS.split(",")) == PRODUCT_RECORD_KEYS
    assert set(ROW_COLUMNS.split(",")) == PRODUCT_RECORD_KEYS | {"version", "updated_at"}


def test_wire_model_still_rejects_storage_columns() -> None:
    """The coupling this module exists to break must stay broken deliberately."""
    with pytest.raises(Exception):
        ProductRecord.model_validate({**RAW_ROW, "version": 1})
