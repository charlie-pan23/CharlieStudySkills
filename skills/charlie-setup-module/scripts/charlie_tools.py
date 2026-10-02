#!/usr/bin/env python3
"""Charlie Study: portable, local vault operations (Python 3.9+)."""
import argparse
import contextlib
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import source_tools

VERSION = 1
FIELDS = ['Code', 'Module name', 'Aliases', 'Status', 'Knowledge summarize', 'Folder']
KINDS = {'lecture': 'LectureSlides', 'assignment': 'Assignments',
         'tutorial': 'Tutorials', 'lab': 'Labs', 'reading': 'Readings',
         'formula': 'FormulaSheets', 'notice': 'Notices', 'other': 'Other',
         'exam': '', 'quiz': ''}


class WarningStop(ValueError):
    pass


def clean(value, label='value'):
    value = str(value).strip()
    if not value or any(c in value for c in '\r\n') or '<!--' in value:
        raise ValueError('Invalid single-line ' + label)
    return value


def safe_path(root, relative):
    root = Path(root).resolve()
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or ':' in str(relative):
        raise ValueError('Expected a relative path: ' + str(relative))
    target = root / rel
    cursor = target
    while cursor != root:
        if cursor.is_symlink() or (hasattr(cursor, 'is_junction') and cursor.is_junction()):
            raise ValueError('Symlink/junction path refused: ' + str(cursor))
        cursor = cursor.parent
    if not source_tools.inside(target, root):
        raise ValueError('Path escapes vault')
    return target


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError('Refusing symlink write')
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=path.parent, delete=False) as f:
            name = f.name
            f.write(text)
        os.replace(name, path)
    finally:
        if name and Path(name).exists():
            Path(name).unlink()


def block(text, name, body):
    start, end = '<!-- charlie:' + name + ' -->', '<!-- /charlie:' + name + ' -->'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Missing/duplicate managed block: ' + name)
    a, b = text.index(start) + len(start), text.index(end)
    if a > b:
        raise ValueError('Invalid block order')
    return text[:a] + '\n' + body.strip() + '\n' + text[b:]


def section(name, body=''):
    return '<!-- charlie:' + name + ' -->\n' + body + '\n<!-- /charlie:' + name + ' -->\n'


def cell(value):
    return html.escape(str(value), quote=False).replace('|', '&#124;')


def table(rows):
    lines = ['| ' + ' | '.join(FIELDS) + ' |', '| ' + ' | '.join(['---'] * len(FIELDS)) + ' |']
    for r in rows:
        values = [r['code'], r['name'], json.dumps(r['aliases'], ensure_ascii=False),
                  r['status'], r['summary'], r['folder']]
        lines.append('| ' + ' | '.join(cell(x) for x in values) + ' |')
    return '\n'.join(lines)


def load_vault(vault):
    root = Path(vault).expanduser().resolve()
    content = safe_path(root, 'CONTENT.md')
    if not content.is_file():
        raise ValueError('Not a Charlie Study vault: ' + str(root))
    text = content.read_text(encoding='utf-8-sig')
    if 'charlie_schema: 1' not in text or 'mode: schoolwork' not in text:
        raise ValueError('Unsupported vault schema/mode')
    start, end = '<!-- charlie:modules -->', '<!-- /charlie:modules -->'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Invalid module registry markers')
    rows = []
    region = text.split(start, 1)[1].split(end, 1)[0]
    lines = [x.strip() for x in region.splitlines() if x.strip()]
    if len(lines) < 2 or [x.strip() for x in lines[0].strip('|').split('|')] != FIELDS:
        raise ValueError('Invalid module registry header')
    for line in lines[2:]:
        values = [html.unescape(x.strip()) for x in line.strip('|').split('|')]
        if len(values) != 6:
            raise ValueError('Malformed module registry row')
        code, name, aliases, status, summary, folder = values
        aliases = json.loads(aliases)
        if not isinstance(aliases, list) or not all(isinstance(x, str) and x.strip() for x in aliases):
            raise ValueError('Aliases must be a JSON array of strings')
        validate_code(code)
        if code != code.upper() or status not in {'processing', 'finished'}:
            raise ValueError('Invalid module code/status')
        if folder != code.lower():
            raise ValueError('Folder must match the lowercase module code')
        safe_path(root, folder)
        rows.append(dict(code=code, name=name, aliases=aliases, status=status, summary=summary, folder=folder))
    if len({r['code'] for r in rows}) != len(rows):
        raise ValueError('Duplicate module code; use a separate vault for another academic year')
    return root, text, rows


