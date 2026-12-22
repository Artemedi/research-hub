import json,statistics as st
d=json.load(open('results.json'))
allrows=[t for x in d.values() for t in x['tasks']]
def ok(t,m):return not (t[m]['miss'] or t[m]['extra'])
for name,rows in [('all',allrows),('direct',[t for t in allrows if t['depth']==1]),('chain',[t for t in allrows if t['depth']>1])]+[(r,p['tasks']) for r,p in d.items()]:
 both=[t for t in rows if ok(t,'rg') and ok(t,'cg')]
 print(name,len(rows),'both',len(both))
 for m in ['rg','cg']:
  print(m,sum(ok(t,m) for t in rows),*[sum(len(t[m][key]) for t in rows) for key in ['miss','extra']],sum(t[m]['calls'] for t in rows),sum(t[m]['tokens'] for t in rows),sum(t[m]['tokens'] for t in both),st.median(t[m]['tokens'] for t in both) if both else '-')
  if name in d:print([round(st.median(b[k] for b in d[name]['batches'][m]),3) for k in ['seconds','cpu','rss']])
