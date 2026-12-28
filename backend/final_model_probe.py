import json
import time
from pathlib import Path

import httpx

output=Path('../.tooling/final-models.json')
results=[]
with httpx.Client(base_url='http://127.0.0.1:11434',trust_env=False,timeout=300) as client:
    installed=client.get('/api/tags').json()
    for model in ('qwen3.5:2b','qwen3.5:4b','qwen3.5:9b'):
        start=time.perf_counter()
        try:
            response=client.post('/api/chat',json={'model':model,'stream':False,'think':False,'keep_alive':0,'format':'json','messages':[{'role':'user','content':'Return JSON only: {"status":"ok","sum":5}. Calculate 2+3.'}],'options':{'temperature':0,'num_predict':80}})
            response.raise_for_status()
            data=response.json()
            parsed=json.loads(data['message']['content'])
            results.append({'model':model,'valid':parsed=={'status':'ok','sum':5},'wall_seconds':time.perf_counter()-start,'load_seconds':data.get('load_duration',0)/1e9,'evaluation_seconds':data.get('eval_duration',0)/1e9,'output':parsed})
        except (httpx.HTTPError,ValueError,KeyError) as error:
            results.append({'model':model,'valid':False,'wall_seconds':time.perf_counter()-start,'error':type(error).__name__})
        output.write_text(json.dumps({'installed':installed,'inference':results},indent=2),encoding='utf-8')
        print(json.dumps(results[-1]),flush=True)
