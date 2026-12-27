#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parameterize the mobile object labels of a Katalon Studio project.

What the script does
--------------------
1. Recursively scans every ``*.rs`` object stored under
   ``Object Repository/<appName>``.
2. Parameterizes the label of every object it finds:

   * Android -> ``webElementProperties/name`` equal to ``text``,
     ``content-desc`` or ``hint``
   * iOS     -> ``webElementProperties/name`` equal to ``label``,
     ``name`` or ``value``

   The matching ``value`` is replaced by ``${label}`` and every quoted
   occurrence of the very same value inside ``locatorCollection`` is replaced
   by ``${label}`` as well, e.g. ``@text = 'Login'`` becomes
   ``@text = '${label}'`` and ``.text("Login")`` becomes
   ``.text("${label}")``.
3. Writes ``Data Files/Object_Data.xlsx`` with the columns
   ``platform | screen_name | object_name | label_en`` where ``screen_name`` is
   the folder path of the object below ``Object Repository/<appName>``
   (``level1/level2/level3``).

The objects are only touched when the label property still holds the original
text; running the script twice is therefore safe.  A label which cannot be read
from the object anymore (the property already holds ``${label}``) is recovered
from the locators, or from the existing ``Object_Data.xlsx``, so ``label_en``
is never emptied by a new run.  Values which contain the label inside a longer
text (``.text("Your balance is: 100.00$")``) are left untouched and reported in
the console.

Usage
-----
    python3 Utility/parameterize_object_labels.py EriBank
    python3 Utility/parameterize_object_labels.py           # asks for the name
    python3 Utility/parameterize_object_labels.py EriBank --dry-run

The project root is derived from the location of this script
(``<project>/Utility/parameterize_object_labels.py``) and can be overridden
with ``--project-root``.

Only the standard library is required.  ``openpyxl`` is used to write the Excel
file when it is installed (bold header, frozen first row, sized columns); a
small built-in writer is used otherwise so the script always works.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import (Dict, Iterable, Iterator, List, Optional, Sequence,
                    Tuple)

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

#: Placeholder written in the object repository.
LABEL_PLACEHOLDER = "${label}"

#: Mobile element properties holding a translatable label, per platform.
#: The order defines the priority used to pick the ``label_en`` value when an
#: object exposes the same text through several properties (Android exposes
#: ``text`` and ``hint``, iOS exposes ``label``, ``name`` and ``value``).
LABEL_PROPERTIES = {
    "ANDROID": ("text", "content-desc", "hint"),
    "IOS": ("label", "name", "value"),
}

OBJECT_REPOSITORY_DIR = "Object Repository"
DATA_FILES_DIR = "Data Files"
OBJECT_FILE_SUFFIX = ".rs"

OUTPUT_FILE_NAME = "Object_Data.xlsx"
OUTPUT_SHEET_NAME = "Object_Data"
OUTPUT_HEADERS = ("platform", "screen_name", "object_name", "label_english")

#: Width of the console report.
REPORT_WIDTH = 80

#: Quoting styles used inside the locator strings.  The XML entities are kept
#: as-is so that the file formatting (and therefore the git diff) stays minimal.
QUOTE_WRAPPERS = (
    ("'", "'"),
    ('"', '"'),
    ("&quot;", "&quot;"),
    ("&apos;", "&apos;"),
    ("&#39;", "&#39;"),
)

WEB_ELEMENT_BLOCK_RE = re.compile(
    r"<webElementProperties>(.*?)</webElementProperties>", re.S)
QUOTED_SEGMENT_RE = re.compile(
    r"'(?P<single>[^']*)'"
    r"|&quot;(?P<entity>(?:.|\n)*?)&quot;"
    r"|&apos;(?P<apos>(?:.|\n)*?)&apos;"
    r"|&#39;(?P<numeric>(?:.|\n)*?)&#39;"
    r'|"(?P<double>[^"]*)"')
PROPERTY_NAME_RE = re.compile(r"<name>(.*?)</name>", re.S)
VALUE_RE = re.compile(r"<value>(.*?)</value>", re.S)
PLATFORM_RE = re.compile(r"<platform>\s*(.*?)\s*</platform>", re.S)
LOCATOR_COLLECTION_RE = re.compile(
    r"<locatorCollection>(.*?)</locatorCollection>", re.S)
