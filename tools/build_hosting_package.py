"""Build a secret-free upload archive and an optional PRIVATE local backup."""
import argparse
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def archive(destination, files):
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, 'w', ZIP_DEFLATED) as bundle:
        for path in files:
            if path.resolve() != destination:
                bundle.write(path, path.relative_to(ROOT).as_posix())
    with ZipFile(destination) as bundle:
        if bundle.testzip():
            raise RuntimeError('Archive verification failed')
        print(f'{destination.name}: verified {len(bundle.namelist())} files')


def runtime_files():
    files = [ROOT / name for name in ('passenger_wsgi.py', 'wsgi.py', 'requirements.txt',
                                      '.env.production.example', 'HOSTING.md')]
    for folder in ('app', 'tools'):
        files.extend(path for path in (ROOT / folder).rglob('*') if path.is_file()
                     and '__pycache__' not in path.parts and path.suffix != '.pyc')
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--private-backup', type=Path)
    parser.add_argument('--folder', type=Path, help='Also copy upload files into a new empty folder.')
    args = parser.parse_args()
    if args.folder and args.folder.exists() and any(args.folder.iterdir()):
        parser.error('The upload folder must be new or empty; existing files will not be overwritten.')
    if args.private_backup:
        if args.private_backup.resolve().is_relative_to(ROOT):
            parser.error('The private backup must be outside the project.')
        files = [path for path in ROOT.rglob('*') if path.is_file()
                 and not {'.git', 'venv', '__pycache__', 'hosted ready'}.intersection(path.relative_to(ROOT).parts)
                 and path.suffix not in ('.pyc', '.zip')]
        archive(args.private_backup, files)
    files = runtime_files()
    archive(args.output, files)
    if args.folder:
        folder = args.folder.resolve()
        for path in files:
            destination = folder / path.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
        print(f'{folder.name}: prepared {len(files)} upload files')


if __name__ == '__main__':
    main()
