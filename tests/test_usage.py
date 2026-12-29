"""python3 tests/test_usage.py: the monthly limit and the quick look, with made-up accounts in a throwaway home."""
import calendar, json, os, subprocess, sys, tempfile, time
U=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../mods/quota-bar/usage.py'); iso=lambda d:time.strftime('%Y-%m-%dT%H:%M:%S.000Z',time.gmtime(time.time()+d))
g=time.gmtime(); start=calendar.timegm((g.tm_year,g.tm_mon,1,0,0,0))
LIM="You've hit your individual spend limit"
def ans(d,err=None): return dict(type='assistant',timestamp=iso(d),sessionId='s',isApiErrorMessage=bool(err),message=dict(id=str(d),model='<synthetic>' if err else 'claude-x',content=[dict(type='text',text=err or 'ok')]))
own=lambda u:dict(type='session-owner',accountUuid=u)
def run(*files,want):
    with tempfile.TemporaryDirectory() as h:
        c=h+'/.claude'; os.makedirs(c+'/projects/p'); os.makedirs(h+'/.config')
        import re; src=open(U).read(); cache=re.search(r'^CACHE = (.*)$',src,re.M)[1]
        cd=eval(cache,{'HOME':h,'os':os}); os.makedirs(cd,exist_ok=True)
        json.dump(dict(spend_accounts=['me@example.com']),open(h+'/.config/herdr-quota-bar.json','w')); open(c+'/statusline_acct','w').write('me@example.com')
        for i,f in enumerate(files): open(f'{c}/projects/p/{i}.jsonl','w').write('\n'.join(map(json.dumps,f))+'\n')
        json.dump(dict(acct='me@example.com',uuid='A'),open(cd+'/acct_uuid.json','w'))
        json.dump(dict(start=start,base=0,total=98,at=time.time(),me='A'),open(cd+'/spend.json','w'))
        o=subprocess.run([sys.executable,'-B',U,'--zh'],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
        t=[x for x in json.loads(o.stdout)['tools'] if x['name']=='Claude'][0]['quotas'][0]
        assert t['left']==want,(t,want,o.stderr[-500:]); return t['lines']
assert run([own('A'),ans(-500),ans(-100,LIM)],want=0)[0]=='用完了'
run([ans(-500),ans(-100,LIM),own('A')],want=0)              # the name comes last in the file
run([own('A'),ans(-100,LIM)],[own('A'),ans(-50)],want=2)     # raised: another chat got an answer
run([own('B'),ans(-100,LIM)],[own('A'),ans(-500)],want=2)    # somebody else's limit
run([own('A'),ans(-100,LIM)],[own('B'),ans(-50)],want=0)     # another account's answer does not clear it
run([own('A'),ans(-100,LIM),ans(-50,'API Error: 529')],want=0)
run([own('A'),ans(-500),ans(-50,'API Error: 529')],want=2)
run([own('A'),ans(-40*86400,LIM)],want=2)                    # last month
run([own('A'),ans(-500)],want=2)

# the quick look: a chat that grows is read on from where it was, and an older chat's old numbers do not win
with tempfile.TemporaryDirectory() as h:
    c, cd = h+'/.claude', h+'/.cache/herdr-quota-bar'; os.makedirs(c+'/projects/p'); os.makedirs(h+'/.config'); os.makedirs(cd)
    def quick():
        o = subprocess.run([sys.executable,'-B',U,'--zh','--quick',c],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
        return [q['left'] for q in json.loads(o.stdout)[c]]
    def add(*rows, end='\n'): open(c+'/projects/p/0.jsonl','a').write('\n'.join(map(json.dumps,rows))+end)
    reset = time.time()+9000
    def status(used, at=reset): json.dump(dict(rate_limits=dict(five_hour=dict(used_percentage=used,resets_at=at))),open(c+'/statusline_input.json','w'))
    open(c+'/statusline_acct','w').write('you@example.com')
    status(60); assert quick()==[40]
    status(55); assert quick()==[40]            # an idle chat wrote its old numbers
    status(61); assert quick()==[39]
    status(3, reset+18000); assert quick()==[97]  # a new window starts over
    os.remove(c+'/statusline_input.json'); open(c+'/statusline_acct','w').write('me@example.com')
    json.dump(dict(spend_accounts=['me@example.com']),open(h+'/.config/herdr-quota-bar.json','w'))
    json.dump(dict(acct='me@example.com',uuid='A'),open(cd+'/acct_uuid.json','w'))
    json.dump(dict(start=start,base=0,total=98,at=0,me='A'),open(cd+'/spend.json','w'))
    add(own('A'),ans(-500)); assert quick()==[2]
    add(ans(-100,LIM),end=''); assert quick()==[2]   # the line is still being written
    add(end='\n'); assert quick()==[0]
    add(ans(-50)); assert quick()==[2]               # the limit was raised

# tokens: each chat's own count and the total of the window, cache included; older replies and repeats are left out
with tempfile.TemporaryDirectory() as h:
    c, cd = h+'/.claude', h+'/.cache/herdr-quota-bar'; os.makedirs(c+'/projects/p'); os.makedirs(cd)
    open(c+'/statusline_acct','w').write('you@example.com'); json.dump(dict(acct='you@example.com',uuid='A'),open(cd+'/acct_uuid.json','w'))
    json.dump(dict(rate_limits=dict(five_hour=dict(used_percentage=10,resets_at=time.time()+9000))),open(c+'/statusline_input.json','w'))
    def said(sid,mid,d,n): return dict(type='assistant',timestamp=iso(d),sessionId=sid,message=dict(id=mid,model='claude-x',usage=dict(input_tokens=n,output_tokens=1,cache_read_input_tokens=2,cache_creation_input_tokens=3)))
    for sid,rows in dict(a=[said('a','1',-100,1000),said('a','1',-100,1000),said('a','0',-20000,5000)],b=[said('b','2',-50,10)]).items():
        open(f'{c}/projects/p/{sid}.jsonl','w').write('\n'.join(map(json.dumps,[own('A')]+rows))+'\n')
    o=subprocess.run([sys.executable,'-B',U,'--zh'],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
    t=[x for x in json.loads(o.stdout)['tools'] if x['name']=='Claude'][0]
    assert [r['tokens'] for r in t['sessions']]==[1006,16] and t['tokens']==1022 and t['limit']==10220,(t,o.stderr[-500:])
# Codex at its usage limit: the fullest window shows 0% until it resets or newer numbers come
def codex(reset, *files):
    with tempfile.TemporaryDirectory() as h:
        d = h+'/.codex/sessions/2026/01/01'; os.makedirs(d); os.makedirs(h+'/.claude'); os.makedirs(h+'/.cache/herdr-quota-bar')
        for i,rows in enumerate(files):
            open(f'{d}/{i}.jsonl','w').write('\n'.join(json.dumps(r, separators=(',', ':')) for r in rows)+'\n')
        o = subprocess.run([sys.executable,'-B',U,'--quick',h+'/.claude'],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
        return [q['left'] for q in json.loads(o.stdout)['Codex']]
def numbers(d, reset):
    w = lambda used, minutes, at: dict(used_percent=used, window_minutes=minutes, resets_at=at)
    return dict(timestamp=iso(d), type='event_msg', payload=dict(type='token_count', rate_limits=dict(primary=w(94,300,reset), secondary=w(30,10080,time.time()+500000))))
def done(d, **more): return dict(timestamp=iso(d), type='event_msg', payload=dict(type='task_complete', **more))
hit = done(-50, error=dict(codex_error_info='usage_limit_exceeded', message='x'))
later = time.time()+9000
assert codex(later, [numbers(-100,later), hit]) == [0,70]
assert codex(later, [numbers(-100,later)], [hit]) == [0,70]             # the error is in another chat's file
assert codex(later, [hit], [numbers(-100,later)]) == [0,70]             # whichever file was written last
assert codex(0, [numbers(-100,time.time()-10), hit]) == [100,70]        # that window has reset since
assert codex(later, [hit], [numbers(-10,later)]) == [6,70]              # newer numbers win
assert codex(later, [numbers(-100,later), done(-50, last_agent_message='"codex_error_info":"usage_limit_exceeded"')]) == [6,70]
# Antigravity at its limit still reports 2%: its log says the quota is used up
def agy(left, reset, wait, cached=False):
    with tempfile.TemporaryDirectory() as h:
        log = h+'/.gemini/antigravity-cli/log'; os.makedirs(log); os.makedirs(h+'/.local/bin'); os.makedirs(h+'/.claude')
        b = dict(window='weekly', remaining_fraction=left, reset_time=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(reset)))
        out = json.dumps(dict(command=dict(data=dict(groups=[dict(name='G', buckets=[b])]))))
        open(h+'/.local/bin/agy','w').write(f"#!/bin/sh\n[ $1 = --version ] && echo 1.2.0 || echo '{out}'\n"); os.chmod(h+'/.local/bin/agy',0o755)
        at = time.strftime('%m%d %H:%M:%S', time.localtime(time.time()-3600))
        open(log+'/cli-1.log','w').write(f'I{at}.0 1 a.go:1] hi\nE{at}.0 1 a.go:1] (HTTP 429): Individual quota reached. Resets in {wait}.: again Resets in {wait}.\n')
        if cached:  # saved a moment ago by an older copy of the script
            os.makedirs(h+'/.cache/herdr-quota-bar'); json.dump([dict(name='G', buckets=[b])], open(h+'/.cache/herdr-quota-bar/agy.json','w'))
        o = subprocess.run([sys.executable,'-B',U,'--zh'],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
        return [t for t in json.loads(o.stdout)['tools'] if t['name']=='Antigravity'][0]['quotas'][0]['left']
soon = time.time()-3600+100*3600+5*60
assert agy(.0167, soon, '100h5m0s') == 0
assert agy(.0167, soon, '100h5m0s', cached=True) == 0
assert agy(.0167, soon, '20h5m0s') == 2      # an error from another window
assert agy(.5, soon, '100h5m0s') == 50       # topped up since
# the tab's model letter: the last model that answered, kept while a cleared chat has no answer yet
with tempfile.TemporaryDirectory() as h:
    c = h+'/.claude'; os.makedirs(c+'/projects/p'); os.makedirs(c+'/sessions'); os.makedirs(h+'/.local/bin')
    hc = h+'/.local/bin/herdr-core'
    open(hc,'w').write('#!/bin/sh\n[ $1 = ls ] && echo \'{"terminals":[{"address":"t1","where":"w / tab"}]}\' || echo \'{"pid":4242}\'\n'); os.chmod(hc,0o755)
    def letter(sid, *models):
        json.dump(dict(pid=4242,sessionId=sid),open(c+'/sessions/4242.json','w'))
        for m in models: open(f'{c}/projects/p/{sid}.jsonl','a').write(json.dumps(dict(message=dict(model=m)),separators=(',',':'))+'\n')
        last = h+'/.cache/herdr-quota-bar/last.json'
        if os.path.exists(last): os.remove(last)
        o = subprocess.run([sys.executable,'-B',U,'--zh'],env=dict(HOME=h,PATH='/usr/bin:/bin'),capture_output=True,text=True)
        return json.loads(o.stdout)['models'].get('t1')
    assert letter('a') == ''
    assert letter('a','claude-opus-x') == 'O'
    assert letter('a','claude-sonnet-x') == 'S'
    assert letter('b') == 'S'                    # just cleared
print('OK')