LOCATOR_ENTRY_RE = re.compile(r"<entry>(.*?)</entry>", re.S)
LOCATOR_KEY_RE = re.compile(r"<key>(.*?)</key>", re.S)

#: Patterns used to recover the original label from an object whose label
#: properties have already been replaced by ${label} (see
#: ``extract_label_from_locators``).
LOCATOR_LABEL_PATTERNS = {
    "ANDROID": (
        r"@text\s*=\s*'([^']*)'",
        r"@content-desc\s*=\s*'([^']*)'",
        r"@hint\s*=\s*'([^']*)'",
        r"contains\(\s*@text\s*,\s*'([^']*)'\s*\)",
        r"contains\(\s*@content-desc\s*,\s*'([^']*)'\s*\)",
        r"\.text\(&quot;(.*?)&quot;\)",
        r"\.textContains\(&quot;(.*?)&quot;\)",
        r"\.description\(&quot;(.*?)&quot;\)",
    ),
    "IOS": (
        r"@label\s*=\s*'([^']*)'",
        r"@name\s*=\s*'([^']*)'",
        r"@value\s*=\s*'([^']*)'",
        r"label\s*==\s*'([^']*)'",
        r"name\s*==\s*'([^']*)'",
        r"value\s*==\s*'([^']*)'",
    ),
}

#: Locator keys which hold the raw label on iOS (e.g. <key>ID</key><value>Back</value>).
IOS_RAW_LABEL_KEYS = ("NAME", "ID", "ACCESSIBILITY")


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #


@dataclass
class TextEdit:
    """A replacement of ``text[start:end]`` by ``new``."""

    start: int
    end: int
    old: str
    new: str
    origin: str


@dataclass
class ObjectResult:
    """Outcome of the processing of a single ``*.rs`` file."""

    platform: str
    screen_name: str
    object_name: str
    path: Path
    label: Optional[str] = None
    label_source: str = ""
    status: str = "no-label"
    has_label_property: bool = False
    property_edits: List[TextEdit] = field(default_factory=list)
    locator_edits: List[TextEdit] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    @property
    def location(self) -> str:
        """``screen_name/object_name`` as displayed in the console."""
        if self.screen_name:
            return "{0}/{1}".format(self.screen_name, self.object_name)
        return self.object_name

    @property
    def label_en(self) -> str:
        """Label written in the Excel file (XML entities resolved)."""
        return html.unescape(self.label) if self.label else ""

    @property
    def updated(self) -> bool:
        return bool(self.property_edits or self.locator_edits)


# --------------------------------------------------------------------------- #
# File system helpers
# --------------------------------------------------------------------------- #


def default_project_root() -> Path:
    """Project root, derived from ``<root>/Utility/<this script>``."""
    return Path(__file__).resolve().parent.parent


def list_apps(repository_dir: Path) -> List[str]:
    """Names of the apps found in ``Object Repository``."""
    if not repository_dir.is_dir():
        return []
    return sorted(entry.name for entry in repository_dir.iterdir()
                  if entry.is_dir())


def find_object_files(app_dir: Path) -> List[Path]:
    """Every ``*.rs`` file below ``app_dir`` (recursive, deterministic order)."""
    return sorted(app_dir.rglob("*" + OBJECT_FILE_SUFFIX),
                  key=lambda p: p.as_posix().lower())


def read_text_file(path: Path) -> str:
    """Read a file keeping its original line endings."""
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text_file(path: Path, content: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)


# --------------------------------------------------------------------------- #
# Object file parsing helpers
# --------------------------------------------------------------------------- #


def detect_platform(text: str) -> str:
    """Return ``ANDROID`` / ``IOS`` (or ``WEB`` / ``UNKNOWN``)."""
    match = PLATFORM_RE.search(text)
    if match:
        platform = match.group(1).strip().upper()
        if platform:
            return platform

    if "<WebElementEntity>" in text:
        return "WEB"
    if "XCUIElementType" in text:
        return "IOS"
    if "android.widget" in text or "resource-id" in text:
        return "ANDROID"
    return "UNKNOWN"


