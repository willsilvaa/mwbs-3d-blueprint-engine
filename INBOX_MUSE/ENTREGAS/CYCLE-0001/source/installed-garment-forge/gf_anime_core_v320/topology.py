def recommend_mesh_density(detail_level):
    table={'preview':{'segments':16,'rings':12},'standard':{'segments':32,'rings':24},'high':{'segments':64,'rings':48}}
    if detail_level not in table: raise ValueError('detail_level deve ser preview, standard ou high')
    return dict(table[detail_level])
