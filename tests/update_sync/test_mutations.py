# SPDX-License-Identifier: AGPL-3.0-only
"""Guard → negative case map. Each generated test runs its case twice:
original must reject at the named guard; removing that comparison must let
execution pass that guard. Mutants exist only in memory, never in production.
"""
import ast
import copy
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch

import test_contract as fixtures
import contract

# expression, fixture component, nested field, adversarial replacement, diagnostic
CASES = [
    ("type(trust['schema']) is int", 't','schema',True,'trust schema'),
    ("trust['schema'] == 1", 't','schema',2,'trust schema'),
    ("matches(trust['baseline_sha256'], '[0-9a-f]{64}')", 't','baseline_sha256','bad','invalid baseline'),
    ("producer['repository'] == 'kapanet-dev/kapa_mcp'", 't','producer.repository','other','unexpected producer'),
    ("producer['workflow'] == '.github/workflows/candidate-stage.yml'", 't','producer.workflow','other','unexpected producer'),
    ("matches(producer['tag'], r'v\\d+\\.\\d+\\.\\d+')", 't','producer.tag','main','unexpected producer'),
    ("matches(producer['commit'], '[0-9a-f]{40}')", 't','producer.commit','bad','unexpected producer'),
    ("type(producer[k]) is int", 't','producer.run',True,'unexpected producer'),
    ("producer[k] > 0", 't','producer.attempt',0,'unexpected producer'),
    ("type(payload['schema']) is int", 'p','schema',True,'payload version'),
    ("payload['schema'] == 1", 'p','schema',2,'payload version'),
    ("payload['tag'] == producer['tag']", 'p','tag','v9.9.9','payload version'),
    ("matches(x, '[0-9a-f]{40}')", 'p','pins.kapa_edu_1','bad','source pins'),
    ("pins['kapa_skills'] == payload['knowledge_skills']", 'p','knowledge_skills','b'*40,'source pins'),
    ('type(caps) is list','p','capabilities',{'ab':1},'capability list'),
    ('caps and all', 'p','capabilities',[],'capability list'),
    ("matches(c, '[a-z][a-z0-9_]+')", 'p','capabilities',['1bad'],'capability list'),
    ('len(set(caps)) == len(caps)','p','capabilities',['ab','ab'],'capability list'),
    ('type(files) is dict','p','assets',['x'],'empty closure'),
    ('files not empty','p','assets',{},'empty closure'),
    ('asset url','p','assets.wheel.fixture.url','https://elsewhere.invalid','asset mapping'),
    ("type(asset['size']) is int", 'p','assets.wheel.fixture.size',13.0,'asset length'),
    ("path.stat().st_size == asset['size']", 'p','assets.wheel.fixture.size',1,'asset length'),
    ("digest.hexdigest() == asset['sha256']", 'p','assets.wheel.fixture.sha256','0'*64,'asset digest'),
    ('set(roles) <= required','p','assets.dependency.fixture.role','extra','closure roles'),
    ("set(reports) == set(rows)", 't','rows.extra',{},'host result'),
    ('type(v) is str','t','rows.win.host.os',1,'host identity'),
    ('v.strip()', 't','rows.win.host.os','  ','host identity'),
    ("sha(raw) == expected['evidence_sha256']", 't','rows.win.evidence_sha256','0'*64,'trusted job'),
    ("type(e['schema']) is int", 'e','schema',True,'producer or host'),
    ("e['schema'] == 1", 'e','schema',2,'producer or host'),
    ("json.dumps(e['producer'], sort_keys=True) == json.dumps(producer, sort_keys=True)",'e','producer.attempt',42,'producer or host'),
    ("e['row'] == row",'e','row','mac','producer or host'),
    ("e['host'] == host",'e','host.arch','arm64','producer or host'),
    ("e['payload_sha256'] == sha(payload_bytes)",'e','payload_sha256','1'*64,'tested payload'),
    ("e['baseline_sha256'] == trust['baseline_sha256']",'e','baseline_sha256','1'*64,'tested payload'),
    ("e['assets'] == expected_assets",'e','assets.wheel.fixture','2'*64,'installed closure'),
    ("e['installed'] == pins",'e','installed.kapa_edu_2','2'*40,'installed closure'),
    ("e['knowledge_skills'] == pins['kapa_skills']",'e','knowledge_skills','2'*40,'installed closure'),
    ("e['capabilities'] == caps",'e','capabilities',['unobserved'],'installed closure'),
    ('v is True','e','checks.question',1,'checks incomplete'),
    ("type(m['schema']) is int",'m','schema',True,'manifest version'),
    ("m['schema'] == 1",'m','schema',2,'manifest version'),
    ('type(seq) is int','m','sequence',True,'manifest sequence'),
    ('seq > 0','m','sequence',0,'manifest sequence'),
    ("m['payload_url'] == payload_url(tag)",'m','payload_url','wrong','payload URL'),
    ("m['notes_url'] == notes_url(seq)",'m','notes_url','wrong','notes URL'),
    ("m['payload_sha256'] == payload_digest",'m','payload_sha256','0'*64,'manifest payload digest'),
    ("m['evidence_sha256'] == evidence_digest",'m','evidence_sha256','0'*64,'manifest evidence digest'),
    ("m['rows'] == verified_rows",'m','rows',[],'verified rows'),
    ('type(w) is list','m','withdrawn_sequences',(1,),'withdrawn sequences'),
    ('type(i) is int','m','withdrawn_sequences',[True],'withdrawn sequences'),
    ('i < seq','m','withdrawn_sequences',[2],'withdrawn sequences'),
    ('len(set(w)) == len(w)','m','withdrawn_sequences',[1,1],'withdrawn sequences'),
    ('type(rows) is dict','t','rows',['win'],'host result'),
    ('0 < i','m','withdrawn_sequences',[0],'withdrawn sequences'),
    ("asset['size'] > 0",'special','zero_size',None,'asset length'),
    ('type(row) is str','special','invalid_row',None,'row ID'),
    ('row.strip()','special','empty_row',None,'row ID'),
    ('nonempty rows','special','empty_rows',None,'host result'),
    ('set(obj) == set(names.split())','p','unexpected',True,'expected fields'),
    ('type(obj) is dict','special','nonobject',None,'expected fields'),
    ('len(obj) == len(pairs)','special','dup',None,'duplicate JSON key'),
    ("matches(name, '[A-Za-z0-9][A-Za-z0-9_.-]*')",'special','name',None,'asset mapping'),
    ('not path.is_symlink()','special','link',None,'regular asset'),
    ('path.is_file()','special','missing',None,'regular asset'),
    ('roles.count(k) == 1','special','duplicate_role',None,'closure roles'),

]