def iter_label_properties(
        text: str, platform: str) -> Iterator[Tuple[str, int, int, str]]:
    """Yield ``(property_name, value_start, value_end, raw_value)``.

    Only the ``webElementProperties`` blocks whose ``name`` is a label property
    of the given platform are returned.
    """
    label_names = LABEL_PROPERTIES.get(platform)
    if not label_names:
        return

    for block in WEB_ELEMENT_BLOCK_RE.finditer(text):
        body = block.group(1)
        body_offset = block.start(1)

        name_match = PROPERTY_NAME_RE.search(body)
        if not name_match:
            continue
        property_name = name_match.group(1).strip()
        if property_name not in label_names:
            continue

        value_match = VALUE_RE.search(body)
        if not value_match:
            continue

        yield (property_name,
               body_offset + value_match.start(1),
               body_offset + value_match.end(1),
               value_match.group(1))


def iter_locator_values(text: str) -> Iterator[Tuple[str, int, int, str]]:
    """Yield ``(key, value_start, value_end, raw_value)`` of locatorCollection."""
    collection = LOCATOR_COLLECTION_RE.search(text)
    if not collection:
        return

    body = collection.group(1)
    body_offset = collection.start(1)

    for entry in LOCATOR_ENTRY_RE.finditer(body):
        entry_body = entry.group(1)
        entry_offset = body_offset + entry.start(1)

        value_match = VALUE_RE.search(entry_body)
        if not value_match:
            continue

        key_match = LOCATOR_KEY_RE.search(entry_body)
        key = key_match.group(1).strip() if key_match else ""

        yield (key,
               entry_offset + value_match.start(1),
               entry_offset + value_match.end(1),
               value_match.group(1))


def is_usable_label(value: str) -> bool:
    """``True`` when ``value`` is a real label (not empty / not ${label})."""
    return bool(value.strip()) and value.strip() != LABEL_PLACEHOLDER


def choose_label(platform: str, properties: Sequence[Tuple[str, int, int, str]]
                 ) -> Optional[str]:
    """First label value found, following the order of ``LABEL_PROPERTIES``."""
    values_by_name: dict = {}
    for property_name, _start, _end, raw_value in properties:
        values_by_name.setdefault(property_name, []).append(raw_value)

    for property_name in LABEL_PROPERTIES.get(platform, ()):
        for raw_value in values_by_name.get(property_name, []):
            if is_usable_label(raw_value):
                return raw_value
    return None


def extract_label_from_locators(text: str, platform: str) -> Optional[str]:
    """Best effort recovery of the label from the locators of an object.

    Used for objects whose label properties already contain ``${label}`` (for
    instance an object that was parameterized by hand) so that the matching
    locator entries can still be parameterized.
    """
    entries = list(iter_locator_values(text))

    for pattern in LOCATOR_LABEL_PATTERNS.get(platform, ()):
        regex = re.compile(pattern)
        for _key, _start, _end, raw_value in entries:
            match = regex.search(raw_value)
            if not match:
                continue
            candidate = match.group(1)
            if is_usable_label(candidate):
                return candidate

    if platform == "IOS":
        for key, _start, _end, raw_value in entries:
            if key in IOS_RAW_LABEL_KEYS and is_usable_label(raw_value):
                return raw_value.strip()

    return None


def parameterize_locator_value(raw_value: str, label: str
                               ) -> Tuple[str, bool, List[str]]:
    """Replace the label inside a locator value by ``${label}``.

    Returns ``(new_value, changed, leftovers)`` where ``leftovers`` lists the
    quoted texts which contain the label without being exactly it (e.g.
    ``.text("Your balance is: 100.00$")``); those are left untouched.
    """
    if not raw_value or not label or LABEL_PLACEHOLDER in raw_value:
        return raw_value, False, []

    if raw_value.strip() == label:
        return raw_value.replace(label, LABEL_PLACEHOLDER), True, []

    new_value = raw_value
    for open_quote, close_quote in QUOTE_WRAPPERS:
        quoted_label = "{0}{1}{2}".format(open_quote, label, close_quote)
        if quoted_label in new_value:
            quoted_placeholder = "{0}{1}{2}".format(
                open_quote, LABEL_PLACEHOLDER, close_quote)
            new_value = new_value.replace(quoted_label, quoted_placeholder)

    changed = new_value != raw_value
    return new_value, changed, find_leftover_labels(new_value, label)


