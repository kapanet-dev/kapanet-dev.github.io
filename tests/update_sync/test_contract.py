# SPDX-License-Identifier: AGPL-3.0-only
"""Unpublished synthetic fixtures, generated per test. No CI credentials or network."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/update_sync'))
from contract import Invalid, sha, verify, validate_manifest


def raw(o):
    return json.dumps(o, sort_keys=True).encode()


class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        pins = dict.fromkeys('kapa_edu_1 kapa_edu_2 kapa_skills kapa_knowledge'.split(), 'a'*40)
        files = {}
        for role in ['wheel', 'dependency', 'bootstrap-ps', 'bootstrap-sh', 'launcher', *pins]:
            name = role + '.fixture'
            content = name.encode()
            (self.root/name).write_bytes(content)
            files[name] = dict(role=role, size=len(content), sha256=sha(content), url=
                               'https://github.com/kapanet-dev/kapa_mcp/releases/download/v1.0.0/'+name)
        self.p = dict(schema=1, tag='v1.0.0', pins=pins, knowledge_skills='a'*40, assets=files, capabilities=['read_question'])
        producer = dict(repository='kapanet-dev/kapa_mcp', workflow='.github/workflows/candidate-stage.yml', tag='v1.0.0', commit='b'*40, run=1, attempt=2)
        host = dict(os='windows', arch='amd64', python='3.12', client='fixture', client_version='1')
        self.p['closures'] = {'win':dict(host=host.copy(), assets=list(files))}
        self.e = dict(schema=1, row='win', producer=producer.copy(), host=host.copy(), baseline_sha256='c'*64, payload_sha256=sha(raw(self.p)), installed=pins.copy(), assets={n:f['sha256'] for n,f in files.items()}, knowledge_skills='a'*40, capabilities=['read_question'], checks=dict.fromkeys('initialize question activate rollback interrupted_recovery'.split(), True))
        self.t = dict(schema=1, producer=producer, baseline_sha256='c'*64, rows={'win':dict(host=host, evidence_sha256=sha(raw(self.e)))})

    def check(self):
        return verify(raw(self.p), self.root, {'win':raw(self.e)}, self.t, sequence=2, withdrawn_sequences=[1])

    def test_accept(self):
        self.assertEqual(self.check()['rows'][0]['payload_sha256'], sha(raw(self.p)))

    def test_changed_file(self):
        f = self.root/'wheel.fixture'
        f.write_bytes(b'X'+f.read_bytes()[1:])
        with self.assertRaisesRegex(Invalid,'asset digest'): self.check()

    def test_conflict(self):
        self.p['knowledge_skills'] = '0'*40
        with self.assertRaisesRegex(Invalid,'conflicting'): self.check()

    def test_missing_host(self):
        self.t['rows']['mac'] = self.t['rows']['win']
        with self.assertRaisesRegex(Invalid,'missing'): self.check()

    def test_wrong_producer(self):
        self.e['producer']['attempt'] = 1
        self.t['rows']['win']['evidence_sha256'] = sha(raw(self.e))
        with self.assertRaisesRegex(Invalid,'wrong producer'): self.check()

    def test_supplied_pass(self):
        self.e['pass'] = True
        with self.assertRaisesRegex(Invalid,'trusted job'): self.check()

    def test_other_payload(self):
        self.p['capabilities'].append('list_items')
        with self.assertRaisesRegex(Invalid,'tested payload'): self.check()

    def test_failed_recovery(self):
        self.e['checks']['interrupted_recovery'] = False
        self.t['rows']['win']['evidence_sha256'] = sha(raw(self.e))
        with self.assertRaisesRegex(Invalid,'incomplete'): self.check()

    def test_manifest(self):
        m = self.check()
        self.assertEqual(m['evidence_sha256'], sha(json.dumps({'win':sha(raw(self.e))}, separators=(',', ':')).encode()))
        self.assertEqual((m['sequence'], m['withdrawn_sequences']), (2, [1]))
        schema = json.loads((Path(__file__).resolve().parents[2] / 'tools/update_sync/v1.schema.json').read_bytes())
        self.assertIn({'$ref':'#/$defs/manifest'}, schema['oneOf'])
        self.assertEqual(set(m), set(schema['$defs']['manifest']['required']))

    def two_hosts(self):
        files = self.p['assets']
        dep = 'linux-dep.fixture'
        data = b'linux-only'
        (self.root / dep).write_bytes(data)
        files[dep] = dict(role='dependency', size=len(data), sha256=sha(data),
                          url=files['wheel.fixture']['url'].replace('wheel.fixture', dep))
        win = self.p['closures']['win']
        win['assets'].remove('bootstrap-sh.fixture')
        linux = copy.deepcopy(win)
        linux['host']['os'] = 'linux'
        linux['assets'] = [n for n in win['assets'] if n not in ('bootstrap-ps.fixture', 'dependency.fixture')] + ['bootstrap-sh.fixture', dep]
        self.p['closures']['linux'] = linux
        self.t['rows']['linux'] = dict(host=linux['host'].copy())
        self.reports = {}
        for row, closure in self.p['closures'].items():
            e = copy.deepcopy(self.e)
            e.update(row=row, host=closure['host'].copy(), assets={n:files[n]['sha256'] for n in closure['assets']})
            self.reports[row] = e

    def verify_hosts(self):
        reports = {}
        for row, e in self.reports.items():
            e['payload_sha256'] = sha(raw(self.p))
            reports[row] = raw(e)
            self.t['rows'][row]['evidence_sha256'] = sha(reports[row])
        return verify(raw(self.p), self.root, reports, self.t, sequence=2)

    def test_distinct_platform_closures(self):
        self.two_hosts()
        rows = self.verify_hosts()['rows']
        self.assertEqual([r['host'] for r in rows], [self.t['rows'][r]['host'] for r in ('linux','win')])

    def test_wrong_platform_dependency(self):
        self.two_hosts()
        installed = self.reports['linux']['assets']
        del installed['linux-dep.fixture']
        installed['dependency.fixture'] = self.reports['win']['assets']['dependency.fixture']
        with self.assertRaisesRegex(Invalid, 'installed closure'): self.verify_hosts()

    def test_missing_row_asset(self):
        self.two_hosts()
        del self.reports['win']['assets']['wheel.fixture']
        with self.assertRaisesRegex(Invalid, 'installed closure'): self.verify_hosts()

    def test_orphan_asset(self):
        self.two_hosts()
        self.p['closures']['linux']['assets'].remove('linux-dep.fixture')
        self.p['closures']['linux']['assets'].append('dependency.fixture')
        self.reports['linux']['assets'].pop('linux-dep.fixture')
        self.reports['linux']['assets']['dependency.fixture'] = self.reports['win']['assets']['dependency.fixture']
        with self.assertRaisesRegex(Invalid, 'orphan'): self.verify_hosts()
