"""Small shared IO helpers for optional host review workflows (Python 3.9+)."""
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile

# Resolve the existing trusted implementation from this complete delivery.
SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/ecology-meta-extraction/scripts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import extraction as ex
import content_inventory as inventory
import review_decisions as ledger


def load(path):
    path = Path(path)
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Review JSON exceeds 32 MiB limit')
    return ex.load(path)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def csv_safe(value):
    text = '' if value is None else str(value)
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else text


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: csv_safe(row.get(k, '')) for k in columns})


def read_csv(path, columns):
    if Path(path).stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Review CSV exceeds 32 MiB limit')
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(columns):
            raise ValueError('Review CSV columns differ from the template')
        rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError('Malformed CSV row width')
    return rows


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value, label):
    require(isinstance(value, str) and bool(value.strip()), label + ' must be nonempty text')
    return value


def pin(base, name):
    path = inventory._file(Path(base), name)
    return dict(path=name, sha256=ex.digest(path), bytes=path.stat().st_size)


def check_pin(base, item):
    require(set(item) == {'path', 'sha256', 'bytes'}, 'Invalid review file pin')
    actual = pin(base, item['path'])
    require(actual == item, 'Review file pin mismatch: ' + item['path'])
    return Path(base) / item['path']


@contextmanager
def publish(out):
    out = ledger._new_out(out)
    with tempfile.TemporaryDirectory(prefix='.review-workspace-', dir=out.parent) as temporary:
        stage = Path(temporary) / 'result'
        stage.mkdir()
        yield stage
        inventory._publish(stage, out)


def extraction_input(path):
    path = inventory._input(path)
    data = load(path)
    errors, warnings = ex.validate(data, path.parent, check_files=True)
    require(not errors, '; '.join(errors))
    return path, data, warnings
