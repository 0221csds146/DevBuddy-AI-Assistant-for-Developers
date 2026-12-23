from .config import PRIMARY,FALLBACK,THRESHOLD
def estimate(messages):return max(1,sum(len(m['content']) for m in messages)//4)
def select(messages):
    tokens=estimate(messages)
    return (FALLBACK if FALLBACK and tokens>THRESHOLD else PRIMARY),tokens
