from ..character.spec import validate_character_spec
def validate_spec(spec):
    errors=[]
    try: validate_character_spec(spec)
    except (ValueError,KeyError,TypeError) as exc: errors.append(str(exc))
    return {'passed':not errors,'errors':errors}
def validate_mesh_metrics(metrics):
    errors=[]
    for key in ('vertices','edges','faces'):
        if key not in metrics or int(metrics[key])<0: errors.append(key+' ausente ou negativo')
    if metrics.get('vertices',0)==0: errors.append('malha sem vértices')
    if metrics.get('non_manifold_edges',0)>0: errors.append('arestas non-manifold')
    if metrics.get('zero_area_faces',0)>0: errors.append('faces de área zero')
    if metrics.get('normal_errors',0)>0: errors.append('problemas de normais')
    return {'passed':not errors,'errors':errors}
