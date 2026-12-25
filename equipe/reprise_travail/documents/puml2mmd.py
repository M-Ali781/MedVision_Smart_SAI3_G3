"""PlantUML (sous-ensemble du projet) -> Mermaid, pour les diagrammes de séquence et de classes."""
import re,html
def br(s): return s.replace('\\n','<br/>').replace(';',',').replace('#','n°')
def seq(t):
    out=['sequenceDiagram']; title=''
    stack=[]
    for l in t.splitlines():
        l=l.strip()
        if not l or l.startswith(("'",'@','skinparam','!')): continue
        if l.startswith('title '): title=l[6:]; continue
        if l=='autonumber': out.append('autonumber'); continue
        m=re.match(r'(actor|participant|database|queue) "([^"]+)" as (\w+)',l)
        if m:
            k,n,i=m.groups()
            if k=='actor': out.append(f'actor {i} as {n}')
            else:
                out.append((f'participant {i}@{{ "type": "{k}" }} as ' if k!='participant' else f'participant {i} as ')+br(n))
            continue
        m=re.match(r'\.\.\.(.*)\.\.\.$',l)
        if m: out.append(f'Note over {first},{last}: {br(m[1].strip())}'); continue
        m=re.match(r'(alt|opt|loop|else|end|group)\b ?(.*)',l)
        if m:
            k,x=m.groups(); out.append({'group':'critical'}.get(k,k)+' '+br(x)); continue
        m=re.match(r'(\w+) (--x|->|-->|-\)) (\w+) : (.*)',l)
        if m:
            a,ar,b,x=m.groups(); out.append(f"{a}{ {'->':'->>','-->':'-->>','-)':'-)','--x':'--x'}[ar]}{b}: {br(x)}"); continue
        raise SystemExit('seq ? '+l)
    return title,'\n'.join(out)
def seq_fix(t):
    global first,last
    ids=re.findall(r'^(?:actor|participant|database|queue) "[^"]+" as (\w+)',t,re.M); first,last=ids[1],ids[-1]
    return seq(t)
def typ(s): return s.replace('<','~').replace('>','~').replace('{unique}','«unique»')
def cls(t):
    out=['classDiagram','direction LR']; title=''; cur=None; note=None
    for l in t.splitlines():
        l=l.strip()
        if not l or l.startswith(("'",'@','skinparam','!')): continue
        if note is not None:
            if l=='end note': out.append(f'note for {note[0]} "{"<br/>".join(note[1])}"'); note=None
            else: note[1].append(l)
            continue
        if l.startswith('title '): title=l[6:]; continue
        m=re.match(r'enum (\w+) \{ (.*) \}',l)
        if m:
            out.append(f'class {m[1]} {{\n<<enumeration>>\n'+'\n'.join(m[2].split('\\n'))+'\n}'); continue
        m=re.match(r'(class|interface) (\w+)(?: <<(.+?)>>)? \{',l)
        if m: cur=m[2]; out.append(f'class {cur} {{'+(f'\n<<{m[3]}>>' if m[3] else '')); continue
        if l=='}': out.append('}'); cur=None; continue
        if cur: out.append(typ(re.sub(r'\) : ',') ',re.sub(r'^([-+]) ',r'\1',l)))); continue
        m=re.match(r'note (?:bottom|right|left|top) of (\w+)',l)
        if m: note=(m[1],[]); continue
        if re.search(r'\.\.>|\*--|-->|\.\.\|>',l): out.append(l); continue
        raise SystemExit('cls ? '+l)
    return title,'\n'.join(out)
