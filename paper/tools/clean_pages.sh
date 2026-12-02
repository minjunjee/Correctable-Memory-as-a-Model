#!/bin/bash
# 회색 메모를 끈 판을 /tmp/cmm_clean에서 빌드하고, 전체 쪽수와 Limitations가 시작하는 쪽(본문은 그 앞까지, ACL 한도 8쪽)을 알려 준다.
cd "$(dirname "$0")/.."
D=/tmp/cmm_clean; rm -rf $D; mkdir -p $D
cp -r main.tex refs.bib acl.sty acl_natbib.bst figures $D/ 2>/dev/null
ln -sfn /data/minjun_dev/tools/fonts $D/fonts
sed -i 's/\\newif\\ifnotes \\notestrue/\\newif\\ifnotes \\notesfalse/' $D/main.tex
(cd $D && XDG_CACHE_HOME=/data/minjun_dev/cache /data/minjun_dev/tools/tectonic --keep-intermediates main.tex >/dev/null 2>&1)
n=$(gs -q -dNODISPLAY -dNOSAFER -c "($D/main.pdf) (r) file runpdfbegin pdfpagecount = quit" 2>/dev/null)
lim=$(grep -o 'newlabel{sec:limitations}{{[^}]*}{[0-9]*}' $D/main.aux | grep -o '{[0-9]*}$' | tr -d '{}')
rel=$(grep -o 'newlabel{sec:related}{{[^}]*}{[0-9]*}' $D/main.aux | grep -o '{[0-9]*}$' | tr -d '{}')
echo "전체 쪽수: $n, Related Work 시작: $rel쪽, Limitations 시작: $lim쪽"
