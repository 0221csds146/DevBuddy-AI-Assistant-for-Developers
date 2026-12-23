"""Validated local ETL: approved files only, quarantine invalid files, manifest output."""
import hashlib,json,shutil
from pathlib import Path
from pydantic import BaseModel,Field,ValidationError
from .config import ROOT
INBOX=ROOT/'inbox'
DOCS=ROOT/'knowledge'
QUARANTINE=ROOT/'quarantine'
class DocumentRecord(BaseModel):
    filename:str=Field(min_length=1)
    sha256:str=Field(min_length=64,max_length=64)
    bytes:int=Field(gt=0,le=10_000_000)
    department:str=Field(min_length=2,max_length=60)
    status:str='indexed'

def ingest():
    for folder in (INBOX,DOCS,QUARANTINE):folder.mkdir(exist_ok=True)
    results=[]
    for path in sorted(INBOX.iterdir()):
        if not path.is_file():continue
        try:
            if path.suffix.lower() not in {'.pdf','.txt','.md'}:raise ValueError('Unsupported extension')
            raw=path.read_bytes()
            if not raw or len(raw)>10_000_000:raise ValueError('File must be 1 byte to 10 MB')
            if path.suffix.lower()=='.pdf':
                from pypdf import PdfReader
                if not any((p.extract_text() or '').strip() for p in PdfReader(str(path)).pages):raise ValueError('No extractable PDF text')
            elif not raw.decode('utf-8').strip():raise ValueError('Empty text')
            record=DocumentRecord(filename=path.name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),department='Developer')
            destination=DOCS/path.name
            if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest()!=record.sha256:
                destination=DOCS/f'{path.stem}_{record.sha256[:8]}{path.suffix}'
            shutil.move(str(path),str(destination))
            results.append(record.model_dump())
        except Exception as exc:
            destination=QUARANTINE/path.name
            if destination.exists():destination=QUARANTINE/f'{path.stem}_rejected{path.suffix}'
            shutil.move(str(path),str(destination))
            results.append({'filename':path.name,'status':'quarantined','reason':str(exc)[:300]})
    (ROOT/'ingestion_manifest.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    return results
if __name__=='__main__':print(json.dumps(ingest(),indent=2))
