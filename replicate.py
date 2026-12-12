"""One entry point. All paths default to this checkout, independently of cwd."""

import argparse
from pathlib import Path
from hashlib import sha256
import subprocess
import ssl
import sys
import urllib.error
import urllib.request
from src.survey import check, URL
from src.site import reproduce, manifest, payload
from src.serialize import REFERENCE

ROOT = Path(__file__).resolve().parent


def available(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Refusing to overwrite {path}. Choose a new path.")


def write_new(path, content):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as stream:
        stream.write(content)


def check_snapshot():
    folder = ROOT / 'results'
    stored = {p.name: p.read_bytes() for p in folder.iterdir() if p.suffix in ('.csv', '.svg')}
    hashes = manifest(stored)
    if len(stored) != 18 or hashes != (folder / 'checksums.sha256').read_bytes():
        raise ValueError('Aggregate checksum or inventory mismatch')
    for name, expected in REFERENCE.items():
        if sha256(stored[name + '.csv']).hexdigest() != expected:
            raise ValueError('Frozen reference mismatch for ' + name)
    stored['checksums.sha256'] = hashes
    if payload(stored) != (ROOT / 'docs/data.js').read_bytes():
        raise ValueError('Explorer data differ from results')
    print('Snapshot OK. 16 CSVs, two SVGs and explorer data agree.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    commands.add_parser('check', help='verify shipped files without survey data')
    for name in ('fetch', 'verify', 'build'):
        p = commands.add_parser(name)
        p.add_argument(
            '--archive',
            type=Path,
            default=ROOT / 'data/spf.zip',
            help="ECB ZIP file (destination for fetch, input otherwise)",
        )
        if name == 'build':
            p.add_argument(
                '--out', type=Path, required=True, help='new directory for results and website'
            )
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run Python without -O')
    if args.mode == 'check':
        check_snapshot()
        return
    if args.mode == 'fetch':
        available(args.archive)
        ctx = ssl.create_default_context()
        # Some framework builds on macOS ship without a linked CA bundle.
        if (
            sys.platform == 'darwin'
            and not ctx.get_ca_certs()
            and Path('/etc/ssl/cert.pem').is_file()
        ):
            ctx.load_verify_locations(cafile='/etc/ssl/cert.pem')
        try:
            with urllib.request.urlopen(URL, timeout=45, context=ctx) as response:
                raw = check(response.read())
        except urllib.error.URLError as error:
            if sys.platform != 'darwin' or not isinstance(
                error.reason, ssl.SSLCertVerificationError
            ):
                raise
            print("Trying the macOS system trust store via /usr/bin/curl.", file=sys.stderr)
            cmd = ['/usr/bin/curl', '-q', '-fLsS', '--proto', '=https', '--max-time', '60', URL]
            raw = check(subprocess.check_output(cmd))
        write_new(args.archive, raw)
        print('Saved the verified ECB archive to', args.archive)
        return
    if args.mode == 'build':
        available(args.out)
    else:
        check_snapshot()
    files = reproduce(args.archive.read_bytes())
    if args.mode == 'verify':
        for name, content in files.items():
            if (ROOT / name).read_bytes() != content:
                raise ValueError('Reproduction mismatch for ' + name)
        print('Verified every table, both figures, all aggregates and the website payload.')
    else:
        for file in ('index.html', 'styles.css', 'app.js'):
            files['docs/' + file] = (ROOT / 'docs' / file).read_bytes()
        args.out.mkdir(parents=True, exist_ok=False)
        for name, content in files.items():
            write_new(args.out / name, content)
        print('New results and static site written to', args.out.resolve())
    print('112 rounds | 111 transitions | 4442 pairs | 17982 scenarios | 999 event-transitions')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
