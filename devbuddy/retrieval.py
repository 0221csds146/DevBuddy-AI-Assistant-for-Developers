import hashlib
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .config import ROOT
from .cache import cached
DOCS=ROOT/'knowledge'
def corpus():
    pieces=[];manifest=[]
    for p in sorted(DOCS.rglob('*')):
        if not p.is_file() or p.suffix.lower() not in {'.txt','.md','.pdf'}:continue
        raw=p.read_bytes();manifest.append((str(p.relative_to(DOCS)),hashlib.sha256(raw).hexdigest()))
        if p.suffix.lower()=='.pdf':
            from pypdf import PdfReader
            pages=[(f'{p.name} page {i}',page.extract_text() or '') for i,page in enumerate(PdfReader(str(p)).pages,1)]
        else:pages=[(p.name,raw.decode('utf-8',errors='replace'))]
        for source,text in pages:
            for pos in range(0,len(text),800):
                chunk=text[pos:pos+1000]
                if chunk.strip():pieces.append((source,chunk))
    return pieces,hashlib.sha256(repr(manifest).encode()).hexdigest()
def retrieve(uid,question,corpus_data=None):
    chunks,version=corpus_data or corpus()
    def run():
        if not chunks:return []
        texts=[text for _,text in chunks]
        try:
            vectors=TfidfVectorizer(stop_words='english').fit_transform(texts+[question])
            sims=cosine_similarity(vectors[-1],vectors[:-1]).ravel()
        except ValueError:return []
        return [(chunks[i][0],chunks[i][1],round(float(sims[i]),3)) for i in sims.argsort()[::-1][:4] if sims[i]>0.03]
    result,hit=cached(uid,'retrieval',{'uid':uid,'query':question,'version':version},run)
    return result,version,hit
