import os
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
def env_int(name,default):
    try:return int(os.getenv(name,str(default)))
    except ValueError:return default
def env_float(name,default):
    try:return float(os.getenv(name,str(default)))
    except ValueError:return default
API_KEY=os.getenv('CAPG_API_KEY','')
BASE_URL=os.getenv('CAPG_GENERATIVE_URL','')
PRIMARY=os.getenv('CAPG_LLM_MODEL','openai.gpt-5-mini')
FALLBACK=os.getenv('CAPG_FALLBACK_MODEL','')
MAX_OUTPUT=env_int('MAX_OUTPUT_TOKENS',1000)
THRESHOLD=env_int('ROUTER_TOKEN_THRESHOLD',3500)
TTL=env_int('CACHE_TTL_SECONDS',3600)
SEMANTIC=os.getenv('ENABLE_SEMANTIC_CACHE','false').lower()=='true'
SEMANTIC_THRESHOLD=env_float('SEMANTIC_THRESHOLD',0.95)
