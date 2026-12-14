"""Point the Power BI model to this checkout before its first Desktop refresh.

Run from any folder: python path/to/powerbi/configure_data_path.py
Optional: --root C:/projects/churn-analytics
Use --reset before committing to restore the portable placeholder path.
"""
from pathlib import Path
import argparse
import json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, help='Repository root; defaults to the parent of powerbi/')
    parser.add_argument('--reset', action='store_true', help='Restore the portable placeholder for sharing')
    args = parser.parse_args()
    model_file = Path(__file__).resolve().parent / 'Retail.SemanticModel' / 'model.bim'
    root = (args.root or model_file.parents[2]).resolve()
    if args.reset:
        base = 'C:/projects/churn-analytics'
    else:
        required = ['customer_rfm.csv', 'monthly_sales.csv', 'historical_churn.csv', 'churn_sensitivity.csv']
        missing = [name for name in required if not (root / 'data' / 'processed' / name).is_file()]
        if missing:
            parser.error('Required CSVs are missing from data/processed/: ' + ', '.join(missing))
        base = root.as_posix()
    model = json.loads(model_file.read_text(encoding='utf-8'))
    parameter = next(x for x in model['model']['expressions'] if x['name'] == 'BaseFolder')
    parameter['expression'] = '"' + base.replace('"', '""') + '" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]'
    model_file.write_text(json.dumps(model, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('BaseFolder:', base)
    print('Open powerbi/Retail.pbip in Power BI Desktop, then Home > Refresh.')


if __name__ == '__main__':
    main()
