from devbuddy.cache import digest
from devbuddy.safety import redact,validate
from devbuddy.router import estimate
from devbuddy.retrieval import corpus
import pytest
def test_keys_stable():assert digest({'a':1,'b':2})==digest({'b':2,'a':1})
def test_redact():assert '[REDACTED]' in redact('api_key=supersecret123456')
def test_empty():
    with pytest.raises(ValueError):validate(' ')
def test_estimate():assert estimate([{'content':'abcd'*10}])==10
def test_corpus():assert corpus()[0]