def validate_code(code):
    code = clean(code, 'module code').upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9]{1,39}', code) or not re.search(r'\d', code):
        raise ValueError('Module code requires uppercase letters and digits, e.g. ELEC362')
    return code


def resolve(rows, query):
    q = clean(query).casefold()
    matches = [r for r in rows if r['code'].casefold() == q]
    if not matches:
        matches = [r for r in rows if r['name'].casefold() == q]
    if not matches:
        matches = [r for r in rows if r['status'] == 'processing' and
                   (q in {x.casefold() for x in r['aliases']} or
                    (re.search(r'\d+$', r['code']) and re.search(r'\d+$', r['code']).group() == q))]
    if len(matches) != 1:
        raise ValueError('Ambiguous module: ' + ', '.join(r['code'] for r in matches) if matches
                         else 'No matching module; use its full code')
    return matches[0]


@contextlib.contextmanager
def locked(root):
    lock = safe_path(root, '.charlie-operation.lock')
    try:
        with lock.open('x', encoding='utf-8') as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        raise ValueError('Another operation is active. Inspect a stale lock before removing it.')
    try:
        yield
    finally:
        lock.unlink()


def init_vault(vault, confirmed_path, mode='schoolwork'):
    if mode != 'schoolwork':
        raise ValueError('others is not implemented; no vault was created')
    root = Path(vault).expanduser().resolve()
    if not confirmed_path or Path(confirmed_path).expanduser().resolve() != root:
        raise ValueError('User must confirm this exact vault path before initialization')
    # Traverse existing parents as well, so confirmation cannot hide a symlink target.
    for p in [Path(vault).expanduser().absolute(), *Path(vault).expanduser().absolute().parents]:
        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()):
            raise ValueError('Choose a vault path without symlinks/junctions')
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError('Initialization requires a new or empty directory; existing files are preserved')
    root.mkdir(parents=True, exist_ok=True)
    atomic_write(root / 'CONTENT.md', '---\ncharlie_schema: 1\nmode: schoolwork\n---\n\n'
                 '# Knowledge Base\n\n[[Todo|Tasks and dates]]\n\n'
                 'Modules are listed below. Status describes the module lifecycle, not mastery.\n\n' + section('modules', table([])))
    atomic_write(root / 'Todo.md', '# Tasks and Dates\n\n[[CONTENT|Knowledge base]]\n\n'
                 'The only task list in this vault. Due dates remain unknown until evidenced.\n\n')
    return {'created': str(root), 'mode': mode}


def registry_path(root, m):
    return safe_path(root, m['folder'] + '/Maintenance/source-registry.json')


def load_sources(root, m):
    data = json.loads(registry_path(root, m).read_text(encoding='utf-8'))
    if data.get('schema_version') != VERSION or not isinstance(data.get('sources'), list):
        raise ValueError('Unsupported source registry')
    return data


def ensure_originals(root, data):
    for s in data['sources']:
        for v in s['versions']:
            p = safe_path(root, v['path'])
            if not p.is_file() or source_tools.sha256(p) != v['sha256']:
                raise ValueError('Registered original missing/changed: ' + v['path'] +
                                 '. Restore it before importing a new version; a hash is not a backup.')