def find_leftover_labels(raw_value: str, label: str) -> List[str]:
    """Quoted texts of ``raw_value`` holding the label inside a longer text."""
    leftovers = []
    for match in QUOTED_SEGMENT_RE.finditer(raw_value):
        segment = next((group for group in match.groups() if group is not None),
                       "")
        if segment.strip() != label and label in segment:
            leftovers.append(segment)
    return leftovers


def apply_edits(text: str, edits: Iterable[TextEdit]) -> str:
    """Apply the replacements from the end so every offset stays valid."""
    result = text
    for edit in sorted(edits, key=lambda item: item.start, reverse=True):
        result = result[:edit.start] + edit.new + result[edit.end:]
    return result


# --------------------------------------------------------------------------- #
# Object processing
# --------------------------------------------------------------------------- #


def screen_name_of(path: Path, app_dir: Path) -> str:
    """Folder path of an object below ``Object Repository/<appName>``."""
    relative_parent = path.parent.relative_to(app_dir)
    if relative_parent == Path("."):
        return ""
    return relative_parent.as_posix()


def process_object_file(path: Path, app_dir: Path, dry_run: bool = False,
                        previous_labels: Optional[Dict[Tuple[str, str, str],
                                                       str]] = None
                        ) -> ObjectResult:
    """Parameterize a single ``*.rs`` file and describe what was done.

    ``previous_labels`` are the ``label_en`` values already stored in the
    output file; they are used for the objects whose label properties have
    already been parameterized, so a new run never guesses a different label
    from the locators.
    """
    previous_labels = previous_labels or {}
    text = read_text_file(path)
    platform = detect_platform(text)
    result = ObjectResult(platform=platform,
                          screen_name=screen_name_of(path, app_dir),
                          object_name=path.stem,
                          path=path)

    if platform not in LABEL_PROPERTIES:
        result.status = "ignored ({0} object)".format(platform.lower())
        return result

    properties = list(iter_label_properties(text, platform))
    if not properties:
        result.status = "ignored (no label property)"
        return result

    raw_values = [raw for _name, _start, _end, raw in properties]
    has_value = any(is_usable_label(value) for value in raw_values)
    has_placeholder = any(value.strip() == LABEL_PLACEHOLDER
                          for value in raw_values)
    if not has_value and not has_placeholder:
        # the object only exposes an empty label property (e.g. an ImageView)
        result.status = "ignored (empty label property)"
        return result
    result.has_label_property = True

    # 1. label: from the object properties, or recovered when the properties
    #    were already parameterized (e.g. by hand): the value of the previous
    #    run wins over a guess made from the locators.
    label = choose_label(platform, properties)
    if label:
        result.label_source = "label property"
    else:
        key = (platform, result.screen_name, result.object_name)
        known_label = previous_labels.get(key, "").strip()
        if known_label:
            label = html.escape(known_label, quote=False)
            result.label_source = OUTPUT_FILE_NAME
        else:
            label = extract_label_from_locators(text, platform)
            result.label_source = "locatorCollection"

    if not label:
        result.status = "already parameterized"
        result.notes.append(
            "label properties already hold {0} and the original value could "
            "not be recovered - nothing to do".format(LABEL_PLACEHOLDER))
        return result

    result.label = label
    if result.label_source == "locatorCollection":
        result.notes.append(
            "label properties already hold {0}; the label '{1}' was recovered "
            "from the locatorCollection".format(LABEL_PLACEHOLDER,
                                                html.unescape(label)))

    # 2. parameterize the label properties.
    for property_name, start, end, raw_value in properties:
        if not is_usable_label(raw_value):
            continue
        if raw_value.strip() != label:
            result.notes.append(
                "property '{0}' has another value than '{1}' ({2}) but is "
                "parameterized with the same {3}".format(
                    property_name, label, raw_value, LABEL_PLACEHOLDER))
        result.property_edits.append(TextEdit(
            start=start, end=end, old=raw_value, new=LABEL_PLACEHOLDER,
            origin="webElementProperties/{0}".format(property_name)))

    # 3. keep the locators in sync.
    for key, start, end, raw_value in iter_locator_values(text):
        new_value, changed, leftovers = parameterize_locator_value(
            raw_value, label)
        if changed:
            result.locator_edits.append(TextEdit(
                start=start, end=end, old=raw_value, new=new_value,
                origin="locatorCollection/{0}".format(key)))
        for leftover in leftovers:
            result.notes.append(
                "locator '{0}' uses the label inside a longer text and was "
                "left unchanged: {1}".format(key, leftover))

    result.status = "parameterized" if result.updated else "already parameterized"

    if result.updated and not dry_run:
        write_text_file(path, apply_edits(
            text, result.property_edits + result.locator_edits))

    return result


