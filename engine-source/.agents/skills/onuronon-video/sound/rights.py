"""Which sounds may be in a film that earns money. The rules are in rights.json. Used by sound.py, by studio.py check and by `python rights.py`, which writes the page SOUND_LICENCES.md for people."""
import json,os,re,sys,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE,'rights.json'),encoding='utf8') as f: LAW=json.load(f)
def norm(s): return re.sub(r'\s+',' ',re.sub(r'[()_]',' ',re.sub(r'(?i)\bcreative commons\b','CC',s or '')).replace('CC-BY','CC BY').replace('BY NC','BY-NC').replace('BY SA','BY-SA').replace('BY ND','BY-ND')).strip().upper()
def rule(licence):
    """The rule for a licence, or None. Strict ones first: NC, ND and SA win over BY."""
    l=norm(licence); words=re.split(r'[^A-Z0-9]+',l)
    if 'NC' in words or 'NONCOMMERCIAL' in re.sub('[- ]','',l): return next(r for r in LAW['licences'] if 'CC BY-NC' in r['match'])
    H=[(len(m),r) for r in LAW['licences'] for m in r['match'] if re.match(re.escape(m)+r'(?![A-Z])',l)]
    return max(H,key=lambda q: q[0])[1] if H else None
def judge(e,publish=('youtube','facebook')):
    """(allowed, reason) for one voice, music file or clip."""
    l=e.get('licence','')
    if not l: return False,'no licence is given'
    r=rule(l)
    if not r: return False,f'the licence "{l}" is not known here. Read it. If it allows films that earn money, write LICENSED and say in "proof" where the permission is'
    if not r['ok']: return False,r['why']
    if r.get('proof') and not e.get('proof'): return False,'write in "proof" where the receipt or permission is'
    if r['credit'] and not e.get('credit'): return False,'this licence needs the name of the author: fill in "credit" (title, author) and "url"'
    no=[p for p in publish if r.get(p) is False]
    if no: return False,f"{r['name']} is not cleared for "+', '.join(no)+'. Use other sound, or take it out of "publish"'
    return True,r['may']
def items(P):
    O=[]
    for kind,K in (('voice','voice'),('music','music'),('clip','clips')):
        for e in P.get(K,[]):
            if 'file' not in e: continue
            f=os.path.basename(e['file']); t=e.get('t',e.get('from',0)); old=next((o for o in O if o['kind']==kind and (o['what']==f or kind=='voice') and all(o[a]==e.get(b,'') for a,b in (('author','credit'),('licence','licence'),('proof','proof'),('url','url')))),None)
            if old:
                old['at'].append(t); old['files'].add(f); old['what']=f if len(old['files'])==1 else f"{len(old['files'])} files, {sorted(old['files'])[0]} and others"; continue
            ok,why=judge(e,P.get('publish',('youtube','facebook'))); r=rule(e.get('licence','')) or {}
            O.append(dict(kind=kind,what=f,author=e.get('credit',''),url=e.get('url',''),licence=e.get('licence',''),proof=e.get('proof',''),ok=ok,why=why,credit=bool(r.get('credit')),at=[t],files={f}))
    return O
def library_items(used,lib,P):
    O=[]
    for s in sorted(used):
        q=lib['sources'][s]; r=rule(q['licence']); k=', '.join(sorted(used[s])) if isinstance(used,dict) else ''; O.append(dict(kind='library',what=q['title'],used=k,author=q['author'],url=q['url'],licence=q['licence'],proof='',ok=bool(r and r['ok']),why=r['may'] if r else 'unknown licence',credit=bool(r and r['credit']),at=[]))
    return O
def may_use(P,lib):
    """Sources a film can draw from, before it is mixed."""
    if P.get('mode')=='calculated': return {}
    K={e['kind'] for e in P['sounds'] if e.get('mode')!='calculated'}|{k for p in P['places'] if p.get('mode')!='calculated' for k in p['sounds']}; U={}
    for k in K:
        for q in lib['effects'].get(k,[]): U.setdefault(q['source'],set()).add(k)
    if any('mood' in m for m in P['music']): U.setdefault('vsco',set()).add('music'); U.setdefault('vcsl',set()).add('music')
    return U
