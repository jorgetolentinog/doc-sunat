#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import shutil
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    import xmlschema
except ImportError as exc:  # pragma: no cover - exercised only in missing-dependency environments.
    sys.stderr.write(
        "Missing dependency: xmlschema\n"
        "Install it with: python3 -m pip install -r requirements-sunat-xsd-csv.txt\n"
    )
    raise SystemExit(1) from exc


REPO_ROOT = Path(__file__).resolve().parents[1]
INPUT_ROOT = REPO_ROOT / "docs" / "sunat-xsd" / "extracted" / "Archivos XSD"
OUTPUT_ROOT = REPO_ROOT / "docs" / "sunat-xsd-csv"
XSD_NAMESPACE = "http://www.w3.org/2001/XMLSchema"
CSV_COLUMNS = [
    "nombre del elemento",
    "ruta dentro del XML",
    "namespace",
    "tipo",
    "minOccurs",
    "maxOccurs",
    "documentación",
    "restricciones",
]
ALLOWED_RESTRICTIONS = {"enumeration", "pattern", "length", "minLength", "maxLength"}
RESTRICTIONS_CACHE: dict[int, str] = {}
ANNOTATION_DOCUMENTATION_CACHE: dict[int, str] = {}
DIRECT_CHILDREN_CACHE: dict[int, tuple] = {}


@dataclass(frozen=True)
class DocumentSpec:
    name: str
    xsd_relative_path: Path
    root_element_name: str
    output_filename: str


