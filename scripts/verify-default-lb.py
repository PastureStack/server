"""Read the two public LB contracts independently; never write settings or a DB."""
import argparse,json,http.client

def read_native_setting(path):
    if path not in ('/v2-beta/settings/lb.instance.image','/v2-beta/settings/lb.instance.image.upgrade'):
        raise ValueError('UnexpectedNativeSettingPath')
    # This probe belongs to the fixed native release fixture, not an arbitrary
    # network client. HTTPConnection neither uses proxy variables nor follows
    # redirects; no caller input can change the destination or Host header.
    connection=http.client.HTTPConnection('127.0.0.1',18082,timeout=8)
    try:
        connection.request('GET',path,headers={'Host':'stack.example.test','Accept':'application/json'})
        response=connection.getresponse()
        return response.status,json.load(response) if response.status==200 else None
    finally:connection.close()

def verify(reader, creation, recommendation):
    observed=[]
    for key,expected in (('lb.instance.image',creation),('lb.instance.image.upgrade',recommendation)):
        status,body=reader('/v2-beta/settings/'+key)
        if status!=200 or not isinstance(body,dict) or body.get('id')!=key:
            raise ValueError('LbSettingReadbackFailed:'+key)
        active=body.get('activeValue',body.get('value'))
        if not isinstance(expected,str) or not expected or active!=expected:
            raise ValueError('LbEffectiveSettingMismatch:'+key)
        observed.append({'id':key,'status':status,'activeValue':active,'inDb':body.get('inDb')})
    return {'status':'LB_PUBLIC_DEFAULTS_OK','settings':observed,'scope':'public effective settings, not private UUID or workload upgrade'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--expected-creation',required=True);p.add_argument('--expected-recommendation',required=True)
    a=p.parse_args()
    print(json.dumps(verify(read_native_setting,a.expected_creation,a.expected_recommendation)))