def clock(t): return f'{int(t//60)}:{t%60:04.1f}'
def report(I):
    bad=[i for i in I if not i['ok']]; own=[i for i in I if i['kind']!='library']
    for i in own: print('OK  ' if i['ok'] else 'STOP',i['kind'],i['what'],'|',i['licence'] or 'no licence','|',i['why'])
    n=sum(i['kind']=='library' and i['ok'] for i in I); print(f'OK   {n} recordings of the library, all CC0' if n else 'No recordings of the library'); print('CLEARED for a film that earns money' if not bad else f'NOT CLEARED: {len(bad)} to solve'); return not bad
def write(I,P,out):
    """rights.md for the creator (check and keep it), credits.txt to paste under the film, credits.md as before."""
    bad=[i for i in I if not i['ok']]; must=[i for i in I if i['credit'] and i['ok']]; free=[i for i in I if not i['credit'] and i['ok']]; pub=' and '.join(P.get('publish',('youtube','facebook'))); cell=lambda s: str(s).replace('|','/')
    with open(os.path.join(out,'rights.md'),'w',encoding='utf8') as f:
        f.write(f"# Sound rights of this film\n\n**{'NOT CLEARED. Solve the lines marked STOP first.' if bad else 'CLEARED for a film that earns money on '+pub+'.'}**\nMade on {datetime.date.today()}, rules checked {LAW['checked']}. Keep this file with the film: it is your proof if a platform asks. {LAW['note']}\n\n")
        f.write('| State | What | Where or for what | Author | Licence | Link | Credit needed | What it means |\n|---|---|---|---|---|---|---|---|\n')
        for i in bad+must+free: f.write(f"| {'OK' if i['ok'] else '**STOP**'} | {i['kind']}: {cell(i['what'])} | {i.get('used') or ', '.join(clock(t) for t in i['at'][:6])+(' ...' if len(i['at'])>6 else '')} | {cell(i['author'])} | {cell(i['licence'])} | {i['url']} | {'yes' if i['credit'] else 'no'} | {cell(i['why'])}{' Proof: '+cell(i['proof']) if i['proof'] else ''} |\n")
        f.write('\nMusic with a mood name and all sounds that are not listed are made by the sound engine of this project. Nobody else has rights in them.\n\nPictures and film clips have their own list: `credits.md` of `scout_media.py`.\n')
        if any(i['kind']=='library' for i in I): f.write('\nIf an automatic claim comes for a CC0 sound: dispute it with the link in this table. Such claims happen by mistake, because many films use the same free sounds.\n')
    with open(os.path.join(out,'credits.txt'),'w',encoding='utf8') as f:
        if must: f.write('Sound credits\n'+''.join(f"{i['author']}{', '+i['url'] if i['url'] else ''}, licence {i['licence']}, changed (cut and mixed)\n" if i['licence']!='CLONED VOICE' else f"{i['author']}, {i['url']}\n" for i in must)+'\n')
        A=sorted({i['author'] for i in free if i['kind']=='library' and i['author']}); V=sorted({i['author'] for i in free if i['kind']=='voice' and i['author']})
        f.write(('Not a duty, but kind:\n' if must else '')+(''.join(f'Voice: {v}\n' for v in V))+('Free sounds (CC0): '+', '.join(A)+'\n' if A else '')+'Music and sound design: made with the Onuronon sound engine\n')
    with open(os.path.join(out,'credits.md'),'w',encoding='utf8') as f: f.write('# Sound sources\n\n'+''.join(f"- {i['what']}{' by '+i['author'] if i['author'] else ''}, {i['licence']}{', '+i['url'] if i['url'] else ''}\n" for i in I)+'- Other sounds and all music: made by the sound engine of this project\n')
