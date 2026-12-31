from .evidence import make_evidence, make_procedure
def procedure_from_annotation(title, category, goal, steps, source, timestamp_seconds, observed=False):
    state='OBSERVED' if observed else 'INFERRED'
    evidence=[make_evidence('Anotação técnica: '+title,state,source,timestamp_seconds,1.0 if observed else 0.5)]
    return make_procedure(title,category,goal,steps,evidence)
