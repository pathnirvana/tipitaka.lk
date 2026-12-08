import json, os, re, subprocess
ROMAN = '/Volumes/2TB/node/misc-ai/bjt-scans/pipeline/lib/roman.mjs'
SPUNCT = '“”‘’"\'.,:;!?–—-[](){}0123456789 '


def conv(strings, sinh=False):
    r = subprocess.run(['node', ROMAN] + (['--sinh'] if sinh else []), input=json.dumps(sorted(set(strings))),
                       capture_output=True, text=True, cwd=os.path.dirname(ROMAN), check=True)
    return json.loads(r.stdout)


def rcore(s):
    return re.sub(r'\{\w+\}', '', s).strip(SPUNCT).lower()


def score(s):
    s = re.sub(r'\{\w+\}', '', s.replace('‍', '').replace('**', '').replace('__', ''))
    return s.strip(SPUNCT)
