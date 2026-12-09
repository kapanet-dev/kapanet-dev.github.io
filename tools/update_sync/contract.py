# SPDX-License-Identifier: AGPL-3.0-only
"""Offline v1 contract. The trust input MUST come from the protected CI caller."""
import hashlib
import json
import re
from pathlib import Path


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), f'expected fields: {names}')


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), 'duplicate JSON key')
        return obj
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def matches(value, pattern):
    return type(value) is str and re.fullmatch(pattern, value, re.ASCII) is not None


def verify(payload_bytes, assets, reports, trust, *, sequence, withdrawn_sequences=()):
    """Produce the validated compatibility manifest, or fail closed. Never read a trust file from the candidate.

    reports maps row IDs to raw CI result bytes. trust contains authenticated
    success-job artifact digests, not values copied from the uploaded reports.
    No network access or execution of candidate files is needed.
    """
    fields(trust, 'schema baseline_sha256 producer rows')
    require(type(trust['schema']) is int and trust['schema'] == 1, 'unknown trust schema')
    require(matches(trust['baseline_sha256'], '[0-9a-f]{64}'), 'invalid baseline')
    producer = trust['producer']
    fields(producer, 'repository workflow tag commit run attempt')
    require(producer['repository'] == 'kapanet-dev/kapa_mcp' and
            producer['workflow'] == '.github/workflows/candidate-stage.yml' and
            matches(producer['tag'], r'v\d+\.\d+\.\d+') and matches(producer['commit'], '[0-9a-f]{40}') and
            all(type(producer[k]) is int and producer[k] > 0 for k in ('run', 'attempt')), 'unexpected producer')
    payload = parse(payload_bytes)
    fields(payload, 'schema tag pins knowledge_skills assets capabilities closures')
    require(type(payload['schema']) is int and payload['schema'] == 1 and payload['tag'] == producer['tag'], 'payload version')
    pins = payload['pins']
    fields(pins, 'kapa_edu_1 kapa_edu_2 kapa_skills kapa_knowledge')
    require(all(matches(x, '[0-9a-f]{40}') for x in pins.values()) and
            pins['kapa_skills'] == payload['knowledge_skills'], 'conflicting source pins')
    caps = payload['capabilities']
    require(type(caps) is list and caps and all(matches(c, '[a-z][a-z0-9_]+') for c in caps)
            and len(set(caps)) == len(caps), 'invalid capability list')
    files = payload['assets']
    require(type(files) is dict and files, 'empty closure')
    roles = []
    for name, asset in files.items():
        fields(asset, 'role url size sha256')
        require(matches(name, '[A-Za-z0-9][A-Za-z0-9_.-]*') and asset['url'] ==
                f"https://github.com/kapanet-dev/kapa_mcp/releases/download/{producer['tag']}/{name}", 'invalid asset mapping')
        path = Path(assets) / name
        require(not path.is_symlink() and path.is_file(), 'missing regular asset')
        require(type(asset['size']) is int and path.stat().st_size == asset['size'] and asset['size'] > 0, 'asset length')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(65536), b''):
                digest.update(chunk)
        require(digest.hexdigest() == asset['sha256'], 'asset digest')
        roles.append(asset['role'])
    # One bundle per snapshot, one app wheel; dependency wheels and shell launchers may be plural.
    required = {'wheel', 'dependency', 'bootstrap-ps', 'bootstrap-sh', 'launcher', *pins}
    require(set(roles) <= required and all(roles.count(k) == 1 for k in required - {'dependency', 'bootstrap-ps', 'bootstrap-sh'}), 'closure roles')
    rows = trust['rows']
    require(type(rows) is dict and rows and set(reports) == set(rows), 'missing or extra host result')
    closures = payload['closures']
    used = set()
    result = []
    for row, expected in sorted(rows.items()):
        require(type(row) is str and row.strip(), 'empty row ID')
        fields(expected, 'host evidence_sha256')
        host = expected['host']
        fields(host, 'os arch python client client_version')
        require(all(type(v) is str and v.strip() for v in host.values()), 'empty host identity')
        require(type(closures) is dict and row in closures, 'missing candidate closure')
        closure = closures[row]
        fields(closure, 'host assets')
        require(closure['host'] == host, 'candidate host mismatch')
        names = closure['assets']
        require(type(names) is list and all(type(n) is str and n in files for n in names)
                and len(set(names)) == len(names), 'invalid row asset list')
        shell = 'bootstrap-ps' if host['os'].lower() == 'windows' else 'bootstrap-sh'
        require({'wheel', 'dependency', 'launcher', shell, *pins} <= {files[n]['role'] for n in names},
                'missing required row role')
        used.update(names)
        expected_assets = {n: files[n]['sha256'] for n in names}
        raw = reports[row]
        require(sha(raw) == expected['evidence_sha256'], 'not the trusted job artifact')
        e = parse(raw)
        fields(e, 'schema producer row host payload_sha256 baseline_sha256 installed assets knowledge_skills capabilities checks')
        require(type(e['schema']) is int and e['schema'] == 1 and
                json.dumps(e['producer'], sort_keys=True) == json.dumps(producer, sort_keys=True) and
                e['row'] == row and e['host'] == host, 'wrong producer or host')
        require(e['payload_sha256'] == sha(payload_bytes) and e['baseline_sha256'] == trust['baseline_sha256'], 'wrong tested payload')
        require(e['assets'] == expected_assets and e['installed'] == pins and
                e['knowledge_skills'] == pins['kapa_skills'] and e['capabilities'] == caps, 'different installed closure')
        checks = e['checks']
        fields(checks, 'initialize question activate rollback interrupted_recovery')
        require(all(v is True for v in checks.values()), 'host checks incomplete')
        result.append({'row': row, 'host': host, 'evidence_sha256': sha(raw), 'payload_sha256': sha(payload_bytes)})
    require(set(closures) == set(rows), 'untested candidate closure')
    require(used == set(files), 'orphan payload asset')
    # Hash a reproducible evidence index: sorted rows, compact canonical JSON.
    evidence_index = {r['row']: r['evidence_sha256'] for r in result}
    evidence_digest = sha(json.dumps(evidence_index, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode('ascii'))
    manifest = dict(schema=1, sequence=sequence, payload_url=payload_url(producer['tag']),
                    payload_sha256=sha(payload_bytes), evidence_sha256=evidence_digest, rows=result,
                    notes_url=notes_url(sequence), withdrawn_sequences=list(withdrawn_sequences))
    validate_manifest(manifest, tag=producer['tag'], payload_digest=sha(payload_bytes),
                      evidence_digest=evidence_digest, verified_rows=result)
    return manifest


def payload_url(tag):
    return f'https://github.com/kapanet-dev/kapa_mcp/releases/download/{tag}/payload.json'


def notes_url(sequence):
    return f'https://kapanet-dev.github.io/updates/sets/{sequence}/'


def validate_manifest(m, *, tag, payload_digest, evidence_digest, verified_rows):
    """Check a candidate manifest against independent results from verification."""
    fields(m, 'schema sequence payload_url payload_sha256 evidence_sha256 rows notes_url withdrawn_sequences')
    require(type(m['schema']) is int and m['schema'] == 1, 'manifest version')
    seq = m['sequence']
    require(type(seq) is int and seq > 0, 'manifest sequence')
    require(m['payload_url'] == payload_url(tag), 'manifest payload URL')
    require(m['notes_url'] == notes_url(seq), 'manifest notes URL')
    require(m['payload_sha256'] == payload_digest, 'manifest payload digest')
    require(m['evidence_sha256'] == evidence_digest, 'manifest evidence digest')
    require(m['rows'] == verified_rows, 'manifest verified rows')
    w = m['withdrawn_sequences']
    require(type(w) is list and all(type(i) is int and 0 < i and i < seq for i in w)
            and len(set(w)) == len(w), 'invalid withdrawn sequences')
