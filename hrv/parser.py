"""Streaming parser for Apple Health XML export files.

Extracts HRV (HeartRateVariabilitySDNN) and Heart Rate records using
iterparse to handle large XML files without loading them entirely into memory.
"""

import xml.etree.ElementTree as ET
from datetime import datetime

HRV_TYPE = "HKQuantityTypeIdentifierHeartRateVariabilitySDNN"
HR_TYPE = "HKQuantityTypeIdentifierHeartRate"


def _parse_date(start_str: str) -> datetime | None:
    try:
        return datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S %z")
    except ValueError:
        try:
            return datetime.fromisoformat(start_str)
        except ValueError:
            return None


def parse_hrv(xml_path: str) -> list[dict]:
    """Parse HRV records from an Apple Health XML export."""
    records: list[dict] = []

    for event, elem in ET.iterparse(xml_path, events=("end",)):
        if elem.tag != "Record" or elem.attrib.get("type") != HRV_TYPE:
            elem.clear()
            continue

        v = elem.attrib.get("value")
        s = elem.attrib.get("startDate")
        if v and s:
            dt = _parse_date(s)
            if dt:
                records.append({"date": dt, "hrv": float(v)})
        elem.clear()

    return records


def parse_hr(xml_path: str) -> list[dict]:
    """Parse Heart Rate records from an Apple Health XML export."""
    records: list[dict] = []

    for event, elem in ET.iterparse(xml_path, events=("end",)):
        if elem.tag != "Record" or elem.attrib.get("type") != HR_TYPE:
            elem.clear()
            continue

        v = elem.attrib.get("value")
        s = elem.attrib.get("startDate")
        if v and s:
            dt = _parse_date(s)
            if dt:
                records.append({"date": dt, "hr": float(v)})
        elem.clear()

    return records


def parse_all(xml_path: str) -> tuple[list[dict], list[dict]]:
    """Parse both HRV and Heart Rate records in a single pass.

    Returns (hrv_records, hr_records).
    """
    hrv_records: list[dict] = []
    hr_records: list[dict] = []

    for event, elem in ET.iterparse(xml_path, events=("end",)):
        if elem.tag != "Record":
            continue

        rec_type = elem.attrib.get("type")
        v = elem.attrib.get("value")
        s = elem.attrib.get("startDate")

        if not v or not s:
            elem.clear()
            continue

        dt = _parse_date(s)
        if dt is None:
            elem.clear()
            continue

        if rec_type == HRV_TYPE:
            hrv_records.append({"date": dt, "hrv": float(v)})
        elif rec_type == HR_TYPE:
            hr_records.append({"date": dt, "hr": float(v)})

        elem.clear()

    return hrv_records, hr_records
