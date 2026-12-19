(input) => {
  const {arm,plan,bank}=load('setup50')
  const rows=load('rows50')||[]
  const keys=Object.keys(bank).slice(rows.length*10, rows.length*10+10)
  const batch=load('batch50')
  if(input==='start'){
    if(batch||!keys.length) throw Error('batch state')
    store('batch50',{start:Date.now(),choices:[],times:[]})
    text([plan.task,plan.tools,keys.map(k=>[k,bank[k].log])])
  }else if(typeof input==='string'){
    if(!batch||batch.choices.length>=2||input.length!==10||[...input].some((n,i)=>!(n in plan.tools)||batch.choices[0]?.[i]===n)) throw Error('choose 10 distinct-per-case source letters')
    const result=keys.map((k,i)=>[k,input[i],bank[k].records[input[i]][batch.choices.length]])
    batch.choices.push(input)
    batch.times.push(Date.now())
    store('batch50',batch)
    text(result)
  }else{
    if(batch.choices.length!==2||input.length!==10||input.some((r,i)=>r.length!==5||r[0]!==keys[i])) throw Error('answer transport')
    rows.push({...batch,end:Date.now(),answers:input})
    store('rows50',rows)
    store('batch50',null)
    text([arm,rows.length])
  }
}
