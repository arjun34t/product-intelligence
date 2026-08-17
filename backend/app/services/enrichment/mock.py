"""Deterministic stand-in for the AI enrichment pipeline.

This exists so the full UI flow — upload, dashboard, field review, approve,
analytics — can be exercised against the real API before any model is wired up.
It fabricates nothing at runtime that isn't derived from the SKU: output is
seeded by the SKU string, so the same input always produces the same record and
tests can assert on it.

Bound by `ENRICHMENT_MODE=mock`. The real pipeline lives in `real.py`.
"""

import asyncio
import random
from dataclasses import dataclass

from app.models.product import ProductAttribute, ProductRecord
from app.services.enrichment.constants import CONFIDENCE_HIGH


@dataclass(frozen=True)
class _AttributeSpec:
    key: str
    candidates: tuple[str, ...]
    snippet: str


@dataclass(frozen=True)
class _CategorySpec:
    category: str
    descriptor: str
    attributes: tuple[_AttributeSpec, ...]
    certifications: tuple[str, ...]


# Vocabulary mirrors the attribute keys and categories the frontend already
# renders (see src/shared/api/mocks.ts), so the UI looks realistic end to end.
_CATEGORIES: tuple[_CategorySpec, ...] = (
    _CategorySpec(
        category="Contactors & Relays",
        descriptor="3-pole power contactor for motor switching in industrial control panels",
        attributes=(
            _AttributeSpec("voltage", ("24 V DC", "230 V AC", "110 V AC"),
                           "Rated control supply voltage Us: {value}, screw terminals."),
            _AttributeSpec("current_rating", ("7 A", "12 A", "25 A"),
                           "Operational current Ie at AC-3, 400 V: {value}."),
            _AttributeSpec("dimensions", ("45 x 58 x 75 mm", "45 x 72 x 86 mm"),
                           "Overall dimensions (W x H x D): {value}"),
            _AttributeSpec("material", ("Thermoplastic housing", "Glass-fibre reinforced PA"),
                           "Enclosure: {value}."),
            _AttributeSpec("mounting", ("35 mm DIN rail", "Screw / DIN rail"),
                           "Mounting: snap-on onto {value}."),
            _AttributeSpec("weight", ("0.31 kg", "0.44 kg"), "Net weight approx. {value}."),
            _AttributeSpec("ip_rating", ("IP20", "IP54"), "Degree of protection: {value}."),
        ),
        certifications=("IEC 60947-4-1", "UL 508", "CSA C22.2"),
    ),
    _CategorySpec(
        category="Switch Disconnectors",
        descriptor="compact three-pole switch disconnector for distribution assemblies",
        attributes=(
            _AttributeSpec("voltage", ("690 V AC", "415 V AC"),
                           "Rated insulation voltage Ui {value}."),
            _AttributeSpec("current_rating", ("63 A", "100 A", "125 A"),
                           "Rated operational current: {value} AC-21A."),
            _AttributeSpec("dimensions", ("76 x 90 x 82 mm", "92 x 110 x 96 mm"),
                           "Frame size approx. {value}."),
            _AttributeSpec("poles", ("3", "4"), "Number of poles: {value}"),
            _AttributeSpec("mounting", ("Base / DIN rail", "Door mounting"),
                           "{value} mounting available."),
        ),
        certifications=("IEC 60947-3", "UL 508i"),
    ),
    _CategorySpec(
        category="Terminal Blocks",
        descriptor="screw-connection feed-through terminal block with CLIPLINE compatibility",
        attributes=(
            _AttributeSpec("voltage", ("800 V", "1000 V"), "Nominal voltage: {value}"),
            _AttributeSpec("current_rating", ("24 A", "32 A"), "Nominal current: {value}"),
            _AttributeSpec("wire_range", ("0.14 - 4 mm²", "0.2 - 6 mm²"),
                           "Conductor cross section: {value}"),
            _AttributeSpec("material", ("Polyamide PA 66", "PA 66, UL 94 V0"),
                           "Insulating material: {value}."),
            _AttributeSpec("color", ("Grey", "Blue", "Beige"), "Colour: {value}"),
            _AttributeSpec("dimensions", ("5.2 x 47.5 x 42.5 mm", "6.2 x 47.5 x 46 mm"),
                           "Width {value}."),
        ),
        certifications=("IEC 60947-7-1", "UL 1059"),
    ),
    _CategorySpec(
        category="Push Buttons",
        descriptor="flush push button head with spring return and 22 mm metal bezel",
        attributes=(
            _AttributeSpec("voltage", ("240 V AC", "400 V AC"),
                           "Contact block rated at up to {value}."),
            _AttributeSpec("contact_config", ("1 NO", "1 NC", "1 NO + 1 NC"),
                           "Contacts composition: {value}"),
            _AttributeSpec("dimensions", ("22 mm mounting hole", "30 mm mounting hole"),
                           "For {value} panel cut-out."),
            _AttributeSpec("material", ("Chrome-plated metal", "Polyamide bezel"),
                           "Bezel: {value}."),
            _AttributeSpec("ip_rating", ("IP66", "IP67"),
                           "Degree of protection: {value} front face."),
        ),
        certifications=("IEC 60947-5-1", "UL"),
    ),
    _CategorySpec(
        category="Sensors",
        descriptor="compact diffuse-reflective photoelectric sensor with pre-wired cable",
        attributes=(
            _AttributeSpec("voltage", ("12-24 V DC", "10-30 V DC"),
                           "Supply voltage: {value} ±10%"),
            _AttributeSpec("sensing_distance", ("1000 mm", "400 mm", "2000 mm"),
                           "Sensing distance: {value} (diffuse-reflective)."),
            _AttributeSpec("output_type", ("PNP", "NPN"), "Control output: {value} open collector."),
            _AttributeSpec("dimensions", ("10.8 x 31 x 20 mm", "12 x 34 x 22 mm"),
                           "Housing dimensions {value}."),
            _AttributeSpec("material", ("PBT housing", "PBT / PMMA lens"),
                           "Case material: {value}."),
            _AttributeSpec("ip_rating", ("IP67", "IP69K"), "Protective structure: IEC {value}"),
        ),
        certifications=("CE", "UL", "RoHS"),
    ),
    _CategorySpec(
        category="Enclosures",
        descriptor="wall-mounted compact enclosure with mounting plate and powder coating",
        attributes=(
            _AttributeSpec("dimensions", ("380 x 380 x 210 mm", "600 x 400 x 250 mm"),
                           "W x H x D: {value}"),
            _AttributeSpec("material", ("Sheet steel, RAL 7035", "Stainless steel 304"),
                           "{value}, powder-coated."),
            _AttributeSpec("ip_rating", ("IP66", "IP55"),
                           "Protection category {value} to IEC 60529."),
            _AttributeSpec("weight", ("11.5 kg", "18.2 kg"),
                           "Weight approx {value} incl. mounting plate."),
            _AttributeSpec("mounting", ("Wall mounting", "Floor standing"),
                           "{value} with supplied brackets."),
        ),
        certifications=("IEC 60529", "UL 50E", "NEMA 4"),
    ),
)

