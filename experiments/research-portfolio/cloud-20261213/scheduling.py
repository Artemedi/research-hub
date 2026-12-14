"""Small orchestration controls. No model or provider traffic."""
import asyncio
from collections import Counter
import math
from time import perf_counter


async def run(case, policy):
    form = case % 4
    parents = [((), (), (), ()), ((), (0,), (1,), (2,)),
               ((), (0,), (0,), (1, 2)), ((), (), (0, 1), (2,))][form]
    state = {}

    async def compute(i):
        inputs = [state.get(k) for k in parents[i]]
        await asyncio.sleep(0.002)
        state[i] = None if None in inputs else case + i + sum(inputs)

    while len(state) < 4:
        ready = [i for i in range(4) if i not in state and
                 (policy == 'all' or all(k in state for k in parents[i]))]
        assert ready
        await asyncio.gather(*(compute(i) for i in (ready[:1] if policy == 'serial' else ready)))
    return list(state[i] for i in range(4))


async def graph():
    for repeat in range(3):
        for policy in ['serial', 'all', 'layers']:
            start = perf_counter()
            errors = [0]*4
            for x in range(20):
                expected = [[x, x+1, x+2, x+3], [x, 2*x+1, 3*x+3, 4*x+6],
                            [x, 2*x+1, 2*x+2, 5*x+6], [x, x+1, 3*x+3, 4*x+6]][x % 4]
                errors[x % 4] += int(await run(x, policy) != expected)
            print('EVIDENCE GRAPH', repeat, policy, errors, round((perf_counter()-start)*1000, 2))
            assert errors == ([0, 5, 5, 5] if policy == 'all' else [0]*4)


def select(docs, query, mode):
    if mode == 'strong':
        return True
    if mode == 'last':
        return 'complex' in query
    average = sum(sum(d.values()) for d in docs)/len(docs)

    def score(doc):
        if mode == 'cos':
            return sum(doc[t]*query[t] for t in query)/math.sqrt(
                sum(v*v for v in doc.values())*sum(v*v for v in query.values()))
        total = 0
        for term in query:
            df = sum(term in d for d in docs)
            total += math.log(1+(len(docs)-df+0.5)/(df+0.5))*doc[term]*2.2/(
                doc[term]+1.2*(0.25+0.75*sum(doc.values())/average))
        return total

    return 'complex' in query or 'complex' in max(docs[::-1], key=score)


asyncio.run(graph())
for mode in ['strong', 'last', 'bm25', 'cos']:
    counts = [[0]*4 for _ in range(5)]
    for case in range(100):
        group = case // 20
        key = 'topic'+str(case)
        old, recent, last, expected = [
            ('complex '+key, 'easy other', key+' next', True),
            ('easy '+key, 'complex other', key+' next', False),
            ('complex '+key, 'easy '+key, key+' next', False),
            ('complex '+key+' details', 'easy other', 'continue', True),
            ('easy other', 'easy '+key, key+' complex', True),
        ][group]
        docs = [Counter(s.split()) for s in (old, recent)]
        allowed = case % 5 != 0
        chosen = select(docs, Counter(last.split()), mode) and allowed
        for i, flag in enumerate((expected and allowed and not chosen, chosen and not expected,
                                  expected and not allowed, chosen and not allowed)):
            counts[group][i] += int(flag)
    totals = list(map(sum, zip(*counts)))
    print('EVIDENCE ROUTE', mode, totals, counts)
    assert totals[2:] == [12, 0]
