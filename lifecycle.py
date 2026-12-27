"""Synthetic records disposition planning; no deletions or legal advice."""
from dataclasses import dataclass
from datetime import date,timedelta
import random
from collections import deque
from functools import lru_cache
AS_OF=date(2026,12,27)
@dataclass(frozen=True)
class Record:
    id:str
    category:str
    owner:str|None
    created:date
    expiry:date|None
    size_mb:int
    copies:tuple[str,...]
    dependencies:tuple[str,...]
@dataclass(frozen=True)
class Hold:
    id:str
    record_id:str
    issued:date
    released:date|None
    reason:str
CATEGORIES={'Invoice evidence':730,'Investigation report':1095,'Model snapshot':365,'Data catalog extract':365,'Support archive':180}
def fixture():
    rng=random.Random(2718);records=[]
    for i in range(1,721):
        category=rng.choice(list(CATEGORIES));created=AS_OF-timedelta(days=rng.randint(50,1800))
        expiry=None if rng.random()<.08 else created+timedelta(days=CATEGORIES[category])
        deps=tuple(sorted(rng.sample([r.id for r in records[-50:]],k=min(len(records),rng.choices([0,1,2],[.68,.25,.07])[0]))))
        copies=('primary','backup') if rng.random()<.36 else ('primary',)
        records.append(Record(f'R-{i:04d}',category,None if rng.random()<.05 else rng.choice(['Finance','Risk','Data Office','Operations']),created,expiry,rng.randint(1,500),copies,deps))
    holds=[]
    for j,r in enumerate(rng.sample(records,70),1):
        issued=AS_OF-timedelta(days=rng.randint(1,150));released=AS_OF-timedelta(days=rng.randint(0,1)) if j%4==0 else None
        holds.append(Hold(f'H-{j:03d}',r.id,issued,released,'Fictional preservation instruction'))
    return tuple(records),tuple(holds)
RECORDS,HOLDS=fixture()
def evaluate(records,holds,as_of):
    """Evaluate conservative review eligibility. Dependent records require their inputs.
    Direct holds, age and unknown governance status seed preservation; transitive
    requirements propagate along edges. A path is one witness, not all blockers.
    """
    by={r.id:r for r in records}
    if len(by)!=len(records):raise ValueError('Duplicate record identifiers')
    if any(d not in by for r in records for d in r.dependencies):raise ValueError('Unknown dependency: incomplete inventory')
    if any(h.record_id not in by for h in holds):raise ValueError('Unknown hold target')
    direct={}
    for h in holds:
        if h.issued<=as_of and (h.released is None or h.released>as_of):direct.setdefault(h.record_id,[]).append(h.id)
    base={}
    for r in records:
        reasons=[]
        if r.id in direct:reasons.append('ACTIVE_HOLD')
        if r.expiry is None:reasons.append('UNKNOWN_RETENTION')
        elif r.expiry>as_of:reasons.append('RETENTION_NOT_ELAPSED')
        if r.created>as_of:reasons.append('NOT_YET_CREATED')
        if not r.owner:reasons.append('OWNER_MISSING')
        if reasons:base[r.id]=reasons
    # Propagate each root over required-source edges, including cycles.
    paths={}
    for root in sorted(base):
        q=deque([(root,[root])]);seen={root}
        while q:
            node,path=q.popleft()
            for d in by[node].dependencies:
                if d not in seen:
                    seen.add(d);p=path+[d]
                    if d not in paths:paths[d]=p
                    q.append((d,p))
    rows=[]
    for r in records:
        reasons=list(base.get(r.id,[]))
        if r.id in paths:reasons.append('REQUIRED_BY_PRESERVED_RECORD')
        rows.append(dict(id=r.id,category=r.category,owner=r.owner,created=r.created.isoformat(),
            expiry=r.expiry.isoformat() if r.expiry else None,size_mb=r.size_mb,copies=list(r.copies),dependencies=list(r.dependencies),
            direct_holds=direct.get(r.id,[]),preservation_path=paths.get(r.id,[]),reasons=reasons,
            disposition='PRESERVE' if reasons else 'REVIEW_CANDIDATE'))
    return rows
@lru_cache(maxsize=32)
def snapshot(as_of):
    return evaluate(RECORDS,HOLDS,as_of)
def summarize(rows,as_of):
    date_only=[r for r in rows if r['expiry'] and date.fromisoformat(r['expiry'])<=as_of]
    direct_only=[r for r in date_only if not r['direct_holds']]
    eligible=[r for r in rows if r['disposition']=='REVIEW_CANDIDATE']
    def result(xs):
        withheld=[r for r in xs if r['disposition']=='PRESERVE']
        return dict(candidates=len(xs),policy_conflicts=len(withheld),conflicting_mb=sum(r['size_mb'] for r in withheld),
            logical_mb=sum(r['size_mb'] for r in xs))
    return dict(as_of=as_of.isoformat(),population=len(rows),preserved=len(rows)-len(eligible),eligible=len(eligible),
        active_direct_holds=sum(bool(r['direct_holds']) for r in rows),missing_owner=sum(r['owner'] is None for r in rows),
        unknown_retention=sum(r['expiry'] is None for r in rows),requirement_paths=sum(bool(r['preservation_path']) for r in rows),
        candidate_backup_copies=sum('backup' in r['copies'] for r in eligible),
        reasons={k:sum(k in r['reasons'] for r in rows) for k in ('ACTIVE_HOLD','UNKNOWN_RETENTION','RETENTION_NOT_ELAPSED','OWNER_MISSING','REQUIRED_BY_PRESERVED_RECORD')},
        comparison={'date_only':result(date_only),'date_and_direct_hold':result(direct_only),'full_policy':result(eligible)})
def benchmark():
    return dict(baseline=summarize(snapshot(AS_OF),AS_OF),later=summarize(snapshot(AS_OF+timedelta(days=180)),AS_OF+timedelta(days=180)),fixture_seed=2718)
if __name__=='__main__':
    import json
    print(json.dumps(benchmark(),indent=2))
