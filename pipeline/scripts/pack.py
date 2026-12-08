# data.js -> data.json (zaokrąglenia; ładowane przez fetch z komunikatem o postępie)
import json,sys
for d in ['/home/claude/site/','/home/claude/site_en/']:
    D=json.loads(open(d+'data.js').read()[len('window.NFZ_DATA='):-1])
    D['qrec']=[[a,b,c,q,round(v,2)] for a,b,c,q,v in D['qrec'] if v>=0.005]
    D['rec']=[[a,b,c,w,round(p,2),None if r is None else round(r,1),m] for a,b,c,w,p,r,m in D['rec']]
    import math
    def fix(o):
        if isinstance(o,float) and (math.isnan(o) or math.isinf(o)): return None
        if isinstance(o,list): return [fix(x) for x in o]
        if isinstance(o,dict): return {k:fix(v) for k,v in o.items()}
        return o
    D=fix(D)
    s=json.dumps(D,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    open(d+'data.json','w').write(s); print(d,len(s)//1024,'KB')
