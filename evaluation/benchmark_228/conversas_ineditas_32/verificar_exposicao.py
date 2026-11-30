from preparar import PROJECTS, folder, normalize, read, dump
questions=[normalize(t['question']) for c in read(folder/'gabarito.json').values() for t in c['turnos']]
patterns={'agent_datasus':['tests','datasus','docs','evaluation'],'text-to-sql-chatbot':['eval','src','knowledge','docs','frontend/src']}
files=0
matches=[]
for system,dirs in patterns.items():
    for sub in dirs:
        for path in (PROJECTS/system/sub).rglob('*'):
            if folder in path.parents or path.suffix not in {'.py','.md','.txt','.ts','.tsx','.yaml','.yml'} or not path.is_file(): continue
            normalized=normalize(path.read_text(errors='replace'))
            files+=1
            matches.extend((str(path.relative_to(PROJECTS)),q) for q in questions if q in normalized)
dump(folder/'exposicao_complementar.json', dict(arquivos=files,coincidencias=matches))
print(files, matches[:5])