def add_module(vault, code, name, aliases):
    code = validate_code(code)
    name = clean(name, 'English module name')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 &,:()\-\'/]*', name):
        raise ValueError('Supply the full English module name')
    name = ' '.join(w[:1].upper() + w[1:] for w in name.split())
    aliases = list(dict.fromkeys(clean(x, 'alias') for x in aliases))
    if not aliases or not any(re.search(r'[\u3400-\u9fff]', x) for x in aliases):
        raise ValueError('Supply at least one Chinese name/abbreviation')
    root, _, _ = load_vault(vault)
    with locked(root):
        root, text, rows = load_vault(root)
        if any(r['code'] == code for r in rows):
            raise ValueError('Module already exists: ' + code)
        folder = code.lower()
        target = safe_path(root, folder)
        if target.exists():
            raise ValueError('Module directory already exists; preserved')
        m = dict(code=code, name=name, aliases=aliases, folder=folder, status='processing',
                 summary='Unassessed: no school materials reviewed yet.')
        for part in ['Lessons', 'Topics', 'Practice', 'Personal', 'Assets', 'Assignments',
                     'Sources/Original/LectureSlides', 'Sources/Original/Assignments',
                     'Sources/Extracted', 'Maintenance']:
            (target / part).mkdir(parents=True, exist_ok=True)
        atomic_write(target / 'Course.md', '# ' + code + ' — ' + name + '\n\n[[CONTENT|All modules]] · [[Todo|Tasks and dates]]\n\n'
                     + section('overview', module_identity(m))
                     + '\n## Learning route\n\n' + section('route', 'Materials have not yet been reviewed.\n\n'
                     + '[[' + folder + '/Learning profile|Learning profile]] · [[' + folder + '/Maintenance/Progress|Build progress]]')
                     + '\n## Assessments\n\n' + section('assessments', 'No assessments recorded yet.'))
        atomic_write(target / 'Learning profile.md', '# Learning Profile\n\nGoal and prerequisites: unassessed.\n\n'
                     'Notes: English first; important concepts receive Chinese explanations.\n\n'
                     'Mastery: record evidence from actual attempts, not note generation.\n')
        atomic_write(target / 'Maintenance/Progress.md', '# Build Progress\n\n' + section('sources', 'No sources imported.'))
        atomic_write(target / 'Maintenance/Coverage.md', '# Source Coverage\n\n'
                     'Record each substantive source item, locator, prerequisites, teaching destination and verification state.\n')
        atomic_write(target / 'Maintenance/Questions.md', '# Question Registry\n\n'
                     'Record stable source/question IDs, subparts, practice destination and answer provenance.\n')
        save_sources(root, m, {'schema_version': VERSION, 'sources': []})
        atomic_write(root / 'CONTENT.md', block(text, 'modules', table(rows + [m])))
    return m


def change_module(vault, query, field, value):
    root, _, _ = load_vault(vault)
    with locked(root):
        root, text, rows = load_vault(root)
        m = resolve(rows, query)
        if field == 'status' and value not in {'processing', 'finished'}:
            raise ValueError('Status must be processing or finished')
        m[field] = clean(value)
        atomic_write(root / 'CONTENT.md', block(text, 'modules', table(rows)))
        sync_course_identity(root, m)
    return m


def module_identity(m):
    aliases = ', '.join(m['aliases']) if m['aliases'] else 'None recorded'
    return ('- **Module code:** `' + m['code'] + '`\n'
            '- **Module name:** ' + m['name'] + '\n'
            '- **Aliases:** ' + aliases + '\n'
            '- **Status:** `' + m['status'] + '`\n'
            '- **Knowledge summarize:** ' + m['summary'])


def sync_course_identity(root, m):
    course = safe_path(root, m['folder'] + '/Course.md')
    if course.is_file():
        atomic_write(course, block(course.read_text(encoding='utf-8'), 'overview',
                                   module_identity(m)))


