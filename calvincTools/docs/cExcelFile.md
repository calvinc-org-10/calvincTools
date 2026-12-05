# `cExcelFile` API Documentation

`cExcelFile` subclasses [`openpyxl.Workbook`](https://openpyxl.readthedocs.io/) and adds helpers for exporting lists or Qt table models to worksheets, validating and processing worksheet data, and inserting processed records through the project's SQLAlchemy `Repository`.

**Module:** `calvincTools.utils.Excel`

```python
from calvincTools.utils.Excel import (
    cExcelFile,
    SprdsheetFldDescriptor,
    svfromws_errorRecord,
)
```

`SprdsheetFldDescriptor` and `svfromws_errorRecord` are module-level types; they are not nested in `cExcelFile`.

## Types and attributes

### `SprdsheetFldDescriptor`

Describes how a spreadsheet column maps to and is processed as a model field.

```python
SprdsheetFldDescriptor(
    ModelFldName,
    CalculatedFld=None,
    AllowedTypes=None,
    ExcelFormat=None,
    CleanProc=None,
)
```

| Attribute | Meaning |
|---|---|
| `ModelFldName` (`str`) | Target model field name. |
| `CalculatedFld` (`bool`, default `False`) | Marks a field computed during import rather than read from a worksheet column. |
| `AllowedTypes` (`tuple`, default `(str,)`) | Types accepted for the cleaned value. |
| `ExcelFormat` (`str \| None`, default `None`) | Optional key into `cExcelFile.EXCEL_FORMATS`, such as `"currency"` or `"date"`. Unknown keys are logged and not applied. |
| `CleanProc` (callable or `None`) | Optional import cleaner, called with `(spreadsheet_field, model_field, value, rowdict)`. |

When importing, a cleaner may return `(include_field, cleaned_value)`. A non-tuple result is included when it is not `None`; the resulting value must still match `AllowedTypes`. A `None` result or a disallowed type omits the field from that record. `AllowedTypes` should be a non-empty tuple; otherwise the import check falls back to `(str,)`.

### `svfromws_errorRecord`

Dataclass returned in import error lists.

| Attribute | Type | Meaning |
|---|---|---|
| `error_type` | `str` | Error category, such as `"worksheet"`, `"validation"`, or `"insertion"`. |
| `error_message` | `str` | Human-readable error message. |
| `row_number` | `int \| None` | Related row or batch number, when supplied. |
| `incoming_row` | `dict \| None` | Mapped input values for a row-level validation error. |
| `processed_row` | `dict \| None` | Cleaned values for a row-level validation error. |

### Workbook attributes and format constants

`num_rows`, `nRows`, and `nRowsSkipped` are set by `save_to_listofdict`. They are `None` before processing. `num_rows` is the worksheet's `max_row` (including the header); `nRows` counts iterated data rows; `nRowsSkipped` counts rows skipped for missing required values or a rejected validation callback.

`SprdsheetFlds` holds the active mapping from spreadsheet header to `SprdsheetFldDescriptor`. Supplying this mapping to an import method assigns it to the workbook.

`ExcelWorkbook_fileext` is the module-level extension constant `".XLSX"`. The class-level `EXCEL_FORMATS` maps `"currency"`, `"percentage"`, `"date"`, `"datetime"`, `"integer"`, and `"decimal"` to Excel number-format strings.

## Exporting workbook data

### `load_from_listofdict`

```python
load_from_listofdict(
    qlist,
    wsName=None,
    freezecols=0,
    auto_adjust=True,
    SprdsheetFlds=None,
    auto_format=True,
) -> bool
```

Creates a new worksheet and writes a list of dictionaries. The first dictionary supplies the headers, and each dictionary's values supply a row; provide dictionaries with consistent keys and key order.

| Argument | Meaning |
|---|---|
| `qlist` | List of row dictionaries. |
| `wsName` | Requested worksheet name. If omitted, `"Sheet"` is used as the base name. A collision is resolved by appending a number (or, for the default name, parentheses and a number). |
| `freezecols` | Number of leading columns to freeze in addition to the header. For non-empty input, zero or less freezes only the header. |
| `auto_adjust` | Automatically set column widths from content (default `True`), capped at 50 characters. |
| `SprdsheetFlds` | Optional descriptors used by `auto_format` to choose column number formats. |
| `auto_format` | Apply explicit descriptor `ExcelFormat` values or infer a format from the first row's value and the descriptor's `AllowedTypes` (default `True`). Requires `SprdsheetFlds`. |

The header is bold with a grey fill, and the header/column freeze is set for non-empty input. Format inference covers `int`, `float`, `datetime`, and `date`; `bool` has no dedicated inferred format, though Python's `bool`-is-an-`int` relationship means a Boolean can match `int` when `AllowedTypes` includes `int`. The method returns `True` after creating the worksheet, including when `qlist` is empty (in which case it writes no header or data).

```python
rows = [
    {"Product": "Widget", "Price": 9.99, "Quantity": 100},
    {"Product": "Gadget", "Price": 19.99, "Quantity": 50},
]
fields = {
    "Price": SprdsheetFldDescriptor(
        "price", AllowedTypes=(float,), ExcelFormat="currency"
    ),
}

wb = cExcelFile()
wb.load_from_listofdict(
    rows,
    wsName="Inventory",
    freezecols=1,
    SprdsheetFlds=fields,
)
wb.save("inventory.xlsx")
```

### `load_from_SQLAlchModel`

```python
load_from_SQLAlchModel(
    qset,
    wsName=None,
    freezecols=0,
    auto_adjust=True,
    SprdsheetFlds=None,
    auto_format=True,
) -> bool
```

Accepts a `QAbstractTableModel` (converted with `getDataAsList()`), a list, or an unsupported value. Lists whose first item is not a dictionary are converted using each item's `__dict__`; if that conversion fails, the list becomes empty. The resulting list is passed to `load_from_listofdict` with the export options above. Returns `False` for an unsupported input type; otherwise returns the delegated method's result.

### `load_from_file`

```python
@classmethod
load_from_file(cls, filename, *args, **kwargs) -> cExcelFile | None
```

Loads a workbook with `openpyxl.load_workbook`, forwarding extra arguments and keyword arguments to it, then returns the workbook as a `cExcelFile`. On failure, logs an error and returns `None`.

```python
wb = cExcelFile.load_from_file("existing_file.xlsx", data_only=True)
if wb is not None:
    for row in wb.active.iter_rows(values_only=True):
        print(row)
```

### `auto_adjust_columns`

```python
auto_adjust_columns(ws, max_width=50) -> None
```

Sets each worksheet column width based on its longest cell value, adding two characters of padding and limiting the width to `max_width`. A non-worksheet input logs a warning and is ignored.

## Validating and processing worksheet data

### `validate_worksheet`

```python
validate_worksheet(
    WksheetName=None,
    SprdsheetFlds=None,
    required_columns=None,
) -> tuple[bool, list[str]]
```

Checks that the selected worksheet has a header and at least one data row. When descriptors are supplied, it also checks required model fields (mapped through `SprdsheetFlds`) and duplicate recognized spreadsheet headers. Returns `(is_valid, error_messages)`.

**Worksheet selection note:** if `WksheetName` is `None` or is not in the workbook, the implementation uses the active worksheet. It does not report a missing named worksheet as an error.

### `cleanupfld`

```python
cleanupfld(spshtFldNm, dbFldNm, val, rowdict) -> tuple[bool, Any]
```

Applies the descriptor cleaner, if present, normalizes its return value, and checks the result against `AllowedTypes`. Returns `(use_field, cleaned_value)`. If the spreadsheet field has no descriptor, it returns `(True, val)` unchanged. The `rowdict` passed to a cleaner contains mapped model field names and values for the row.

### `save_to_listofdict`

```python
save_to_listofdict(
    WksheetName,
    SprdsheetFlds=None,
    required_columns=None,
    progress_interval=100,
    progress_callback=None,
    validation_callback=None,
) -> tuple[list[dict[str, Any]], list[svfromws_errorRecord]]
```

Processes worksheet rows into model-field dictionaries and returns two separate lists: `(records, errors)`. This does **not** return a single list containing special `$error` dictionaries.

| Argument | Meaning |
|---|---|
| `WksheetName` | Worksheet name; if absent from the workbook, processing falls back to the active worksheet. |
| `SprdsheetFlds` | Optional mapping of spreadsheet header names to descriptors. |
| `required_columns` | Model field names that must be mapped to worksheet columns and have non-empty values in each included row. |
| `progress_interval` | Print progress every this many data rows and invoke `progress_callback` when callable. Default `100`. |
| `progress_callback` | Called as `progress_callback(current_data_row, worksheet_max_row)` at progress intervals. |
| `validation_callback` | Called with each cleaned record; return truthy to include it, false to skip and record a validation error. |

Processing behavior:

- Headers are mapped through `SprdsheetFlds`; required columns are model field names, not header names.
- Missing required headers return no records and one `"worksheet"` error.
- When a duplicate header maps to a required model field, the first mapping is kept and a warning is logged. Other duplicate mappings are not rejected through a separate error result.
- Rows with `None` or `""` in a required field are skipped and counted in `nRowsSkipped`, without a per-row error record.
- Field cleaners/type checks run for mapped fields. Fields excluded by cleaning or type validation are omitted from the record.
- Descriptors marked `CalculatedFld=True` are evaluated after worksheet fields, with `None` as their input value and the row dictionary supplied to the cleaner.
- Rows rejected by `validation_callback` are skipped, counted, and added to `errors` with `error_type="validation"`, row number, mapped input, and processed record.
- A missing named worksheet also falls back to the active worksheet. If no active worksheet exists, the method returns a `"worksheet"` error.

```python
fields = {
    "First Name": SprdsheetFldDescriptor("first_name", AllowedTypes=(str,)),
    "Email": SprdsheetFldDescriptor("email", AllowedTypes=(str,)),
}

wb = cExcelFile.load_from_file("people.xlsx")
if wb is not None:
    records, errors = wb.save_to_listofdict(
        "People",
        SprdsheetFlds=fields,
        required_columns=["first_name"],
        validation_callback=lambda record: record.get("email") is not None,
    )
    print(f"Rows processed: {wb.nRows}; skipped: {wb.nRowsSkipped}")
    for error in errors:
        print(error.error_type, error.error_message)
```

## Importing to SQLAlchemy

### `save_to_SQLAlchemyModel`

```python
save_to_SQLAlchemyModel(
    ssnmaker,
    TargetModel,
    WksheetName,
    SprdsheetFlds=None,
    required_columns=None,
    progress_interval=100,
    progress_callback=None,
    validation_callback=None,
    batch_size=1000,
    dry_run=False,
) -> list[svfromws_errorRecord]
```

Processes rows using `save_to_listofdict`, then inserts valid records through `Repository.bulk_add_from_listofdict` in batches. Returns the row-processing and insertion errors; successful records are not included in the return value.

`batch_size` controls the number of records submitted per batch. With `dry_run=True`, processing still runs and valid records are counted/logged, but no database inserts are attempted. An insertion exception is logged, represented by an `"insertion"` error record, and does not prevent later batches from being attempted.

```python
errors = wb.save_to_SQLAlchemyModel(
    ssnmaker=Session,
    TargetModel=Customer,
    WksheetName="Customers",
    SprdsheetFlds=fields,
    required_columns=["name", "email"],
    batch_size=500,
    dry_run=False,
)

for error in errors:
    print(error.error_type, error.error_message)
```

## Current behavior notes

- `load_from_file` logs failures and returns `None`; check the return value before using the workbook.
- A required-field row skip is counted but is not returned as an error record. A validation-callback rejection is returned as an error record.
- Import methods accept `None`/unknown worksheet names by falling back to the active worksheet rather than failing on the requested name.
- `progress_interval` is used as a modulo divisor; pass a positive integer.
- The database import's insertion error `row_number` identifies the batch number, not a worksheet row.

## Related APIs

- [`openpyxl.Workbook`](https://openpyxl.readthedocs.io/)
- [`SQLAlchemyTableModel`](../utils/cQModels.py)
- [`Repository`](../database.py)