def change(obj, path, value):
    # Fixture filenames contain periods; choose existing keys longest-first.
    for key in sorted(obj, key=len, reverse=True):
        if path.startswith(key+'.'):
            return change(obj[key], path[len(key)+1:], value)
    obj[path] = value


def mutant(expression):
    text = inspect.getsource(contract)
    aliases = {'asset url': '''asset['url'] == f"https://github.com/kapanet-dev/kapa_mcp/releases/download/{producer['tag']}/{name}"''',
               'caps and all': 'caps', 'files not empty':'files', 'nonempty rows':'rows'}
    needle = ast.dump(ast.parse(aliases.get(expression, expression), mode='eval').body)
    tree = ast.parse(text)
    hits = []
    class Disable(ast.NodeTransformer):
        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id == 'require':
                for parent in ast.walk(node.args[0]):
                    for key, value in ast.iter_fields(parent):
                        children = value if isinstance(value, list) else [value]
                        for i, child in enumerate(children):
                            if not isinstance(child, ast.expr) or ast.dump(child) != needle:
                                continue
                            if expression in ('caps and all','files not empty','nonempty rows','v.strip()') and not isinstance(parent, ast.BoolOp):
                                continue
                            if isinstance(value, list): value[i] = ast.Constant(True)
                            else: setattr(parent, key, ast.Constant(True))
                            hits.append(1)
                if ast.dump(node.args[0]) == needle:
                    node.args[0] = ast.Constant(True)
                    hits.append(1)
            return node
    Disable().visit(tree)
    assert len(hits) == 1, (expression, hits)
    ns = {}
    exec(compile(ast.fix_missing_locations(tree), '<test-mutant>', 'exec'), ns)
    return ns


