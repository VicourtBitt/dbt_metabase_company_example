"""dlt source that reads the company's source-system CSV extracts.

Every column is loaded as text on purpose: the raw layer keeps the data exactly
as the source delivered it, and the dbt staging models do the typing.
"""

import csv
from pathlib import Path

import dlt

DEFAULT_DATA_DIR = str(Path(__file__).resolve().parent.parent / "data" / "source_system")


def read_csv_rows(csv_path):
    with open(csv_path, newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)


def text_columns(csv_path):
    """Declares every CSV column as text so dlt does not infer other types."""
    with open(csv_path, newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    return {name: {"data_type": "text", "nullable": True} for name in header}


def csv_resource(csv_path):
    return dlt.resource(
        read_csv_rows(csv_path),
        name=csv_path.stem,
        write_disposition="replace",
        columns=text_columns(csv_path),
    )


@dlt.source(name="company_source_system")
def company_source_system(data_dir: str = DEFAULT_DATA_DIR):
    return [csv_resource(path) for path in sorted(Path(data_dir).glob("*.csv"))]
