import json
from pathlib import Path

MESSAGES = json.loads(Path(__file__).with_name('reader_messages.json').read_text(encoding='utf-8'))


def reader_message(key):
    return MESSAGES[key]