class Guards(unittest.TestCase):
    pass


def guard_test(expr, component, path, value, diagnostic):
    def run(self):
        f = fixtures.ContractTests(); f.setUp(); self.addCleanup(f.doCleanups)
        ref = f.check(); candidate = copy.deepcopy(ref)
        reports = {'win':fixtures.raw(f.e)}
        if component == 'special':
            if path in ('empty_row','invalid_row'):
                k = '' if path=='empty_row' else 1
                f.t['rows'][k] = f.t['rows'].pop('win'); reports[k] = reports.pop('win')
            if path == 'zero_size':
                f.p['assets']['wheel.fixture']['size'] = 0; (f.root/'wheel.fixture').write_bytes(b'')
            if path == 'empty_rows': f.t['rows'].clear(); reports.clear()
            if path == 'missing': (f.root/'wheel.fixture').unlink()
            if path == 'link':
                mock = patch.object(Path, 'is_symlink', return_value=True); mock.start(); self.addCleanup(mock.stop)
            if path in ('name','duplicate_role'):
                name = 'bad name' if path=='name' else 'another-wheel'
                asset = f.p['assets']['wheel.fixture'].copy()
                asset['url'] = asset['url'].rsplit('/',1)[0]+'/'+name
                f.p['assets'][name] = asset
                (f.root/name).write_bytes((f.root/'wheel.fixture').read_bytes())
        else: change(candidate if component == 'm' else getattr(f,component), path, value)
        if component == 'e':
            f.t['rows']['win']['evidence_sha256'] = contract.sha(fixtures.raw(f.e))
        def check(ns):
            if path == 'dup': return ns['parse'](b'{"a":0,"a":1}')
            if path == 'nonobject': return ns['fields'](['field'], 'field')
            if component == 'e': reports['win'] = fixtures.raw(f.e)
            if component == 'm':
                return ns['validate_manifest'](candidate, tag=f.p['tag'], payload_digest=ref['payload_sha256'], evidence_digest=ref['evidence_sha256'], verified_rows=ref['rows'])
            return ns['verify'](fixtures.raw(f.p), f.root, reports, f.t, sequence=2)
        with self.assertRaisesRegex(contract.Invalid, diagnostic): check(vars(contract))
        ns = mutant(expr)
        try: check(ns)
        except Exception as exc:
            self.assertNotIn(diagnostic, str(exc), 'mutant survived the negative case')
    return run


for index, case in enumerate(CASES):
    setattr(Guards, f'test_{index:02}_{case[1]}_{case[2].replace(".","_")}', guard_test(*case))


class ManifestOutputMutations(unittest.TestCase):
    def test_empty_emitted_host(self):
        # The expected host comes from the fixture, not from the emitted rows.
        f = fixtures.ContractTests(); f.setUp(); self.addCleanup(f.doCleanups)
        def check(verify):
            m = verify(fixtures.raw(f.p), f.root, {'win':fixtures.raw(f.e)}, f.t, sequence=2)
            self.assertEqual(m['rows'][0]['host'], f.t['rows']['win']['host'])
        check(contract.verify)
        check_mutant = self.rewrite("'host': host, 'evidence_sha256'", "'host': {}, 'evidence_sha256'")
        with self.assertRaises(AssertionError): check(check_mutant)

    def test_manifest_validator_invoked(self):
        f = fixtures.ContractTests(); f.setUp(); self.addCleanup(f.doCleanups)
        def check(verify):
            with self.assertRaisesRegex(contract.Invalid, 'manifest sequence'):
                verify(fixtures.raw(f.p), f.root, {'win':fixtures.raw(f.e)}, f.t, sequence=0)
        check(contract.verify)
        with self.assertRaises(AssertionError): check(self.rewrite('    validate_manifest(manifest,', '    if False: validate_manifest(manifest,'))

    def rewrite(self, old, new):
        text = inspect.getsource(contract.verify)
        self.assertEqual(text.count(old), 1)
        ns = vars(contract).copy()
        exec(text.replace(old, new), ns)
        return ns['verify']
