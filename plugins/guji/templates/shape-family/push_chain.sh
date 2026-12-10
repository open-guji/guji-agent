# 用法：pushfam.sh "事件族列表" "登记族列表" ；事件取 experiments/family-X/events.jsonl
. /home/user/venv/bin/activate
eval "$(python3 /home/user/guji-dev-secret/gsecrets.py export)" >/dev/null 2>&1
export GUJI_DATA_ROOT=$HOME/.guji-data GUJI_CV_ROOT=/home/user/open-guji-cv GUJI_ACTOR=QTW-family
cd /home/user/995ejelvk0-quan-tang-wen
D=$HOME/.guji-data/main/995ejelvk0
for i in 1 2 3 4 5 6; do
  rm -f $D/feedback/events/H-sheldon-qtw-*-20261210.jsonl.new
  guji db pull --force --no-glyph -w . >/dev/null 2>&1
  for f in $1; do cp experiments/family-$f/events.jsonl $D/feedback/events/H-sheldon-qtw-$f-20261210.jsonl; done
  for f in $2; do python3 tools/shape_family/family_flow.py register families/$f.yaml --ws . --with-family >/dev/null 2>&1; done
  if guji db push -w . > /tmp/pushfam.out 2>&1; then echo ok $i; grep -E '"rev_to"' /tmp/pushfam.out; break; fi
  for f in $1; do rm -f $D/feedback/events/H-sheldon-qtw-$f-20261210.jsonl; done
  sleep 3
done
guji db push --dry-run -w . 2>&1 | grep -cE '"insert": [1-9]|"update": [1-9]|"delete": [1-9]'
