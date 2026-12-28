#!/bin/bash
# push.sh <target-folder> <commit-message> <file> [file...]
# Stage files on the GitHub upload page, commit them with the message given, and print only what
# was observed. It never claims a file landed: the proof is prove_git.py by blob, after the push.
#
# 28 Dec 2026 (main): a runner with no pin is a runner that can be silently different tomorrow,
# so this file checks its own sha256 against ~/med7-push/push.sha256 and refuses to run on a
# mismatch. The pinned value is also recorded in .build/README.md on origin, so a rebuilt
# environment can be told apart from a quiet edit. A missing pin refuses too, unless
# RUNNER_UNPINNED=1 is set deliberately.
set -u
SELF=$(sha256sum "$0" | cut -d' ' -f1)
PINFILE="$HOME/med7-push/push.sha256"
PIN=$(cat "$PINFILE" 2>/dev/null || true)
if [ -z "$PIN" ]; then
  if [ "${RUNNER_UNPINNED:-0}" != 1 ]; then
    echo "RUNNER UNPINNED: no $PINFILE. This runner is $SELF. Recreate the pin from the value"
    echo "recorded in .build/README.md, or set RUNNER_UNPINNED=1 if you know this copy is right."
    exit 4
  fi
  echo "runner: $SELF (UNPINNED — allowed by RUNNER_UNPINNED=1)"
elif [ "$SELF" != "$PIN" ]; then
  echo "RUNNER HASH MISMATCH: this file is $SELF, the pin says $PIN — refusing to run"
  exit 4
else
  echo "runner: $SELF (pin ok)"
fi
FOLDER=${1:-}; MSG=$2; shift 2
files=("$@")
[ ${#files[@]} -eq 0 ] && { echo "no files given"; exit 1; }
L=$(cat /tmp/lease.txt); T=$(cat /tmp/tab.txt)
URL="https://github.com/med7tv/med7tv.github.io/upload/main"
[ -n "$FOLDER" ] && URL="$URL/$FOLDER"
for f in "${files[@]}"; do
  rel=${f#*/site/}
  want=$(dirname "$rel"); [ "$want" = "." ] && want=""
  [ "$FOLDER" != "$want" ] && { echo "WRONG FOLDER: $f belongs in '$want', batch targets '$FOLDER' — refusing"; exit 2; }
done
tools cloud_browser navigate --lease-id "$L" --tab-id "$T" --url "$URL" --json >/dev/null 2>&1
sleep 4
getref() {
  tools cloud_browser read-page --lease-id "$L" --tab-id "$T" --json 2>/dev/null \
    | grep -o 'Choose your files[^]]*ref=[a-z0-9]*' | grep -o 'ref=[a-z0-9]*' | head -1 | cut -d= -f2
}
REF=$(getref); [ -z "${REF:-}" ] && { echo "NO FILE INPUT REF"; exit 1; }
N=0
for f in "${files[@]}"; do
  out=$(tools cloud_browser upload-file --lease-id "$L" --tab-id "$T" --ref "$REF" --file-path "$f" --json 2>&1)
  case "$out" in *'"uploaded":true'*) : ;; *) echo "UP FAILED $f :: $out"; exit 1;; esac
  seen=$(printf '%s' "$out" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("page_file_name") or "")')
  want=$(basename "$f")
  if [ -n "$seen" ] && [ "$seen" != "$want" ]; then echo "NAME CHANGED: meant $want, the site took $seen — refusing this batch"; exit 2; fi
  N=$((N+1))
  REF=$(getref); [ -z "${REF:-}" ] && { echo "NO FILE INPUT REF AFTER UPLOAD"; exit 1; }
done
sleep 2
staged=$(tools cloud_browser read-page --lease-id "$L" --tab-id "$T" --format text --json 2>&1)
miss=0
for f in "${files[@]}"; do
  b=$(basename "$f")
  printf '%s' "$staged" | grep -qF -- "$b" || { echo "NOT STAGED: $b"; miss=$((miss+1)); }
done
[ "$miss" -gt 0 ] && { echo "UNVERIFIED BATCH: $miss file(s) not visible on the page — not committing"; exit 3; }
MSGJS=$(printf '%s' "$MSG" | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()))')
res=$(tools cloud_browser execute-js --lease-id "$L" --tab-id "$T" --json --script "
const msg=$MSGJS;
const inp=document.querySelector('#commit-summary-input');
if(!inp) return {error:'no summary input'};
const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
setter.call(inp,msg); inp.dispatchEvent(new Event('input',{bubbles:true}));
inp.dispatchEvent(new Event('change',{bubbles:true}));
const now=document.querySelector('#commit-summary-input').value;
if(now!==msg) return {error:'summary did not take', got:now};
const btns=[...document.querySelectorAll('button')].filter(b=>b.textContent.trim().startsWith('Commit changes'));
if(!btns.length) return {error:'no commit button'};
btns[btns.length-1].click();
return {clicked:true, files:$N, summary:now};
" 2>&1)
case "$res" in *'"clicked":true'*) echo "commit: $res" ;; *) echo "COMMIT FAILED :: $res"; exit 1;; esac
sleep 10
after=$(tools cloud_browser read-page --lease-id "$L" --tab-id "$T" --format text --json 2>&1 | python3 -c 'import json,sys;print(json.load(sys.stdin).get("content","")[:160].replace("\n"," "))')
echo "after: $after"
echo "PUSH SENT — this is not a proof. Prove by blob: prove_git.py --batch <list>"
exit 0