#: Fraction of attributes that come back with no value at all, so the
#: "Not found — please verify" state and not_found_count are exercised.
_MISSING_RATE = 0.15


class MockEnrichmentService:
    """Fills a record with plausible, SKU-deterministic attributes."""

    def __init__(self, delay_seconds: float = 0.0) -> None:
        self._delay_seconds = delay_seconds

    async def enrich(self, record: ProductRecord) -> ProductRecord:
        if self._delay_seconds > 0:
            # Keeps the "processing" state briefly observable, the way a real
            # pipeline would.
            await asyncio.sleep(self._delay_seconds)

        rng = random.Random(record.sku)
        spec = rng.choice(_CATEGORIES)

        attributes: dict[str, ProductAttribute] = {}
        for attribute in spec.attributes:
            if rng.random() < _MISSING_RATE:
                # Nothing in the source supported this field.
                attributes[attribute.key] = ProductAttribute(
                    value=None,
                    confidence=round(rng.uniform(0.05, 0.35), 2),
                    source_snippet=None,
                    needs_review=True,
                )
                continue

            value = rng.choice(attribute.candidates)
            confidence = round(rng.uniform(0.55, 0.99), 2)
            attributes[attribute.key] = ProductAttribute(
                value=value,
                confidence=confidence,
                source_snippet=attribute.snippet.format(value=value),
                needs_review=confidence < CONFIDENCE_HIGH,
            )

        confidences = [a.confidence for a in attributes.values()]
        overall = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

        return record.model_copy(
            update={
                "category": spec.category,
                "title": f"{record.sku} — {spec.category[:-1] if spec.category.endswith('s') else spec.category}",
                "description": f"{spec.descriptor.capitalize()}. Enriched from the supplied source documents for SKU {record.sku}.",
                "attributes": attributes,
                "certifications": list(spec.certifications),
                "overall_confidence": overall,
                "status": "approved" if overall >= CONFIDENCE_HIGH else "needs_review",
            }
        )
