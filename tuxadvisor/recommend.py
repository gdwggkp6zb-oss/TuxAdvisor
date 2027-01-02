"""Transparent heuristic ranking; never a certification of device compatibility."""
from .catalog import architecture, support_state

LIGHT = {'Xfce','LXQt','LXDE','IceWM','Fluxbox','JWM','herbstluftwm','MATE'}
USES = ('general','gaming','development','server','media')
LEVELS = ('beginner','intermediate','advanced')

def recommend(data, hardware, usage='general', level='beginner', desktop=None, stability=True, free_gb=None, today=None):
    if usage not in USES or level not in LEVELS:
        raise ValueError('Invalid profile')
    native = architecture(hardware.get('native'))
    ram = hardware.get('ram_usable') or hardware.get('ram')
    values = {'ram':ram/1e9 if ram else None,'cpu_cores':hardware.get('cores') or None,'free_storage':free_gb,'cpu_clock':None}
    results=[]
    for e in data['entries']:
        reasons=[]; warnings=['device_check']; score=50
        if native and native not in e['architectures']:
            results.append(dict(entry=e,score=None,status='excluded',reasons=[],warnings=['architecture_mismatch'])); continue
        if not native: warnings.append('architecture_unknown')
        elif native not in ('x86','x86-64'): warnings.append('platform_check')
        if e['architecture_scope']=='installer': warnings.append('installer_only')
        if not e['requirements']: warnings.append('requirements_missing')
        failed=False
        for rule in e['requirements']:
            metric=rule['metric']; actual=values[metric]
            if actual is None: warnings.append('unknown:'+metric)
            elif actual < rule['value']:
                warnings.append('below:'+metric+':'+rule['level'])
                if rule['level']=='minimum': failed=True
                else: score-=12
            else: reasons.append('meets:'+metric+':'+rule['level'])
        if failed:
            results.append(dict(entry=e,score=None,status='excluded',reasons=reasons,warnings=warnings)); continue
        if desktop:
            if desktop in e['desktops']: score+=18; reasons.append('desktop_match')
            else: score-=10
        if stability and e['channel'] in ('lts','stable'): score+=12; reasons.append('stable')
        if support_state(e,today)=='past_date': score-=35; warnings.append('support_past')
        elif support_state(e,today)!='published_standard': warnings.append('support_check')
        if ram and ram < 6e9 and LIGHT.intersection(e['desktops']): score+=15; reasons.append('light')
        if ram and ram < 4e9 and not LIGHT.intersection(e['desktops']): score-=15; warnings.append('heavy')
        if usage=='gaming' and e['id']=='bazzite': score+=22; reasons.append('gaming')
        if usage=='gaming' and any('NVIDIA' in g.upper() for g in hardware.get('gpu',[])): warnings.append('nvidia')
        if usage=='development' and e['family'] in ('Ubuntu','Debian','Fedora'): score+=10; reasons.append('development')
        if usage=='server': warnings.append('server_catalog')
        if level=='beginner' and (e['family'] in ('Ubuntu','Linux Mint') or e['id'].startswith('mint-')): score+=12; reasons.append('beginner')
        if level=='beginner' and e['id']=='arch': score-=25; warnings.append('advanced')
        if level=='advanced' and e['id']=='arch': score+=10; reasons.append('advanced_choice')
        if free_gb is None: warnings.append('storage_check')
        results.append(dict(entry=e,score=max(0,min(100,score)),status='unverified',reasons=reasons,warnings=list(dict.fromkeys(warnings))))
    return sorted(results,key=lambda r:(r['score'] is None,-(r['score'] or 0),r['entry']['name']))