# --------------------------------------------------------------------------- #
# Excel output
# --------------------------------------------------------------------------- #


def write_xlsx(path: Path, headers: Sequence[str],
               rows: Sequence[Sequence[str]]) -> None:
    """Write ``headers`` + ``rows`` to ``path`` (openpyxl, else built-in)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from openpyxl import Workbook  # noqa: F401
    except ImportError:
        write_xlsx_minimal(path, headers, rows)
    else:
        write_xlsx_openpyxl(path, headers, rows)


def write_xlsx_openpyxl(path: Path, headers: Sequence[str],
                        rows: Sequence[Sequence[str]]) -> None:
    """Write the workbook with openpyxl (bold header, frozen first row)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = OUTPUT_SHEET_NAME

    def set_value(row_index: int, column_index: int, value: object) -> None:
        cell = worksheet.cell(row=row_index, column=column_index)
        # A leading '=' must not be interpreted as a formula.
        cell.data_type = "s"
        cell.value = str(value)

    for column_index, header in enumerate(headers, start=1):
        set_value(1, column_index, header)
        worksheet.cell(row=1, column=column_index).font = Font(bold=True)

    for row_index, row in enumerate(rows, start=2):
        for column_index, value in enumerate(row, start=1):
            set_value(row_index, column_index, value)

    for column_index, header in enumerate(headers, start=1):
        lengths = [len(str(header))]
        lengths += [len(str(row[column_index - 1])) for row in rows
                    if column_index - 1 < len(row)]
        width = min(max(max(lengths) + 2, 12), 80)
        worksheet.column_dimensions[get_column_letter(column_index)].width = width

    worksheet.freeze_panes = "A2"
    workbook.save(str(path))


def _column_letter(index: int) -> str:
    """1 -> A, 26 -> Z, 27 -> AA."""
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


def _escape_xml(value: object) -> str:
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _sheet_xml(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/'
             '2006/main">',
             "<sheetData>"]

    table = [list(headers)] + [list(row) for row in rows]
    for row_index, row in enumerate(table, start=1):
        cells = []
        style = ' s="1"' if row_index == 1 else ""
        for column_index, value in enumerate(row, start=1):
            reference = "{0}{1}".format(_column_letter(column_index), row_index)
            cells.append(
                '<c r="{0}" t="inlineStr"{1}><is><t xml:space="preserve">'
                "{2}</t></is></c>".format(reference, style, _escape_xml(value)))
        lines.append('<row r="{0}">{1}</row>'.format(row_index, "".join(cells)))

    lines.append("</sheetData>")
    lines.append("</worksheet>")
    return "".join(lines)


