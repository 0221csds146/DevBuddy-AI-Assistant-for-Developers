import hashlib,json,time
from diskcache import Cache
from .config import ROOT,TTL
from .database import metric
CACHE=Cache(str(ROOT/'cache_data'))
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
def cached(uid,kind,key,compute,ttl=TTL,estimated_tokens=0):
    name=f'{kind}:{digest(key)}'
    sentinel=object()
    value=CACHE.get(name,default=sentinel)
    if value is not sentinel:
        metric(uid,kind,True,estimated_tokens)
        return value,True
    value=compute()
    CACHE.set(name,value,expire=max(1,ttl))
    metric(uid,kind,False)
    return value,False
def clear_user(uid):
    # Cache keys are hashed; maintain per-user generation to invalidate all user-scoped entries.
    CACHE.set(f'generation:{uid}',int(CACHE.get(f'generation:{uid}',0))+1)
def generation(uid):return CACHE.get(f'generation:{uid}',0)
def stats():return {'entries':len(CACHE),'bytes':CACHE.volume()}
