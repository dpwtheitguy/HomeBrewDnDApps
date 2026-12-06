#!/usr/bin/env python3
"""Validate the SQLite catalog against its published JSON Schemas."""
import argparse
import json
import sqlite3
import tempfile
from pathlib import Path
from zipfile import ZipFile

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

CATALOG = Path(__file__).resolve().parents[1] / 'catalog'


def validate(schemas, index, source_id=None):
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
    registry = Registry().with_resources(
        (name, Resource.from_contents(schema)) for name, schema in schemas.items()
    )
    validator = Draft202012Validator(schemas['item.schema.json'], registry=registry)
    checked = invalid = 0
    with sqlite3.connect(index.resolve().as_uri() + '?mode=ro', uri=True) as database:
        query = 'SELECT id, data_json FROM items'
        scope = (' WHERE source_id=?', (source_id,)) if source_id else ('', ())
        for item_id, payload in database.execute(query + scope[0] + ' ORDER BY id', scope[1]):
            checked += 1
            errors = list(validator.iter_errors(json.loads(payload)))
            invalid += bool(errors)
            for error in errors:
                location = '/'.join(map(str, error.absolute_path)) or '<record>'
                print(f'{item_id} {location}: {error.message}')
    print(f'{checked:,} records checked, {invalid:,} invalid.')
    return int(bool(invalid) or checked == 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--catalog-dir', type=Path, default=CATALOG)
    inputs.add_argument('--archive', type=Path)
    parser.add_argument('--source-id')
    args = parser.parse_args()
    if args.archive:
        with ZipFile(args.archive) as bundle, tempfile.TemporaryDirectory() as directory:
            manifest = json.loads(bundle.read('manifest.json'))
            schemas = {Path(name).name: json.loads(bundle.read(name)) for name in manifest['files']
                       if name.endswith('.schema.json')}
            index = Path(directory) / 'items.sqlite3'
            index.write_bytes(bundle.read(manifest['database']))
            return validate(schemas, index, args.source_id)
    schemas = {path.name: json.loads(path.read_text()) for path in args.catalog_dir.glob('*.schema.json')}
    return validate(schemas, args.catalog_dir / 'indexes/items.sqlite3', args.source_id)


if __name__ == '__main__':
    raise SystemExit(main())
