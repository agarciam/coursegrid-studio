"""Read the public XLSX and CSV schemas and retain a hash of the parsed bytes."""
import csv
import hashlib
import io
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .domain import InputError, require
from .localized import COMMON, TABLES, translate

# Required headers first. Remaining fields may be omitted or left blank.
SCHEMA = {
    "days": ("day", "order"),
    "periods": ("period start end", ""),
    "instructors": ("id", "name max_daily min_weekly max_weekly active allow_no_response gap_penalty"),
    "groups": ("id size", "name max_daily"),
    "rooms": ("id capacity type", "name"),
    "courses": ("id group sessions duration",
                "name subject instructor room_type distinct_days max_daily consecutive min_block"),
    "subjects": ("id", "name semester"),
    "eligibility": ("instructor subject", "rank status experience response_id"),
    "blocks": ("entity id", "day period"),
    "fixed": ("course period", "session day room"),
    "preferences": ("entity id penalty", "day period"),
    "settings": ("key value", ""),
    "reception": ("instructor status", "response_id date detail allow_duplicate_subjects errors"),
    "availability": ("instructor day period decision response_id", "answer"),
}
CORE = ("days", "periods", "instructors", "groups", "rooms", "courses")


def headers(table):
    return " ".join(SCHEMA[table]).split()


def cell_text(value):
    return "" if value is None else str(value).strip()


def _rows(table, source_rows, *, localized):
    rows = iter(source_rows)
    header = [cell_text(value) for value in next(rows, ())]
    while header and not header[-1]:
        header.pop()
    if localized:
        header = [COMMON.get(field, field) for field in header]
    known = set(headers(table))
    required = set(SCHEMA[table][0].split())
    require(required <= set(header), f"{table}: missing columns {', '.join(sorted(required - set(header)))}.")
    require(len(header) == len(set(header)) and "" not in header,
            f"{table}: use unique, nonempty column headers.")
    # Capture exports can carry metadata columns. The optimizer reads only its schema.
    for number, row in enumerate(rows, start=2):
        values = [cell_text(value) for value in row]
        require(not any(values[len(header):]), f"{table}, row {number}: a value has no column header.")
        record = {key: "" for key in known}
        record.update({field: translate(field, value) if localized else value
                       for field, value in zip(header, values) if field in known})
        if any(record.values()):
            for key in required:
                require(bool(record[key]), f"{table}, row {number}: {key} is required.")
            yield record


def read_tables(path):
    """Return rows and SHA-256 of the source bytes used for this run."""
    path = Path(path)
    tables = {}
    digest = hashlib.sha256()
    if path.is_dir():
        for file in sorted(path.iterdir()):
            name = file.stem
            table = TABLES.get(name, name)
            if file.suffix.lower() != ".csv" or table not in SCHEMA:
                continue
            require(table not in tables, f"Multiple inputs for table {table}.")
            raw = file.read_bytes()
            digest.update(file.name.encode("utf-8") + b"\0" + len(raw).to_bytes(8, "big") + raw)
            try:
                content = io.StringIO(raw.decode("utf-8-sig"), newline="")
                tables[table] = list(_rows(table, csv.reader(content, strict=True), localized=name in TABLES))
            except (csv.Error, UnicodeError) as error:
                raise InputError(f"{file.name}: use a comma-separated UTF-8 CSV ({error}).") from error
    else:
        require(path.suffix.lower() == ".xlsx", "Use an .xlsx workbook or a folder of CSV tables.")
        raw = path.read_bytes()
        digest.update(raw)
        try:
            book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        except (InvalidFileException, BadZipFile, KeyError) as error:
            raise InputError(f"Cannot read XLSX workbook {path.name}: {error}") from error
        try:
            for sheet in book:
                name = sheet.title
                table = TABLES.get(name, name)
                if table in SCHEMA:
                    require(table not in tables, f"Multiple inputs for table {table}.")
                    tables[table] = list(_rows(table, sheet.values, localized=name in TABLES))
        finally:
            book.close()
    missing = set(CORE) - tables.keys()
    require(not missing, f"Missing input tables {', '.join(sorted(missing))}.")
    return tables, digest.hexdigest()
