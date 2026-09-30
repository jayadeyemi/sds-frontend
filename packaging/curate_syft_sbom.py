#!/usr/bin/env python3
"""Remove one proven Syft PHP-extension/curl misidentification from an SBOM."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def property_values(component: dict[str, Any], name: str) -> list[str]:
    return [
        item["value"]
        for item in component.get("properties", [])
        if item.get("name") == name and isinstance(item.get("value"), str)
    ]


def curate(document: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    components = document.get("components")
    if not isinstance(components, list):
        raise ValueError("SBOM components must be a list")

    php_versions = {
        component.get("version")
        for component in components
        if component.get("name") in {"php", "php-cli"}
        and "php-interpreter-cataloger" in property_values(component, "syft:package:foundBy")
    }
    candidates = []
    for component in components:
        version = component.get("version")
        locations = property_values(component, "syft:location:0:path")
        if (
            component.get("name") == "curl"
            and version in php_versions
            and component.get("purl") == f"pkg:generic/curl@{version}"
            and property_values(component, "syft:package:foundBy") == ["php-interpreter-cataloger"]
            and property_values(component, "syft:package:type") == ["binary"]
            and property_values(component, "syft:package:metadataType") == ["binary-signature"]
            and len(locations) == 1
            and locations[0].endswith("/php/extensions/no-debug-non-zts-20220829/curl.so")
        ):
            candidates.append(component)

    if len(candidates) != 1:
        raise ValueError(f"expected exactly one proven PHP curl false identification, found {len(candidates)}")

    for required_name in ("curl", "libcurl4", "libcurl4-openssl-dev"):
        matching = [
            component
            for component in components
            if component.get("name") == required_name
            and str(component.get("purl", "")).startswith("pkg:deb/debian/")
            and "dpkg-db-cataloger" in property_values(component, "syft:package:foundBy")
        ]
        if len(matching) != 1:
            raise ValueError(f"expected one retained Debian {required_name} component, found {len(matching)}")

    removed = candidates[0]
    removed_ref = removed.get("bom-ref")
    if not isinstance(removed_ref, str) or not removed_ref:
        raise ValueError("false component has no bom-ref")

    document["components"] = [component for component in components if component is not removed]
    dependencies = document.get("dependencies", [])
    if isinstance(dependencies, list):
        document["dependencies"] = [
            {
                **dependency,
                **(
                    {"dependsOn": [ref for ref in dependency["dependsOn"] if ref != removed_ref]}
                    if isinstance(dependency.get("dependsOn"), list)
                    else {}
                ),
            }
            for dependency in dependencies
            if dependency.get("ref") != removed_ref
        ]

    record = {
        "schemaVersion": 1,
        "action": "remove-proven-false-component",
        "removed": {
            "bomRef": removed_ref,
            "name": removed.get("name"),
            "version": removed.get("version"),
            "purl": removed.get("purl"),
            "path": property_values(removed, "syft:location:0:path")[0],
        },
        "reason": "Syft assigned the PHP interpreter version to curl.so; retained Debian curl and libcurl packages provide the real curl versions.",
        "retainedDebianPackages": ["curl", "libcurl4", "libcurl4-openssl-dev"],
    }
    return document, record


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()

    with args.input.open(encoding="utf-8") as handle:
        document = json.load(handle)
    corrected, record = curate(document)
    args.output.write_text(json.dumps(corrected, indent=2) + "\n", encoding="utf-8")
    args.record.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
