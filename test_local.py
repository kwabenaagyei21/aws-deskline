"""Test packaged Lambda with an in-memory substitute for DynamoDB."""
import sys,json,copy,types
from pathlib import Path
from unittest.mock import Mock,patch
db={}
def put(Item,**kwargs):
    assert Item['code'] not in db
    db[Item['code']]=copy.deepcopy(Item)
def get(Key,**kwargs):
    return {'Item':copy.deepcopy(db.get(Key['code']))}
fake=Mock()
fake.resource.return_value.Table.return_value=types.SimpleNamespace(put_item=put,get_item=get)
pkg=json.loads(Path('Deskline.json').read_text())
app={}
with patch.dict(sys.modules,{'boto3':fake}),patch.dict('os.environ',{'TABLE':'local'}):
    exec(pkg['Resources']['Desk']['Properties']['Code']['ZipFile'],app)
def call(path,data,status):
    res=app['handler']({'routeKey':'POST /'+path,'body':json.dumps(data)},None)
    assert res['statusCode']==status,res
    return json.loads(res['body'])
assert app['handler']({'routeKey':'GET /'},None)['body']==Path('index.html').read_text()
for issue in ['wifi','email','printer','software']:
    for scope,p in [('One person','P3'),('One team','P2'),('Entire office','P1')]:
        item=call('tickets',dict(issue=issue,scope=scope),201)
        assert item['priority'].startswith('P4' if issue=='software' else p)
        key=dict(code=item['code'])
        assert call('lookup',key,200)==item
        db[item['code']]['expires']=0
        call('lookup',key,404)
call('lookup',{'code':'x'},400)
call('lookup',{'code':'0'*32},404)
call('tickets',dict(issue='invalid',scope='One team'),400)
call('tickets',dict(issue='wifi',scope='One team',email='anything'),400)
print('Passed: homepage, 12 combinations, lookup, expiry, invalid requests')