def save_sources(root, m, data):
    atomic_write(registry_path(root, m), json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    lines = ['# Sources', '', '| ID | Kind | Original | Review |', '| --- | --- | --- | --- |']
    pending = []
    for s in data['sources']:
        shared = s.get('shared_units') or []
        kind_label = s['kind']
        if shared and len(shared) > 1:
            kind_label += ' (shared: ' + '–'.join(shared) + ')'
        for v in s['versions']:
            lines.append('| ' + s['id'] + ' v' + str(v['version']) + ' | ' + kind_label +
                         ' | [[' + v['path'] + ']] | ' + v['review'] + ' |')
        if s['versions'][-1]['review'] != 'checked':
            pending.append(s['id'])
    atomic_write(safe_path(root, m['folder'] + '/Maintenance/Sources.md'), '\n'.join(lines) + '\n')
    progress = safe_path(root, m['folder'] + '/Maintenance/Progress.md')
    text = progress.read_text(encoding='utf-8')
    body = 'Pending source review: ' + ', '.join(pending) if pending else 'No pending imported source versions.'
    atomic_write(progress, block(text, 'sources', body))


def normalize_shared_units(kind, unit, shared_units=None):
    if kind != 'lecture' and shared_units and len(shared_units) > 0:
        raise ValueError('Shared units are supported only for lecture material')
    if kind != 'lecture':
        return [unit] if unit else []
    if not unit or not re.fullmatch(r'L[1-9]\d*', unit):
        raise ValueError('Expected unit such as L1; put Lecture 1a/1b together under L1')
    values = [unit] + list(shared_units or [])
    for value in values:
        if not re.fullmatch(r'L[1-9]\d*', value):
            raise ValueError('Shared lecture units must look like L1, L2, ...')
    result = []
    for value in values:
        if value not in result:
            result.append(value)
    return result


def destination_group(m, kind, unit, shared_units=None):
    if kind not in KINDS:
        raise ValueError('Unsupported material kind')
    if kind in {'lecture', 'assignment', 'tutorial', 'lab'}:
        prefixes = {'lecture': 'L', 'assignment': 'A', 'tutorial': 'T', 'lab': 'Lab'}
        prefix = prefixes[kind]
        if not unit or not re.fullmatch(re.escape(prefix) + r'[1-9]\d*', unit):
            raise ValueError('Expected unit such as ' + prefix + '1; put Lecture 1a/1b together under L1')
    elif unit:
        raise ValueError('This material kind has no numbered unit')
    if kind == 'lecture':
        normalize_shared_units(kind, unit, shared_units)
    elif shared_units and len(shared_units) > 1:
        raise ValueError('Shared units are supported only for lecture material')
    parts = [m['folder'], 'Sources', 'Original', KINDS[kind], unit or '']
    return '/'.join(x for x in parts if x)

def extract_original(path, destination):
    try:
        if path.suffix.lower() in {'.py', '.c', '.h', '.cpp', '.m', '.v', '.sv', '.r', '.csv', '.json'}:
            text = path.read_text(encoding='utf-8-sig')
            data = {'sha256': source_tools.sha256(path), 'units': [{'locator': 'document', 'text': text,
                    'empty_text': not bool(text.strip())}], 'semantic_review': 'not-performed',
                    'warnings': ['Source code/data was read as text, never executed.']}
        else:
            data = source_tools.extract_file(path)
        atomic_write(destination, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        return {'status': 'text-extracted', 'empty_units': sum(x['empty_text'] for x in data['units']),
                'warnings': data.get('warnings', [])}
    except Exception as exc:
        return {'status': 'needs-reader', 'reason': str(exc)}


def import_files(vault, query, source, kind, unit=None, shared_units=None, preview=False):
    root, _, _ = load_vault(vault)
    normalized_shared = normalize_shared_units(kind, unit, shared_units)
    # Preview is intentionally read-only: it uses the same collision and identity planning
    # as a real import, but never acquires a write lock or writes registry/files.
    lock_context = contextlib.nullcontext() if preview else locked(root)
    with lock_context:
        root, _, rows = load_vault(root)
        m = resolve(rows, query)
        if m['status'] == 'finished':
            raise WarningStop(m['code'] + ' is finished; new material was requested from ' + str(source) +
                              '. No files were imported and status was not changed.')
        group = destination_group(m, kind, unit, normalized_shared)
        target_root = safe_path(root, group)
        src = Path(source).expanduser()
        if src.is_symlink() or not src.exists():
            raise ValueError('Source must exist and cannot be a symlink')
        src = src.resolve()
        if src.is_dir() and source_tools.inside(root, src):
            raise ValueError('Source directory contains the vault')
        in_place = source_tools.inside(src, root)
        if in_place and not source_tools.inside(src, target_root):
            raise ValueError('An in-vault source must already be in its canonical Original group')
        data = load_sources(root, m)
        ensure_originals(root, data)
        files, skipped = source_tools.collect(src) if src.is_dir() else ([src], [])
        if not files:
            raise ValueError('No source files found')
        group_units = normalized_shared
        group_key_unit = (unit or '') if len(group_units) <= 1 else 'shared-' + '-'.join(
            sorted(group_units, key=lambda value: int(value[1:])))
        incoming_base = target_root if in_place else (src if src.is_dir() else src.parent)
        incoming_keys = {kind + ':' + group_key_unit + ':' + p.relative_to(incoming_base).as_posix() for p in files}
        registered_paths = {v['path']: s for s in data['sources'] for v in s['versions']}
        plans, unchanged, reserved = [], [], {}
        planned_ids = []
        for path in files:
            rel = path.relative_to(incoming_base).as_posix()
            if any(c in rel for c in '[]|#^'):
                raise ValueError('Use an Obsidian-safe source filename/directory: ' + rel)
            digest = source_tools.sha256(path)
            if in_place and path.relative_to(root).as_posix() in registered_paths:
                unchanged.append(registered_paths[path.relative_to(root).as_posix()]['id'])
                continue
            key = kind + ':' + group_key_unit + ':' + rel
            entry = next((s for s in data['sources'] if key in s['keys']), None)
            if entry is None and kind == 'lecture' and len(group_units) > 1:
                # A later L3 import with the same declared L2/L3 group updates S0002.
                for candidate in data['sources']:
                    if candidate['kind'] == kind and set(candidate.get('shared_units') or [candidate.get('unit')]) == set(group_units):
                        entry = candidate
                        break
            if entry is None and not in_place:
                identical = [s for s in data['sources'] if s['kind'] == kind and s.get('unit') == unit
                             and not incoming_keys.intersection(s['keys'])
                             and s['versions'][-1]['sha256'] == digest]
                if len(identical) == 1:
                    entry = identical[0]
                    entry['keys'].append(key)
            if entry and entry['versions'][-1]['sha256'] == digest:
                unchanged.append(entry['id'])
                continue
            if entry is None:
                entry = {'id': 'S%04d' % (len(data['sources']) + 1), 'kind': kind, 'unit': unit,
                         'keys': [key], 'versions': []}
                if kind == 'lecture' and len(group_units) > 1:
                    entry['shared_units'] = group_units
                data['sources'].append(entry)
            elif key not in entry['keys']:
                entry['keys'].append(key)
                if kind == 'lecture' and len(group_units) > 1 and not entry.get('shared_units'):
                    entry['shared_units'] = group_units
            version = len(entry['versions']) + 1
            relative = Path(rel)
            if version > 1:
                if in_place:
                    raise ValueError('Import revised material from outside the vault to preserve the registered original')
                relative = relative.with_name(relative.stem + '.v' + str(version) + relative.suffix)
            storage_unit = entry.get('unit') or unit
            dest_rel = m['folder'] + '/Sources/Original/' + KINDS[kind] + '/' + storage_unit + '/' + relative.as_posix() if storage_unit else group + '/' + relative.as_posix()
            dest = safe_path(root, dest_rel)
            if dest_rel.casefold() in reserved:
                raise ValueError('Two incoming sources target the same original path: ' + dest_rel)
            reserved[dest_rel.casefold()] = digest
            if dest.exists() and source_tools.sha256(dest) != digest:
                raise ValueError('Original destination already exists with different bytes: ' + dest_rel)
            record = {'version': version, 'path': dest_rel, 'sha256': digest, 'review': 'pending',
                      'extraction': {'status': 'pending'}}
            entry['versions'].append(record)
            plans.append((path, dest, entry, record))
            planned_ids.append(entry['id'])
        if not preview:
            # All collisions validated before originals are copied. Never execute course code.
            for path, dest, entry, record in plans:
                if not dest.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('rb') as origin, dest.open('xb') as output:
                        for chunk in iter(lambda: origin.read(1024 * 1024), b''):
                            output.write(chunk)
                if source_tools.sha256(dest) != record['sha256']:
                    raise ValueError('Source changed while importing; inspect ' + str(dest))
                extracted_rel = m['folder'] + '/Sources/Extracted/' + entry['id'] + '/v' + str(record['version']) + '.json'
                record['extraction'] = extract_original(dest, safe_path(root, extracted_rel))
                if record['extraction']['status'] == 'text-extracted':
                    record['extraction']['path'] = extracted_rel
            save_sources(root, m, data)
            if kind == 'assignment' and plans:
                note = safe_path(root, m['folder'] + '/Assignments/' + unit + '/Overview.md')
                if not note.exists():
                    atomic_write(note, '# ' + unit + ' — Assignment Record\n\n'
                                 'Requirements and steps are pending source review.\n\n'
                                 '[[' + m['folder'] + '/Maintenance/Sources|Official sources]] · [[Todo|Tasks and dates]]\n')
        source_ids = list(dict.fromkeys(planned_ids + unchanged))
        return {'module': m['code'], 'kind': kind, 'unit': unit, 'shared_units': group_units if kind == 'lecture' else [],
                'source_ids': source_ids, 'changed': planned_ids if not preview else [],
                'unchanged': unchanged, 'skipped': skipped,
                'targets': [str(dest.relative_to(root)).replace('\\', '/') for _, dest, _, _ in plans],
                'versions': [record['version'] for _, _, _, record in plans],
                'preview': preview,
                'extraction': [r['extraction'] for _, _, _, r in plans] if not preview else [],
                'next': 'Read changed originals; update coverage, teaching, assessments and summary. Then complete-review.'}


EVENT_RE = re.compile(r'<!-- charlie:event ([a-z0-9_-]+) -->\n(.*?)<!-- /charlie:event \1 -->', re.S)


def _unwrap_source(value):
    value = value.strip()
    if value.startswith('[[') and value.endswith(']]'):
        return value[2:-2]
    return value


def event_records(text):
    records = []
    for match in EVENT_RE.finditer(text):
        body = match[2]
        values = dict(re.findall(r'^  - ([A-Za-z][A-Za-z ]+): (.+)$', body, re.M))
        title = re.search(r'^- \[([ xX])\] (.+) \^event-' + re.escape(match[1]) + r'$', body, re.M)
        if not title or not {'Module', 'Kind', 'Due', 'Source'} <= set(values):
            raise ValueError('Invalid assessment block: ' + match[1])
        values.update(id=match[1], title=title[2], checked=title[1].lower() == 'x', body=body)
        values['Source'] = _unwrap_source(values['Source'])
        values.setdefault('Source status', 'official' if values['Source'] != 'not-provided' else 'not-provided')
        values.setdefault('Date status', 'confirmed' if values['Due'] != 'unknown' else 'unknown')
        records.append(values)
    if text.count('<!-- charlie:event ') != len(records) or len({e['id'] for e in records}) != len(records):
        raise ValueError('Malformed/duplicate assessment blocks')
    return records


def sync_assessments(root, m, todo):
    course = safe_path(root, m['folder'] + '/Course.md')
    lines = ['- [[Todo#^event-' + e['id'] + '|' + e['title'] + ']] — ' + e['Kind']
             for e in event_records(todo) if e['Module'] == m['code']]
    atomic_write(course, block(course.read_text(encoding='utf-8'), 'assessments',
                              '\n'.join(lines) or 'No assessments recorded yet.'))


def record_assessment(vault, query, payload):
    root, _, _ = load_vault(vault)
    with locked(root):
        root, _, rows = load_vault(root)
        m = resolve(rows, query)
        identifier = clean(payload['id']).lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,60}', identifier):
            raise ValueError('Assessment ID must be a stable slug')
        identifier = m['folder'] + '-' + identifier
        kind = payload['kind']
        if kind not in {'assignment', 'quiz', 'exam'}:
            raise ValueError('Assessment kind must be assignment, quiz or exam')
        title, due = clean(payload['title']), str(payload.get('due') or 'unknown')
        if due != 'unknown':
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', due):
                dt.date.fromisoformat(due)
            else:
                date = dt.datetime.fromisoformat(due.replace('Z', '+00:00'))
                if date.tzinfo is None:
                    raise ValueError('A clock time requires its UTC offset; do not guess a timezone')
        description = clean(payload.get('description', ''), 'description') if payload.get('description') else ''
        platform = clean(payload.get('platform', ''), 'platform') if payload.get('platform') else ''
        date_status = str(payload.get('date_status') or ('confirmed' if due != 'unknown' else 'unknown'))
        if date_status not in {'confirmed', 'unconfirmed', 'unknown'}:
            raise ValueError('Date status must be confirmed, unconfirmed or unknown')
        raw_source = str(payload.get('source') or 'not-provided').strip()
        source_status = str(payload.get('source_status') or ('official' if raw_source != 'not-provided' else 'not-provided'))
        if source_status not in {'official', 'not-provided'}:
            raise ValueError('Source status must be official or not-provided')
        if source_status == 'official' and raw_source == 'not-provided':
            raise ValueError('Official assessment records require a source')
        if source_status == 'not-provided':
            raw_source = 'not-provided'
        if raw_source != 'not-provided':
            target = raw_source.split('#', 1)[0]
            if not safe_path(root, target).is_file() or not target.startswith(m['folder'] + '/Sources/Original/'):
                raise ValueError('Assessment source must be an existing official original in this module')
        if source_status != 'official' and payload.get('steps'):
            raise ValueError('Do not infer assignment steps before an official assignment source is provided')
        for value in (title, description, platform, raw_source):
            if any(c in value for c in '[]|'):
                raise ValueError('Unsafe link text in assessment')
        todo_path = safe_path(root, 'Todo.md')
        todo = todo_path.read_text(encoding='utf-8')
        existing = next((e for e in event_records(todo) if e['id'] == identifier), None)
        mark = 'x' if existing and existing['checked'] else ' '
        source_display = '[[' + raw_source + ']]' if raw_source != 'not-provided' else 'not-provided'
        lines = ['- [' + mark + '] ' + title + ' ^event-' + identifier,
                 '  - Module: ' + m['code'], '  - Kind: ' + kind, '  - Due: ' + due,
                 '  - Date status: ' + date_status, '  - Source: ' + source_display,
                 '  - Source status: ' + source_status]
        if description:
            lines.append('  - Description: ' + description)
        if platform:
            lines.append('  - Platform: ' + platform)
        if payload.get('last_verified'):
            lines.append('  - Last verified: ' + clean(payload['last_verified'], 'last verified'))
        # Preserve only executable task rows and their completion state; metadata is regenerated above.
        retained = [line for line in (existing['body'].splitlines() if existing else [])
                    if re.match(r'^  - \[[ xX]\] ', line)]
        lines.extend(retained)
        seen = set(re.findall(r'\^task-([a-z0-9_-]+)', '\n'.join(retained)))
        for step in payload.get('steps', []):
            sid, label = clean(step['id']), clean(step['title'])
            if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', sid):
                raise ValueError('Task ID must be a stable lowercase slug')
            sid = identifier + '-' + sid
            if sid not in seen:
                lines.append('  - [ ] ' + label + ' ^task-' + sid)
                seen.add(sid)
        if existing:
            todo = block(todo, 'event ' + identifier, '\n'.join(lines))
        else:
            todo = todo.rstrip() + '\n\n' + section('event ' + identifier, '\n'.join(lines))
        atomic_write(todo_path, todo)
        sync_assessments(root, m, todo)
    return {'assessment': identifier, 'due': due, 'source_status': source_status,
            'date_status': date_status, 'todo': str(todo_path)}

def complete_review(vault, query, ids, report):
    root, _, _ = load_vault(vault)
    with locked(root):
        root, _, rows = load_vault(root)
        m = resolve(rows, query)
        report_path = safe_path(root, report)
        if not report.startswith(m['folder'] + '/') or report_path.suffix != '.md' or not report_path.is_file():
            raise ValueError('Provide an existing review report inside this module')
        data = load_sources(root, m)
        ensure_originals(root, data)
        if not set(ids) <= {s['id'] for s in data['sources']}:
            raise ValueError('Unknown source ID')
        for s in data['sources']:
            if s['id'] in ids:
                s['versions'][-1].update(review='checked', review_report=report)
        save_sources(root, m, data)
    return {'checked': ids, 'report': report, 'limit': 'Agent attestation; no automatic semantic validation.'}


def check(vault):
    root, _, rows = load_vault(vault)
    errors = []
    listed, skipped = source_tools.collect(root)
    todos = [p.relative_to(root).as_posix() for p in listed if p.name.casefold() == 'todo.md']
    if todos != ['Todo.md']:
        errors.append('Only root Todo.md is allowed: ' + repr(todos))
    for m in rows:
        try:
            ensure_originals(root, load_sources(root, m))
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
    events = event_records(safe_path(root, 'Todo.md').read_text(encoding='utf-8'))
    for e in events:
        if e['Module'] not in {r['code'] for r in rows}:
            errors.append('Unknown event module: ' + e['Module'])
            continue
        if e.get('Source status', 'official') == 'official':
            try:
                module = next(r for r in rows if r['code'] == e['Module'])
                target = e['Source'].split('#', 1)[0]
                if not target.startswith(module['folder'] + '/Sources/Original/') or not safe_path(root, target).is_file():
                    errors.append('Official assessment source is missing: ' + e['id'])
            except (StopIteration, ValueError):
                errors.append('Invalid official assessment source: ' + e['id'])
        elif e.get('Source status') != 'not-provided':
            errors.append('Invalid assessment source status: ' + e['id'])
    for m in rows:
        course_path = safe_path(root, m['folder'] + '/Course.md')
        if not course_path.is_file():
            errors.append('Missing module Course: ' + m['code'])
            continue
        course = course_path.read_text(encoding='utf-8')
        expected = {e['id'] for e in events if e['Module'] == m['code']}
        actual = set(re.findall(r'\[\[Todo#\^event-([a-z0-9_-]+)', course))
        if expected != actual:
            errors.append('Course assessment links are out of sync: ' + m['code'])
    links = source_tools.check_links(root)
    return {'ok': not errors and links['ok'], 'errors': errors, 'links': links, 'skipped': skipped,
            'limits': 'Structural checks only. Verify source fidelity, math, Mermaid, bilingual teaching and Obsidian rendering separately.'}


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('init-vault')
    p.add_argument('--vault', required=True)
    p.add_argument('--confirmed-path', required=True)
    p.add_argument('--mode', choices=['schoolwork', 'others'], default='schoolwork')
    p = commands.add_parser('add-module')
    p.add_argument('--vault', required=True)
    p.add_argument('--code', required=True)
    p.add_argument('--name', required=True)
    p.add_argument('--alias', action='append', required=True)
    for name in ['resolve', 'set-status', 'set-summary', 'import-files', 'preview-import', 'record-assessment', 'complete-review']:
        p = commands.add_parser(name)
        p.add_argument('--vault', required=True)
        p.add_argument('--module', required=True)
        if name in {'set-status', 'set-summary'}:
            p.add_argument('--value', required=True)
        elif name in {'import-files', 'preview-import'}:
            p.add_argument('--source', required=True)
            p.add_argument('--kind', choices=sorted(KINDS), required=True)
            p.add_argument('--unit')
            p.add_argument('--shared-unit', action='append', default=[], help='Additional lecture unit in the same shared source group')
        elif name == 'record-assessment':
            p.add_argument('--input', required=True, help='UTF-8 JSON with id, kind, title, due, source, steps')
        elif name == 'complete-review':
            p.add_argument('--source-id', action='append', required=True)
            p.add_argument('--report', required=True)
    p = commands.add_parser('check')
    p.add_argument('--vault', required=True)
    a = parser.parse_args()
    try:
        if a.command == 'init-vault':
            result = init_vault(a.vault, a.confirmed_path, a.mode)
        elif a.command == 'add-module':
            result = add_module(a.vault, a.code, a.name, a.alias)
        elif a.command == 'resolve':
            result = resolve(load_vault(a.vault)[2], a.module)
        elif a.command in {'set-status', 'set-summary'}:
            result = change_module(a.vault, a.module, a.command[4:], a.value)
        elif a.command in {'import-files', 'preview-import'}:
            result = import_files(a.vault, a.module, a.source, a.kind, a.unit, a.shared_unit,
                                  preview=a.command == 'preview-import')
        elif a.command == 'record-assessment':
            result = record_assessment(a.vault, a.module, json.loads(Path(a.input).read_text(encoding='utf-8-sig')))
        elif a.command == 'complete-review':
            result = complete_review(a.vault, a.module, a.source_id, a.report)
        else:
            result = check(a.vault)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get('ok', True) else 1
    except WarningStop as exc:
        print('[WARNING] ' + str(exc), file=sys.stderr)
        return 3
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