DOCUMENT_SPECS = (
    # Receipt reuses the same UBL Invoice root XSD as Invoice. The differentiation
    # belongs to business rules outside this parser, so both CSVs intentionally share
    # the same structural inventory.
    DocumentSpec("Invoice", Path("2.1/maindoc/UBL-Invoice-2.1.xsd"), "Invoice", "invoice.csv"),
    DocumentSpec("Receipt", Path("2.1/maindoc/UBL-Invoice-2.1.xsd"), "Invoice", "receipt.csv"),
    # SUNAT distinguishes credit notes by business flow, but both are backed by the
    # same UBL CreditNote schema. We generate one CSV per supported document type.
    DocumentSpec(
        "InvoiceCreditNote",
        Path("2.1/maindoc/UBL-CreditNote-2.1.xsd"),
        "CreditNote",
        "invoice-credit-note.csv",
    ),
    DocumentSpec(
        "ReceiptCreditNote",
        Path("2.1/maindoc/UBL-CreditNote-2.1.xsd"),
        "CreditNote",
        "receipt-credit-note.csv",
    ),
    DocumentSpec("DebitNote", Path("2.1/maindoc/UBL-DebitNote-2.1.xsd"), "DebitNote", "debit-note.csv"),
    # SUNAT ships these roots under the 2.0 Peru namespace inside the same extracted
    # package tree. xmlschema resolves their imports/includes relative to each root XSD.
    DocumentSpec(
        "DailySummary",
        Path("2.0/maindoc/UBLPE-SummaryDocuments-1.0.xsd"),
        "SummaryDocuments",
        "daily-summary.csv",
    ),
    DocumentSpec(
        "VoidedDocuments",
        Path("2.0/maindoc/UBLPE-VoidedDocuments-1.0.xsd"),
        "VoidedDocuments",
        "voided-documents.csv",
    ),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Extract a structural XSD inventory from docs/sunat-xsd/extracted/Archivos XSD "
            "and write one CSV per supported SUNAT document type."
        )
    )
    parser.add_argument(
        "--document",
        action="append",
        choices=[spec.name for spec in DOCUMENT_SPECS],
        help="Generate only the selected document type. Can be repeated.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected_specs = [spec for spec in DOCUMENT_SPECS if not args.document or spec.name in args.document]
    generated_sources: dict[tuple[Path, str], tuple[Path, int]] = {}

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    for spec in selected_specs:
        source_key = (spec.xsd_relative_path, spec.root_element_name)
        output_path = OUTPUT_ROOT / spec.output_filename
        generated = generated_sources.get(source_key)
        if generated is None:
            row_count = generate_csv(spec, output_path)
            generated_sources[source_key] = (output_path, row_count)
        else:
            source_output_path, row_count = generated
            if source_output_path != output_path:
                shutil.copyfile(source_output_path, output_path)
        print(f"{spec.name}: wrote {row_count} rows to {output_path.relative_to(REPO_ROOT)}")

    return 0


def generate_csv(spec: DocumentSpec, output_path: Path) -> int:
    schema_path = INPUT_ROOT / spec.xsd_relative_path
    schema = xmlschema.XMLSchema10(schema_path)
    root_element = schema.elements[spec.root_element_name]
    row_count = 0

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        row_count += visit_element(
            writer=writer,
            element=root_element,
            xml_path=f"/{root_element.prefixed_name}",
            min_occurs=1,
            max_occurs=1,
            active_type_keys=set(),
            mandatory_path=True,
        )

    return row_count


def visit_element(
    *,
    writer: csv.DictWriter,
    element,
    xml_path: str,
    min_occurs: int,
    max_occurs,
    active_type_keys: set[str],
    mandatory_path: bool,
) -> int:
    if not mandatory_path:
        return 0

    row_count = 0
    writer.writerow(
        {
            "nombre del elemento": element.prefixed_name,
            "ruta dentro del XML": xml_path,
            "namespace": element.target_namespace or "",
            "tipo": format_type_name(element.type),
            "minOccurs": stringify_occurs(min_occurs),
            "maxOccurs": stringify_occurs(max_occurs),
            "documentación": extract_component_documentation(element, element.type),
            "restricciones": extract_restrictions(element.type),
        }
    )
    row_count += 1

    for attribute in element.attributes.values():
        attribute_use = getattr(attribute, "use", None)
        if attribute_use != "required":
            continue

        attribute_name = attribute.prefixed_name or attribute.local_name
        writer.writerow(
            {
                "nombre del elemento": f"@{attribute_name}",
                "ruta dentro del XML": f"{xml_path}/@{attribute_name}",
                "namespace": attribute.target_namespace or "",
                "tipo": format_type_name(attribute.type),
                "minOccurs": "1",
                "maxOccurs": "1",
                "documentación": extract_component_documentation(attribute, attribute.type),
                "restricciones": extract_restrictions(attribute.type),
            }
        )
        row_count += 1

    content = getattr(element.type, "content", None)
    if content is None or not hasattr(content, "iter_elements"):
        return row_count

    type_key = make_type_key(element.type)
    # Real XSD cycles such as InvoiceLine -> SubInvoiceLine -> InvoiceLine must be
    # cut per active branch, not globally across the document, so valid sibling
    # branches still get expanded in full.
    if type_key in active_type_keys:
        return row_count

    next_active_type_keys = set(active_type_keys)
    next_active_type_keys.add(type_key)

    for child in iter_direct_child_elements(content):
        row_count += visit_element(
            writer=writer,
            element=child,
            xml_path=f"{xml_path}/{child.prefixed_name}",
            min_occurs=child.min_occurs,
            max_occurs=child.max_occurs,
            active_type_keys=next_active_type_keys,
            mandatory_path=child.min_occurs >= 1,
        )
    return row_count


def format_type_name(type_obj) -> str:
    return getattr(type_obj, "prefixed_name", None) or getattr(type_obj, "local_name", None) or ""


def make_type_key(type_obj) -> str:
    return (
        getattr(type_obj, "qualified_name", None)
        or getattr(type_obj, "name", None)
        or getattr(type_obj, "local_name", None)
        or f"anonymous:{id(type_obj)}"
    )


def stringify_occurs(value) -> str:
    if value is None:
        return ""
    if value == float("inf") or value == "unbounded":
        return "unbounded"
    return str(value)


def extract_component_documentation(*components) -> str:
    for component in components:
        for annotation in iter_annotations(component):
            documentation = extract_annotation_documentation(annotation)
            if documentation:
                return documentation
    return ""


def iter_annotations(component) -> Iterable:
    current = component
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        annotation = getattr(current, "annotation", None)
        if annotation is not None:
            yield annotation
        current = getattr(current, "base_type", None)


def extract_annotation_documentation(annotation) -> str:
    cache_key = id(annotation)
    cached = ANNOTATION_DOCUMENTATION_CACHE.get(cache_key)
    if cached is not None:
        return cached

    annotation_elem = getattr(annotation, "elem", None)
    if annotation_elem is None:
        return ""

    definitions = []
    for node in annotation_elem.iter():
        if local_name(node.tag) != "Definition":
            continue
        text = normalize_text(" ".join(node.itertext()))
        if text:
            definitions.append(text)
    if definitions:
        documentation = " | ".join(unique_preserving_order(definitions))
        ANNOTATION_DOCUMENTATION_CACHE[cache_key] = documentation
        return documentation

    documentation_fragments = []
    for node in annotation_elem.iter():
        if local_name(node.tag) != "documentation":
            continue
        text = normalize_text(" ".join(node.itertext()))
        if text:
            documentation_fragments.append(text)

    documentation = " | ".join(unique_preserving_order(documentation_fragments))
    ANNOTATION_DOCUMENTATION_CACHE[cache_key] = documentation
    return documentation


def extract_restrictions(type_obj) -> str:
    cache_key = id(type_obj)
    cached = RESTRICTIONS_CACHE.get(cache_key)
    if cached is not None:
        return cached

    collected: list[str] = []
    seen_fragments: set[str] = set()
    seen_types: set[int] = set()
    current = type_obj

    while current is not None and id(current) not in seen_types:
        seen_types.add(id(current))
        facets = getattr(current, "facets", None) or {}
        for facet_qname, facet in facets.items():
            facet_name = local_name(facet_qname)
            if facet_name not in ALLOWED_RESTRICTIONS:
                continue

            values = extract_facet_values(facet_name, facet)
            if not values:
                continue

            fragment = f"{facet_name}={'|'.join(values)}"
            if fragment not in seen_fragments:
                seen_fragments.add(fragment)
                collected.append(fragment)

        current = getattr(current, "base_type", None)

    restrictions = "; ".join(collected)
    RESTRICTIONS_CACHE[cache_key] = restrictions
    return restrictions


def iter_direct_child_elements(group) -> Iterable:
    cache_key = id(group)
    cached = DIRECT_CHILDREN_CACHE.get(cache_key)
    if cached is None:
        children = []
        for particle in group:
            if hasattr(particle, "prefixed_name"):
                children.append(particle)
                continue
            if hasattr(particle, "__iter__"):
                children.extend(iter_direct_child_elements(particle))
        cached = tuple(children)
        DIRECT_CHILDREN_CACHE[cache_key] = cached

    yield from cached


def extract_facet_values(facet_name: str, facet) -> list[str]:
    if facet_name == "enumeration":
        values = getattr(facet, "enumeration", None) or []
        return [normalize_text(str(value)) for value in values if normalize_text(str(value))]

    if facet_name == "pattern":
        patterns = getattr(facet, "patterns", None) or []
        normalized = []
        for pattern in patterns:
            source = getattr(pattern, "pattern", None) or str(pattern)
            source = source.removeprefix("^(?:").removesuffix(")$(?!\\n\\Z)")
            text = normalize_text(source)
            if text:
                normalized.append(text)
        return normalized

    value = getattr(facet, "value", None)
    if value is None:
        return []
    text = normalize_text(str(value))
    return [text] if text else []


def unique_preserving_order(values: Iterable[str]) -> list[str]:
    unique_values: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        unique_values.append(value)
    return unique_values


def normalize_text(value: str) -> str:
    return " ".join(value.split())


def local_name(tag) -> str:
    if tag is None:
        return ""
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


if __name__ == "__main__":
    raise SystemExit(main())
