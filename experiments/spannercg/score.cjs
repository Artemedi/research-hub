const fs=require('fs'),assert=require('assert/strict'),enc=require('js-tiktoken').getEncoding('o200k_base')
const read=name=>JSON.parse(fs.readFileSync(name+'.json'))
const data=read('plan')
for(const [repo,d] of Object.entries(data)){
 const {seconds,cpu,rss}=read(repo+'-index')
 d.index={seconds,cpu,rss}
 d.batches={}
 for(const mode of ['rg','cg']){
 const runs=[0,1,2].map(n=>read(repo+'-'+mode+'-'+n))
 d.batches[mode]=runs.map(({seconds,cpu,rss})=>({seconds,cpu,rss}))
 d.tasks.forEach((t,i)=>{
 const rows=runs.map(r=>r.rows[i])
 const vals=rows.map(({found,logs,seconds})=>({found,seconds,calls:logs.length,tokens:logs.reduce((n,[,v])=>n+enc.encode(v).length,0)}))
 for(const v of vals)assert.deepEqual(v.found,vals[0].found)
 const {found,calls}=vals[0]
 t[mode]={found,calls,tokens:vals.map(v=>v.tokens).sort((a,b)=>a-b)[1],times:vals.map(v=>v.seconds),miss:t.gold.filter(p=>!found.includes(p)),extra:found.filter(p=>!t.gold.includes(p))}
 })
 }
}
fs.writeFileSync('results.json',JSON.stringify(data,null,2)+'\n')
