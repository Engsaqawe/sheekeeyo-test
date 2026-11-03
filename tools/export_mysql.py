"""Export PRIVATE MySQL data without exposing credentials on the command line."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import Config
from sqlalchemy.engine import make_url


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--mysqldump', default=shutil.which('mysqldump'))
    args = parser.parse_args()
    url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    if url.get_backend_name() != 'mysql' or not args.mysqldump:
        parser.error('A configured MySQL database and mysqldump utility are required.')
    destination = args.output.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, MYSQL_PWD=url.password or '')
    command = [args.mysqldump, '--host=' + (url.host or 'localhost'),
               '--port=' + str(url.port or 3306), '--user=' + (url.username or ''),
               '--single-transaction', '--no-tablespaces', '--set-gtid-purged=OFF',
               '--column-statistics=0', '--default-character-set=utf8mb4',
               '--result-file=' + str(destination), url.database]
    result = subprocess.run(command, env=environment, capture_output=True)
    if result.returncode or not destination.exists() or not destination.stat().st_size:
        raise SystemExit('Private export failed. Check database access and the mysqldump installation.')
    print('Private MySQL export completed. Never upload it to a public website folder.')


if __name__ == '__main__':
    main()
