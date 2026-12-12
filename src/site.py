"""Local, script-readable aggregate data. Keep the survey archive off the site."""

import json
from hashlib import sha256
from .serialize import encode
from .exhibits import exhibits
from .figures import ranges, sensitivity
from .study import compute


def payload(files):
    text = {k: v.decode("utf-8") for k, v in sorted(files.items())}
    # Every CSV field in this frozen export is a comma-free scalar.
    for k, v in text.items():
        if k.endswith(".csv"):
            assert '"' not in v and len({line.count(',') for line in v.splitlines()}) == 1
    js = json.dumps(text, ensure_ascii=True, separators=(',', ':')).replace('<', r'\u003c')
    return ('window.SPF_FILES = ' + js + ';\n').encode()


def manifest(files):
    return ''.join(
        sha256(v).hexdigest() + '  ' + k + '\n' for k, v in sorted(files.items())
    ).encode()


def reproduce(raw):
    data = compute(raw)
    data.update(exhibits(data))
    files = encode(data)
    files['figure_01.svg'] = ranges(data['figure_01'])
    files['figure_02.svg'] = sensitivity(data['figure_02'])
    files['checksums.sha256'] = manifest(files)
    out = {'results/' + k: v for k, v in files.items()}
    out['docs/data.js'] = payload(files)
    return out
