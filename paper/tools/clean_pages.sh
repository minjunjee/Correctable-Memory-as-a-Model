#!/bin/bash
# 회색 메모를 끈 판을 /tmp/cmm_clean에서 빌드해 paper/main_clean.pdf로 복사하고, 전체 쪽수와 본문(결론 마지막 문장의 label bodyend)이 끝나는 쪽을 알려 준다. ACL 한도는 본문 8쪽이고 Limitations는 쪽수에 들지 않는다.
cd "$(dirname "$0")/.."
D=/tmp/cmm_clean; rm -rf $D; mkdir -p $D
cp -r main.tex refs.bib acl.sty acl_natbib.bst figures $D/ 2>/dev/null
ln -sfn /data/minjun_dev/tools/fonts $D/fonts
sed -i 's/\\newif\\ifnotes \\notestrue/\\newif\\ifnotes \\notesfalse/' $D/main.tex
(cd $D && XDG_CACHE_HOME=/data/minjun_dev/cache /data/minjun_dev/tools/tectonic --keep-intermediates main.tex >/dev/null 2>&1)
n=$(gs -q -dNODISPLAY -dNOSAFER -c "($D/main.pdf) (r) file runpdfbegin pdfpagecount = quit" 2>/dev/null)
lim=$(grep -o 'newlabel{sec:limitations}{{[^}]*}{[0-9]*}' $D/main.aux | grep -o '{[0-9]*}$' | tr -d '{}')
rel=$(grep -o 'newlabel{sec:related}{{[^}]*}{[0-9]*}' $D/main.aux | grep -o '{[0-9]*}$' | tr -d '{}')
end=$(grep -o 'newlabel{bodyend}{{[^}]*}{[0-9]*}' $D/main.aux | grep -o '{[0-9]*}$' | tr -d '{}')
echo "전체 쪽수: $n, Related Work 시작: $rel쪽, 본문(결론) 끝: $end쪽 (지금은 쪽수 제한 없는 확장판, ACL long판은 8 이하), Limitations 시작: $lim쪽"
cp "$D/main.pdf" main_clean.pdf   # 메모를 끈 제출용 판
