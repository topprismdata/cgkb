#!/bin/bash
cd ~/cgkb
declare -A CITIES=( [610300000000]="宝鸡市 baoji" [610400000000]="咸阳市 xianyang" [610500000000]="渭南市 weinan" [610600000000]="延安市 yanan" [610700000000]="汉中市 hanzhong" [610800000000]="榆林市 youling" [610900000000]="安康市 ankang" [611000000000]="商洛市 shanluo" )
for code in 610300000000 610400000000 610500000000 610600000000 610700000000 610800000000 610900000000 611000000000; do
  read scope pyma <<< "${CITIES[$code]}"
  outdir="build-output/${pyma}-v1"
  echo "=== $scope ($code) -> $outdir ==="
  python3 scripts/build_fence.py --scope "$scope" --parent-code "$code" \
    --t02 data/t02-raw/陕西村界/陕西省村界/C_陕西省.shp \
    --output-dir "$outdir" 2>&1
done
echo "ALL DONE"
