#!/bin/zsh
# build_crop.sh build|- 番号 幅 サンプル crop...   組み立ててから切り出しを描く(失敗したら止まる)
cd "$(dirname "$0")/../.."; export PATH="/Applications/Blender.app/Contents/MacOS:$PATH"
if [ "$1" = build ]; then ./run.sh build > /tmp/kgb.$$ 2>&1; if grep -q Traceback /tmp/kgb.$$; then grep -A12 Traceback /tmp/kgb.$$; exit 1; fi; grep "保存" /tmp/kgb.$$; rm /tmp/kgb.$$; fi
Blender -b build/kumagaya.blend -P scripts/compare.py -- --only $2 --width $3 --samples $4 ${5:+--crop} ${5:+"$5"} 2>&1 | grep -i "error\|Trace\|out/pair"
