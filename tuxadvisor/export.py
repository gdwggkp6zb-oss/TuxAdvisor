"""Local, opt-in inventory exports; no network or personal identifiers."""
import json
from pathlib import Path

from . import __version__ as VERSION
FIELDS = ('native','model','cpu','cores','threads','ram','ram_installed','ram_usable','ram_available','gpu','disks','board','firmware','secure','distribution','variant','desktop','session_type')

def payload(data, system, runtime):
    return {'schema': 1, 'version': VERSION, 'system': system, 'python_arch': runtime,
            'hardware': {key: data.get(key) for key in FIELDS}}

def save(path, data, system, runtime, report):
    path = Path(path)
    if path.suffix.lower() not in ('.json', '.txt'):
        raise ValueError('Use .json or .txt')
    content = json.dumps(payload(data, system, runtime), ensure_ascii=False, indent=2) if path.suffix.lower() == '.json' else f'TuxAdvisor {VERSION} | {system}\n{report}\n'
    with path.open('x', encoding='utf-8') as file:
        file.write(content)

def compare(a, b):
    if a.get('schema') != 1 or b.get('schema') != 1:
        raise ValueError('Unsupported report schema')
    return {key: [a['hardware'].get(key), b['hardware'].get(key)] for key in FIELDS if a['hardware'].get(key) != b['hardware'].get(key)}
