"""Science names for the meshes inside downloaded models.

Same rules as web/src/labels.js, read from part_labels.json (built by tools/build_part_labels.py).
"""
import json
import re
from functools import lru_cache
from pathlib import Path

UNNAMED_DESCRIPTION = ("The model's creator did not name this piece, so AirLab can't say which structure it is. "
                       "Compare its shape and colour with a labelled diagram.")


@lru_cache(maxsize=1)
def _data():
    try:
        raw = json.loads((Path(__file__).with_name('part_labels.json')).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'generic': set(), 'domains': [], 'glossary': [], 'whole': [], 'models': {}}
    compile_ = lambda rules: [dict(r, rx=re.compile(r['re'])) for r in rules]
    return {'generic': set(raw['generic']),
            'domains': [(d['domain'], re.compile(d['re'])) for d in raw['domains']],
            'glossary': compile_(raw['glossary']), 'whole': compile_(raw['whole']),
            'models': {k: compile_(v) for k, v in raw['models'].items()}}


def normalise(value):
    """Lower-case, split at capitals and trailing numbers, keep only a-z and 0-9."""
    s = re.sub(r'([a-z])([A-Z])', r'\1 \2', str(value or ''))
    s = re.sub(r'([A-Za-z])(\d+)(?=$|[^A-Za-z0-9])', r'\1 \2', s)
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def model_domain(entry):
    groups = [g for group in entry.get('groups') or [] for g in (group if isinstance(group, (list, tuple)) else [group])]
    text = normalise(' '.join([entry.get('name', '')] + [str(g) for g in groups]))
    return next((d for d, rx in _data()['domains'] if rx.search(text)), 'body')


def whole_label(entry):
    """The label for the whole model: single-piece models, or the largest piece when none are named."""
    title = re.sub(r'[^a-z0-9.]+', ' ', str(entry.get('name') or 'Model').lower())
    for rule in _data()['whole']:
        if rule['rx'].search(title):
            return rule['name'], rule['description']
    name = re.sub(r'\s+', ' ', re.sub(r'[_|]+', ' ', str(entry.get('name') or 'Model'))).strip()[:60]
    return name, (f"A 3D model from {entry.get('provider') or 'an online library'}. "
                  "Its creator did not name its parts, so AirLab shows it as one object.")


def part_label(entry, domain, candidates):
    """Name one mesh from [mesh name, *material names, *parent names]. Returns (name, description) or None."""
    data = _data()
    parts = [p for p in (normalise(c) for c in candidates) if p]
    path = ' | '.join(parts)
    for rule in data['models'].get(entry.get('id'), []):
        if rule['rx'].search(path):
            return (rule['name'], rule['description']) if rule['name'] else None
    for text in parts:
        for rule in data['glossary']:
            if (not rule.get('domains') or domain in rule['domains']) and rule['rx'].search(text):
                return rule['name'], rule['description']
    words = [w for w in (parts[0] if parts else '').split() if len(w) > 2 and w.isalpha() and w not in data['generic']]
    if words and len(''.join(words)) >= 4:
        return (' '.join(w.capitalize() for w in words[:4]),
                "This is the name the model's creator gave this piece. AirLab has not checked it.")
    return None
