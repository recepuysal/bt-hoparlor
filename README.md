# Bluetooth hoparlör kasası

3B baskı kasa (v0.1): iki 8 Ω 5 W hoparlör, XH-A158 (PAM8403, BT 5.0) amfi (dik montaj, pot mili yukarı), 18650 pil, TP4056 şarj, TPS61088 yükseltici, USB-C.

**Görüntüleyici:** https://recepuysal.github.io/bt-hoparlor/

## Klasörler
- `index.html`, `models.js` — GitHub Pages sayfası (`viewer/` içindekinin kopyası)
- `mechanical/case.py` — parametrik CadQuery modeli (`P` sözlüğü)
- `mechanical/pack.py` — `out/*.stl` → `viewer/models.js`
- `mechanical/ref/` — referans modeller (pil, modüller, anahtar, USB-C, hoparlör, XH-A158 dik çizimi)
- `out/` — basılacak parçalar: `govde`, `arka_kapak`, `ses_dugmesi` (STL + STEP) ve referans STL'ler

## Yeniden üretme
```
cd mechanical
py -3.12 case.py      # out/ altına STL/STEP yazar, çakışmaları yazdırır
py -3.12 pack.py      # viewer/models.js
```
Sonra `viewer/index.html` ve `viewer/models.js` kök klasöre kopyalanır.
Gerekenler: Python 3.12, `pip install cadquery numpy`.
