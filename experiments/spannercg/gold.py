import ast,collections,pathlib,json,sys,subprocess
from pathlib import Path
roots={'flask':'src/flask','fastapi':'fastapi','django':'django'}
def graph(repo):
    defs=collections.defaultdict(list)
    calls=[]
    for p in sorted((Path(repo)/roots[repo]).rglob('*.py')):
        if not p.is_file(): continue
        tree=ast.parse(p.read_bytes())
        file=str(p.relative_to(repo))
        aliases={a.asname:a.name for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) for a in n.names if a.asname}
        for node in tree.body:
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):defs[node.name].append(file)
        def walk(n,owner=None):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                owner=n.name if n in tree.body and not isinstance(n,ast.ClassDef) else None
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
                calls.append((aliases.get(n.func.id,n.func.id),file,owner,n.lineno))
            for child in ast.iter_child_nodes(n):walk(child,owner)
        walk(tree)
    unique={k:v[0] for k,v in defs.items() if len(v)==1}
    def trace(s,d):
        active={s};result=[]
        for i in range(d):
            layer=[(k,f,o,l) for k,f,o,l in calls if k in active]
            result.append(layer)
            active={o for k,f,o,l in layer if o and unique.get(o)==f}
        return result
    return unique,trace
selection={
'flask':'find_best_app prepare_import get_debug_flag get_load_dotenv _split_blueprint_path _endpoint_from_view_func _dump_loader_info has_level_handler _find_package_path _prepare_send_file_kwargs',
'fastapi':'validate_max_body_size get_openapi get_dependant solve_dependencies create_model_field jsonable_encoder request_params_to_args _uses_scopes get_model_fields _annotation_is_sequence',
'django':'_get_cached_resolver _get_backends get_user_model get_current_site safe_join patch_vary_headers get_current_timezone is_aware load_command_class get_default_timezone'}
if __name__=='__main__':
    data={}
    for repo in roots:
        defs,tr=graph(repo)
        tasks=[]
        for i,k in enumerate(selection[repo].split()):
            d=[1]*6+[2]*3+[2 if repo=='flask' else 3]
            layers=tr(k,d[i])
            assert all(layers),k
            tasks.append(dict(symbol=k,file=defs[k],depth=d[i],gold=sorted({x[1] for l in layers for x in l}),layers=layers))
        data[repo]=dict(sha=subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip(),tasks=tasks)
    Path('plan.json').write_text(json.dumps(data,indent=2))
