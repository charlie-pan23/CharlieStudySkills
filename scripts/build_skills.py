"""Bundle canonical shared helpers into the three operational skills."""
from pathlib import Path
import argparse
import shutil

ROOT = Path(__file__).resolve().parents[1]
NAMES = ['charlie-setup-vault', 'charlie-setup-module', 'charlie-update-module-files']
FILES = ['charlie_tools.py', 'source_tools.py', 'requirements-extract.txt', 'UPSTREAM-LICENSE']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    missing = []
    for name in NAMES:
        for filename in FILES:
            source = ROOT / 'shared' / filename
            target = ROOT / 'skills' / name / 'scripts' / filename
            if args.check:
                if not target.is_file() or source.read_bytes() != target.read_bytes():
                    missing.append(str(target.relative_to(ROOT)))
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        source = ROOT / 'shared' / 'vault-contract.md'
        target = ROOT / 'skills' / name / 'references' / source.name
        if args.check:
            if not target.is_file() or source.read_bytes() != target.read_bytes():
                missing.append(str(target.relative_to(ROOT)))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    if missing:
        print('Bundle drift:\n' + '\n'.join(missing))
        return 1
    print('Three skill bundles ' + ('verified.' if args.check else 'built.'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