def write_xlsx_minimal(path: Path, headers: Sequence[str],
                       rows: Sequence[Sequence[str]]) -> None:
    """Write a valid ``.xlsx`` workbook without any third party module."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-'
        'package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.'
        'openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application'
        '/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.'
        'openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
        'relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>")

    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/'
        'main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships">'
        "<sheets>"
        '<sheet name="{0}" sheetId="1" r:id="rId1"/>'
        "</sheets></workbook>").format(_escape_xml(OUTPUT_SHEET_NAME))

    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
        'relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>")

    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/'
        '2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="2">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        "</fills>"
        '<borders count="1"><border/></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" '
        'borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" '
        'applyFont="1"/>'
        "</cellXfs>"
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" '
        'builtinId="0"/></cellStyles>'
        "</styleSheet>")

    parts = (
        ("[Content_Types].xml", content_types),
        ("_rels/.rels", root_rels),
        ("xl/workbook.xml", workbook),
        ("xl/_rels/workbook.xml.rels", workbook_rels),
        ("xl/styles.xml", styles),
        ("xl/worksheets/sheet1.xml", _sheet_xml(headers, rows)),
    )

    with zipfile.ZipFile(str(path), "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts:
            archive.writestr(name, content.encode("utf-8"))


def read_existing_labels(path: Path) -> Dict[Tuple[str, str, str], str]:
    """``label_en`` values of an already existing output file.

    Used to keep the labels of the objects which were parameterized by a
    previous run: their original value cannot be read from the object anymore.
    Returns an empty mapping when the file cannot be read (or ``openpyxl`` is
    not installed).
    """
    if not path.is_file():
        return {}
    try:
        from openpyxl import load_workbook
    except ImportError:
        return {}

    try:
        workbook = load_workbook(str(path), read_only=True, data_only=True)
    except Exception:
        return {}

    try:
        rows = list(workbook.active.iter_rows(values_only=True))
    finally:
        workbook.close()

    if not rows:
        return {}

    header = ["" if cell is None else str(cell).strip() for cell in rows[0]]
    try:
        i_platform = header.index("platform")
        i_screen = header.index("screen_name")
        i_object = header.index("object_name")
        i_label = header.index("label_en")
    except ValueError:
        return {}

    labels: Dict[Tuple[str, str, str], str] = {}
    for row in rows[1:]:
        cells = list(row) + [None] * (len(header) - len(row))
        if cells[i_label] is None:
            continue
        key = (_text(cells[i_platform]), _text(cells[i_screen]),
               _text(cells[i_object]))
        labels[key] = _text(cells[i_label])
    return labels


def _text(value: object) -> str:
    return "" if value is None else str(value)


# --------------------------------------------------------------------------- #
# Console reporting
# --------------------------------------------------------------------------- #


def build_rows(results: Sequence[ObjectResult],
               previous_labels: Optional[Dict[Tuple[str, str, str], str]] = None
               ) -> List[Tuple[str, str, str, str]]:
    """Rows of the Excel file, sorted by platform / screen / object.

    ``previous_labels`` (from an existing output file) is used for the objects
    whose label could not be determined anymore, so a new run never loses the
    labels of the objects parameterized before.
    """
    previous_labels = previous_labels or {}

    included = [result for result in results if result.has_label_property]
    included.sort(key=lambda item: (item.platform, item.screen_name.lower(),
                                    item.object_name.lower()))

    rows = []
    for result in included:
        label_en = result.label_en
        if not label_en:
            label_en = previous_labels.get(
                (result.platform, result.screen_name, result.object_name), "")
        rows.append((result.platform, result.screen_name, result.object_name,
                     label_en))
    return rows


def count_reused_labels(
        results: Sequence[ObjectResult],
        previous_labels: Dict[Tuple[str, str, str], str]) -> int:
    """Objects whose ``label_en`` was taken from the existing output file."""
    return sum(1 for result in results
               if result.has_label_property
               and (result.label_source == OUTPUT_FILE_NAME
                    or (not result.label_en
                        and (result.platform, result.screen_name,
                             result.object_name) in previous_labels)))


def print_banner(project_root: Path, repository_dir: Path, app_name: str,
                 app_dir: Path, dry_run: bool) -> None:
    print("=" * REPORT_WIDTH)
    print(" Katalon Studio - mobile object label parameterizer")
    print("=" * REPORT_WIDTH)
    print(" Project root   : {0}".format(project_root))
    print(" Object repos.  : {0}".format(repository_dir))
    print(" App            : {0}".format(app_name))
    print(" Objects folder : {0}".format(app_dir))
    print(" Mode           : {0}".format(
        "DRY RUN - nothing is written" if dry_run else "WRITE"))
    print()


def print_object_report(results: Sequence[ObjectResult]) -> None:
    print("-" * REPORT_WIDTH)
    print("Objects")
    print("-" * REPORT_WIDTH)
    for result in results:
        if result.updated:
            print("  [updated ] {0:<46} label='{1}' (properties={2}, "
                  "locators={3})".format(result.location, result.label_en,
                                         len(result.property_edits),
                                         len(result.locator_edits)))
        else:
            print("  [ skipped] {0:<46} {1}".format(result.location,
                                                    result.status))
    print()


def print_notes(results: Sequence[ObjectResult]) -> None:
    entries = [(result.location, note)
               for result in results for note in result.notes]
    if not entries:
        return
    print("-" * REPORT_WIDTH)
    print("Notes")
    print("-" * REPORT_WIDTH)
    for location, note in entries:
        print("  * {0}: {1}".format(location, note))
    print()


def print_summary(results: Sequence[ObjectResult],
                  rows: Sequence[Sequence[str]], output_path: Path,
                  dry_run: bool, reused_labels: int = 0) -> None:
    print("-" * REPORT_WIDTH)
    print("Summary")
    print("-" * REPORT_WIDTH)
    print("  objects scanned       : {0}".format(len(results)))
    print("  objects parameterized : {0}".format(
        sum(1 for result in results if result.updated)))
    print("  objects already done  : {0}".format(
        sum(1 for r in results if r.status == "already parameterized")))
    print("  objects ignored       : {0}".format(
        sum(1 for r in results if r.status.startswith("ignored"))))
    print("  properties updated    : {0}".format(
        sum(len(result.property_edits) for result in results)))
    print("  locators updated      : {0}".format(
        sum(len(result.locator_edits) for result in results)))
    print("  excel rows            : {0}".format(len(rows)))
    if reused_labels:
        print("  labels kept from file : {0}".format(reused_labels))
    print("  excel file            : {0}{1}".format(
        output_path, " (not written - dry run)" if dry_run else ""))
    print()


# --------------------------------------------------------------------------- #
# Command line interface
# --------------------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="parameterize_object_labels.py",
        description="Parameterize the labels of every mobile object of a "
                    "Katalon Studio Object Repository and export them to "
                    "Data Files/Object_Data.xlsx.")
    parser.add_argument(
        "app_name", nargs="?",
        help="app folder name inside 'Object Repository' (asked when omitted)")
    parser.add_argument(
        "-r", "--project-root", default=None,
        help="Katalon project root (default: parent folder of this script)")
    parser.add_argument(
        "-o", "--output", default=None,
        help="Excel file to write (default: <project>/Data Files/"
             "{0})".format(OUTPUT_FILE_NAME))
    parser.add_argument(
        "-n", "--dry-run", action="store_true",
        help="report what would be changed without writing anything")
    return parser.parse_args(argv)


def ask_app_name(repository_dir: Path) -> str:
    """Interactive app name input."""
    apps = list_apps(repository_dir)
    print("Apps found in '{0}':".format(repository_dir))
    for app in apps:
        print("  - {0}".format(app))
    try:
        return input("App name: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_arguments(argv)

    project_root = (Path(args.project_root).expanduser().resolve()
                    if args.project_root else default_project_root())
    repository_dir = project_root / OBJECT_REPOSITORY_DIR
    if not repository_dir.is_dir():
        print("[error] '{0}' does not exist - use --project-root to point to "
              "the Katalon project.".format(repository_dir))
        return 2

    app_name = (args.app_name or "").strip() or ask_app_name(repository_dir)
    if not app_name:
        print("[error] no app name given.")
        return 2

    app_dir = repository_dir / app_name
    if not app_dir.is_dir():
        print("[error] '{0}' does not exist. Available apps: {1}".format(
            app_dir, ", ".join(list_apps(repository_dir)) or "-"))
        return 1

    output_path = (Path(args.output).expanduser().resolve() if args.output
                   else project_root / DATA_FILES_DIR / OUTPUT_FILE_NAME)

    print_banner(project_root, repository_dir, app_name, app_dir,
                 args.dry_run)

    object_files = find_object_files(app_dir)
    if not object_files:
        print("[warn] no '*{0}' object found under '{1}'".format(
            OBJECT_FILE_SUFFIX, app_dir))

    results = [process_object_file(path, app_dir, dry_run=args.dry_run)
               for path in object_files]

    print_object_report(results)
    print_notes(results)

    previous_labels = read_existing_labels(output_path)
    rows = build_rows(results, previous_labels)
    reused = count_reused_labels(results, previous_labels)

    if not args.dry_run:
        if output_path.exists():
            print("[warn] '{0}' already exists and is overwritten.".format(
                output_path))
        write_xlsx(output_path, OUTPUT_HEADERS, rows)

    print_summary(results, rows, output_path, args.dry_run, reused)
    return 0


if __name__ == "__main__":
    sys.exit(main())
