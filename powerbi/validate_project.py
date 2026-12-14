"""Validate PBIP/PBIR schemas, data bindings, paths and basic report geometry.

Requires jsonschema: python -m pip install jsonschema
Microsoft schemas are fetched read-only and cached outside the repository.
This is static validation, not Power BI Desktop/DAX/M execution.
"""
from pathlib import Path
from urllib.parse import urldefrag
from urllib.request import urlopen
import argparse
import csv
import hashlib
import json
import tempfile
import warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--schema-cache', type=Path, default=Path(tempfile.gettempdir()) / 'retail-pbir-schemas')
    args = parser.parse_args()
    try:
        import jsonschema
    except ImportError:
        parser.error('Install the optional validation dependency: python -m pip install jsonschema')
    root = Path(__file__).resolve().parent
    cache = args.schema_cache
    cache.mkdir(parents=True, exist_ok=True)
    store = {}
    # Also accepts a pre-populated directory of schemas named arbitrarily.
    for path in cache.glob('*.json'):
        document = json.loads(path.read_text(encoding='utf-8'))
        if '$id' in document:
            store[document['$id']] = document
            store[document['$id'].replace('schema.embedded.json', 'schema-embedded.json')] = document

    def retrieve(url):
        url = urldefrag(url)[0]
        if url in store:
            return store[url]
        allowed = 'https://developer.microsoft.com/json-schemas/'
        if not url.startswith(allowed):
            raise ValueError('Unexpected external schema host: ' + url)
        raw = url.replace(allowed, 'https://raw.githubusercontent.com/microsoft/json-schemas/main/')
        with urlopen(raw, timeout=30) as response:
            document = json.load(response)
        store[url] = document
        if '$id' in document:
            store[document['$id']] = document
        name = hashlib.sha256(url.encode()).hexdigest() + '.json'
        (cache / name).write_text(json.dumps(document), encoding='utf-8')
        return document

    errors = []
    validated = 0
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.suffix not in ('.json', '.pbip', '.pbir', '.pbism'):
            continue
        document = json.loads(path.read_text(encoding='utf-8'))
        if '$schema' not in document:
            continue
        schema = retrieve(document['$schema'])
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            resolver = jsonschema.RefResolver.from_schema(schema, store=store, handlers={'https':retrieve})
            validator = jsonschema.Draft7Validator(schema, resolver=resolver)
            for error in validator.iter_errors(document):
                errors.append(f'{path.relative_to(root)}: {list(error.path)}: {error.message}')
        validated += 1

    model = json.loads((root / 'Retail.SemanticModel' / 'model.bim').read_text(encoding='utf-8'))['model']
    tables = {t['name']: t for t in model['tables']}
    table_fields = {name: {'Column':{x['name'] for x in t['columns']}, 'Measure':{x['name'] for x in t.get('measures', [])}} for name,t in tables.items()}

    def check_fields(value, origin):
        if isinstance(value, dict):
            for kind in ('Column','Measure'):
                if kind in value:
                    ref = value[kind]
                    entity = ref.get('Expression',{}).get('SourceRef',{}).get('Entity')
                    if entity not in table_fields or ref.get('Property') not in table_fields[entity][kind]:
                        errors.append(f'{origin}: unresolved {kind}: {entity}.{ref.get("Property")}')
            for child in value.values():check_fields(child,origin)
        elif isinstance(value,list):
            for child in value:check_fields(child,origin)

    visual_count = 0
    for page_file in (root / 'Retail.Report' / 'definition' / 'pages').glob('*/page.json'):
        page = json.loads(page_file.read_text(encoding='utf-8'))
        for vf in page_file.parent.glob('visuals/*/visual.json'):
            visual = json.loads(vf.read_text(encoding='utf-8'))
            pos = visual['position']
            if min(pos['x'],pos['y'],pos['width'],pos['height']) < 0 or pos['x']+pos['width'] > page['width'] or pos['y']+pos['height'] > page['height']:
                errors.append(str(vf.relative_to(root)) + ': visual extends beyond page bounds')
            check_fields(visual, str(vf.relative_to(root)))
            visual_count += 1
    report_ref=json.loads((root / 'Retail.Report' / 'definition.pbir').read_text(encoding='utf-8'))
    if not (root / 'Retail.Report' / report_ref['datasetReference']['byPath']['path']).resolve().is_dir():
        errors.append('The report semantic-model reference does not resolve.')
    contract={'Customers':'customer_rfm.csv','MonthlySales':'monthly_sales.csv','HistoricalChurn':'historical_churn.csv','Sensitivity':'churn_sensitivity.csv'}
    for name,filename in contract.items():
        data_path = root.parent / 'data' / 'processed' / filename
        if not data_path.is_file():
            errors.append('Missing input: ' + str(data_path.relative_to(root.parent)))
            continue
        with data_path.open(newline='',encoding='utf-8') as handle:
            headers = set(next(csv.reader(handle)))
        missing = table_fields[name]['Column'] - headers
        if missing:errors.append(f'{name}: missing CSV columns {sorted(missing)}')
    if errors:
        print('\n'.join(errors))
        raise SystemExit(1)
    print(f'PASS: {validated} JSON schema documents; {visual_count} visuals; {len(tables)} CSV table contracts; model field bindings and report bounds.')
    print('Not tested here: Power BI Desktop opening/rendering, DAX/M execution and refresh.')


if __name__=='__main__':
    main()
