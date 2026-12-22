from verifier import Evidence
from types import SimpleNamespace
def reputation(history):
    values={Evidence.COMPLIANT:1.,Evidence.ACCESS:1.-.4,Evidence.INTERFERENCE:1.-.6}
    average=None
    weight=0.
    for event in history:
        weight*=.8
        weight+=1
        value=values[event]
        if average is None:
            average=value
        else:
            average+=(value-average)/weight
    return SimpleNamespace(score=average*100 if history else None)

def reputation_with_progressive_frequency(history):
    score=reputation(history).score
    if not history:
        return SimpleNamespace(score=None)
    levels=0
    last=False
    for event in history:
        if event is Evidence.COMPLIANT:
            levels=max(0,levels-1)
            last=False
        else:
            if last: levels+=1
            last=True
    recent=history[-10:]
    freq=sum(e is not Evidence.COMPLIANT for e in recent)/len(recent)
    return SimpleNamespace(score=score*.9**levels*(1-.30*freq*min(1.,len(history)/10)))
