"""Offline benchmark for supervisor routing and retrieval. No gateway calls."""
import json
from pathlib import Path
from devbuddy.graph import supervisor
from devbuddy.retrieval import corpus
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
cases=json.loads((Path(__file__).parent/'benchmark.json').read_text())
chunks,_=corpus()
results=[]
for case in cases:
    mode=supervisor({'question':case['question']})['selected_mode']
    source_hit=None
    if case['expected_source']:
        texts=[c[1] for c in chunks]
        v=TfidfVectorizer(stop_words='english').fit_transform(texts+[case['question']])
        ranked=cosine_similarity(v[-1],v[:-1]).ravel().argsort()[::-1][:4]
        source_hit=any(chunks[i][0]==case['expected_source'] for i in ranked)
    results.append({'question':case['question'],'mode_correct':mode==case['expected_mode'],'source_hit':source_hit})
print(json.dumps({'routing_accuracy':sum(r['mode_correct'] for r in results)/len(results),'results':results},indent=2))