def page(lib):
    """The page for people: every source, author, link and rule in one place."""
    E=lib['effects']; S=lib['sources']; o=['# Sound licences, sources and credits','',f"State: {LAW['checked']}. {LAW['note']}",'','## In short','','- Everything that the sound engine brings with it is free for films that earn money, on YouTube and on Facebook. No credit is a duty.','- The engine stops before the export when a voice, a music file or a clip has no licence that allows it.','- Every finished film gets three files: `rights.md` (the proof, keep it), `credits.txt` (paste it under the film) and `report.json`.','- The weak point is nearly always the **voice**, not the sound. See the table of voices.','','## Which licence allows what','','| Licence | In a film that earns money | Credit | YouTube | Facebook | What to watch |','|---|---|---|---|---|---|']
    yn=lambda v: 'yes' if v else 'no'
    for r in LAW['licences']: o.append(f"| {r['name']} | {'**yes**' if r['ok'] else '**no**'} | {'duty' if r['credit'] else 'not needed'} | {yn(r.get('youtube'))} | {yn(r.get('facebook'))} | {r.get('must_not') or 'Because '+r['why']}. |".replace('..','.')) if 'credit' in r else o.append(f"| {r['name']} | {'**yes**' if r['ok'] else '**no**'} | does not matter | no | no | Because {r['why']}. |")
    o+=['','## Voices','','| Voice | For films that earn money | Write in sound.json | Note |','|---|---|---|---|']+[f"| {v['voice']} | **{v['use']}** | {'`'+v['write']+'`' if v['write'] else 'not possible'} | {v['note']}{'. '+v['url'] if v.get('url') else ''} |" for v in LAW['voices']]
    o+=['','## Where sound can come from','','| Source | Allowed | Note |','|---|---|---|']+[f"| {v['source']} | **{v['use']}** | {v['note']}{'. '+v['url'] if v.get('url') else ''} |" for v in LAW['sources']]
    o+=['','## Before you publish','','1. Run `python .agents/skills/onuronon-video/sound/sound.py rights Projects/FILM/sound.json`. It must say CLEARED.','2. Open `rights.md` beside the finished sound and read the lines of voice, music and clips.','3. Paste `credits.txt` into the description, together with the picture credits of the film.','4. Keep `rights.md` with the film. If a platform claims a sound by mistake, dispute it with the link in that file.','5. A recording in which a person can be recognised needs the consent of that person, whatever the licence says.','','## Every recording in the library','',f'{sum(len(v) for v in E.values())+sum(len(v) for v in lib["instruments"].values())} files from {len(S)} sources. The labels were set by the people who uploaded them. The collection FSD50K, through which the single sounds were fetched, is described at https://zenodo.org/records/4060432 (its list is CC BY 4.0: Fonseca, Favory, Pons, Font, Serra; only clips marked CC0 were taken).','','| Used for | Title | Author | Licence | Link |','|---|---|---|---|---|']
    use={}
    for k,L in list(lib['instruments'].items())+list(E.items()):
        for r in L: use.setdefault(r['source'],[]).append(k)
    for s,q in sorted(S.items(),key=lambda x: (x[0].isdigit(),sorted(set(use.get(x[0],['-'])))[0])):
        if s in use: u=sorted(set(use[s])); o.append('| '+('music: '+str(len(u))+' instruments' if len(u)>4 else ', '.join(u))+f" | {q['title'].replace('|','/')} | {q['author']} | {q['licence']} | {q['url']} |")
    return '\n'.join(o)+'\n'
if __name__=='__main__':
    import sound; L=sound.library()
    bad=[s for s,q in L['sources'].items() if not (rule(q['licence']) or {}).get('ok') or not q.get('author') or not q.get('url')]
    if bad: raise SystemExit(f'Library sources without a clear licence: {bad}')
    p=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'SOUND_LICENCES.md')
    with open(p,'w',encoding='utf8') as f: f.write(page(L))
    print('written:',p)
