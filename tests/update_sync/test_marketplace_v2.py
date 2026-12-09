# SPDX-License-Identifier: AGPL-3.0-only
"""Each malformed transaction rejects normally, and passes with only its named gate removed."""
import ast
from copy import deepcopy
import inspect
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/update_sync'))
import marketplace_v2 as v


def exercise(ns, fault):
    h='a'*64; commit='a'*40
    release=dict(repo='kapanet-dev/kapa_mcp',tag='v1.2.3',commit=commit)
    wheel='kapa_mcp-1.2.3-py3-none-any.whl'; names=[wheel,'dep.whl',*(r+'.bundle' for r in v.REPOS)]
    files={n:dict(size=1,sha256=h,url=f'https://github.com/{release["repo"]}/releases/download/v1.2.3/B-{n}') for n in names}
    pins=dict.fromkeys(v.REPOS,commit); row=dict(host=dict(os='linux',arch='arm',client='claude-code',client_version='x',python='3.12'),files=sorted(names))
    p=dict(schema=2,release=release,wheel=wheel,files=files,rows={'linux':row},pins=pins,vendor=commit,knowledge_skills=commit,baseline_sha256=h)
    if fault=='marketplace schema':p['schema']=1
    if fault=='release identity':release['commit']='bad'
    if fault=='source pins':p['vendor']='0'*40
    if fault=='app wheel':p['wheel']='dep.whl'
    if fault=='asset metadata':files[wheel]['url']='file:///bad'
    if fault=='empty rows':p['rows']={};p['files']={}
    if fault=='unsupported host':row['host']['client']='codex'
    if fault=='row closure':row['files']=row['files']+row['files'][:1]
    if fault=='orphan file':files['x.whl']=dict(files[wheel],url=files[wheel]['url'].replace(wheel,'x.whl'))
    payload=v.encode(p)
    if fault=='duplicate key':payload=payload.replace(b'"schema":2',b'"schema":2,"schema":2')
    if fault=='empty rows':return ns['validate'](payload)
    c=dict(release,artifact_id=1,artifact_sha256=h)
    if fault=='candidate identity':c['artifact_id']=0
    bound=ns['binding'](payload,c,h)
    grant=dict(schema=2,audience='kapa-u4',binding=bound,run=1,attempt=1,expires=20)
    if fault=='staging scope':grant['audience']='production'
    raw=v.encode(grant)
    ns['authorize_trial'](raw,'0'*64 if fault=='staging authorization digest' else v.sha(raw),bound,1,1,21 if fault=='expired or wrong rehearsal' else 10)
    e=dict(binding=bound,row='linux',host=row['host'],installed=pins,assets={n:files[n]['sha256'] for n in row['files']},baseline_sha256=h,
           checks=dict.fromkeys(v.CHECKS,True),capabilities=['kapa_read_question','kapa_get_comparisons'])
    if fault=='observed closure':e['installed']={}
    if fault=='report provenance':e['row']='win'
    if fault=='host evidence':e['checks']['contained_bootstrap']=False
    reports={'linux':v.encode(e)} if fault!='required reports' else {}
    promotion=ns['verify_reports'](payload,bound,reports,{k:v.sha(r) for k,r in reports.items()})
    if fault=='required reports':return promotion
    promotion=ns['publication'](promotion,0 if fault=='promotion sequence' else 1,[])
    if fault=='promotion sequence':return promotion
    record=v.encode(grant if fault=='setup_required' else promotion)
    ns['serve'](record,v.sha(record),bound,'linux')


class Gates(unittest.TestCase):
    def test_happy_path(self):exercise(vars(v),None)


def register(node):
    reason=node.args[1].value
    def test(self):
        with self.assertRaisesRegex(ValueError,reason): exercise(vars(v),reason)
        tree=ast.parse(inspect.getsource(v)); found=[]
        class Disable(ast.NodeTransformer):
            def visit_Call(self,n):
                if isinstance(n.func,ast.Name) and n.func.id=='gate' and n.args[1].value==reason:
                    found.append(n);return ast.copy_location(ast.Constant(None),n)
                return self.generic_visit(n)
        Disable().visit(tree);self.assertEqual(len(found),1);ns={};exec(compile(tree,'<v2-mutant>','exec'),ns)
        exercise(ns,reason)
    setattr(Gates,'test_mutant_'+reason.replace(' ','_'),test)


for call in ast.walk(ast.parse(inspect.getsource(v))):
    if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='gate':register(call)
