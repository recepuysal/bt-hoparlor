import math
"""Bluetooth hoparlör kasası (CadQuery, parametrik).

Eksenler: X genişlik (merkez 0), Y derinlik (ön yüz y=0, arka +Y), Z yükseklik (taban z=0).
Çalıştır:  py -3.12 case.py   ->  ../out/*.stl, *.step, sahne.json

Tahmini ölçüler (parça gelince ölçülüp düzeltilecek) P içinde 'TAHMIN' ile işaretli.
"""
import json
from pathlib import Path

import cadquery as cq

KOK = Path(__file__).resolve().parent
REF = KOK / "ref"
OUT = KOK.parent / "out"
OUT.mkdir(exist_ok=True)

P = dict(
    # dış zarf
    W=219.0, D=76.0, H=59.0, t=2.5, R=10.0,
    # hoparlör 8 Ω 5 W kutu modül — ölçüler ref/hoparlor_kutu.stl'den
    hop_w=99.5, hop_h=44.8, hop_d=21.3,
    hop_x=55.5,            # sağ/sol hoparlör merkezleri ±hop_x (lehim uçları ortaya bakar)
    hop_delik=(90.0, 36.0), hop_delik_d=6.3,     # 4 köşe deliği
    hop_surucu_x=21.0, hop_surucu_d=35.8, hop_acik_d=29.4,   # 2 yuvarlak sürücü / sürücü
    oturak=3.0,            # ön duvar arkasındaki oturma bloğu kalınlığı
    pim_d=6.0, pim_h=5.0,  # köşe deliklerine giren hizalama pimi (içinden M3 vida)
    izgara_d=2.6, izgara_p=3.7,
    izg_w=84.0, izg_h=38.0, izg_r=7.0, izg_gom=0.0,   # ön yüz düz (kullanıcı isteği; eskiden 0,6 gömme)
    acik_w=82.0, acik_h=37.0,                          # oturma bloğundaki arka açıklık (pimlerin arasında)
    # XH-A158 (45 x 41.8), tavana asılı, pot üstten çıkar
    # XH-A158 DİK montaj (kullanıcının ref/xh_dikey.step çizimi): kart 45 x 42, pot üst kenarda, mil yukarı
    pot_y=35.0, pot_delik=7.5, pot_ofs=6.9,            # mil ekseni kart bileşen yüzünden 6,9 mm önde
    xh_ust_bosluk=3.3, xh_delik=(19.0, 17.5),           # kart üst kenarı-tavan; delik ±x, ±z (kart merkezine göre)
    kolon_d=7.0, dugme_d=32.0, dugme_h=10.0, mil_gir=8.0, kolon_w=6.5, kolon_vida=2.2, simge_der=0.8,
    isim="",  # boş = yazı yok (kullanıcı isim düşünüyor)
    isim_font="arialbd.ttf", isim_boy=9.0, isim_x=62.0, bt_boy=12.0, bt_kalin=1.3,
    bilgi=("STEREO", "2 × 3 W"), bilgi_boy=6.0, bilgi_ara=7.2,  # TAHMIN
    yay_r=19.0, yay_w=(0.8, 4.5),   # düğme çevresi ses seviyesi kaması (iç yarıçap, uç genişlikleri)
    # arka kapak
    kapak_boss=8.0, kapak_ofs=4.5, kose_ofs=4.5, ust_vida_x=40.0, insert_d=4.0, insert_l=6.0, boss_l=15.0, boss_r=2.0,
    pil_y=46.0, pil_x=-5.0,
    usb_x=82.0, usb_z=22.0, usb_delik=12.2,
    sw_x=55.0, sw_z=22.0, sw_w=8.8, sw_h=13.2,
)
p = P
W, D, H, t, R = p["W"], p["D"], p["H"], p["t"], p["R"]
DB = D - t           # gövde derinliği (arka kapak ayrı)
R_DIS = R
ZC = H / 2           # hoparlör merkez yüksekliği
Z_TAVAN = H - t
Y_XH = p["pot_y"] + p["pot_ofs"]       # XH kart bileşen yüzü (dik kart, XZ düzlemi)
Z_XHC = Z_TAVAN - p["xh_ust_bosluk"] - 21.0   # kart merkezi (kart z ±21)


def prizma(w, y0, y1, h, r, x=0.0, z=None):
    """Y boyunca uzanan, Y'ye paralel kenarları yuvarlak kutu."""
    z = ZC if z is None else z
    b = cq.Workplane("XY").box(w, y1 - y0, h)
    if r > 0:
        b = b.edges("|Y").fillet(r)
    return b.translate((x, (y0 + y1) / 2, z))


def kutu(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(
        ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def silY(d, y0, y1, x, z):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def silZ(d, z0, z1, x, y):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def oval_Y(w, h, y0, y1, x):
    return (cq.Workplane("XZ").slot2D(w, h).extrude(-(y1 - y0)).translate((x, y0, ZC)))


def kapak_vidalari():
    """Arka kapak vida eksenleri: 4 köşe + alt orta + üstte XH-A158 kartının iki yanı (7 vida)."""
    k = p["kose_ofs"]
    xk, zb, zu = W / 2 - t - k, t + k, H - t - k
    v = [(sx * xk, z, "kose", sx, yon) for sx in (-1, 1) for z, yon in ((zb, -1), (zu, 1))]
    v.append((0.0, t + p["kapak_ofs"], "orta", 0, -1))                  # alt orta
    v.append((0.0, H - t - p["kapak_ofs"], "orta", 0, 1))               # üst orta (kart y=42'de, arka kenar boş)
    return v


def _kapanis_kesit(sk, R):
    """2B kesite morfolojik kapanış: iç köşeler R yarıçapla kavislenir."""
    f = sk.clean()._faces.Faces()[0]
    w = f.outerWire().offset2D(R, "arc")[0].offset2D(-R, "arc")[0]
    return cq.Face.makeFromWires(w)


def kapak_dikme(x, z, tur, sx, yon):
    """Duvar(lar)a R kavisle bağlanan vida dikmesi; Y boyunca DB-L..DB."""
    rb, R, L = p["kapak_boss"] / 2, p["boss_r"], p["boss_l"]
    zw = t if yon < 0 else H - t                     # taban/tavan iç yüzeyi
    sk = cq.Sketch().push([(x, z)]).circle(rb)
    if tur == "orta":
        sk = (sk.push([(x, (z + zw + yon * 2) / 2)]).rect(2 * rb, abs(z - zw) + 2)
                .push([(x, zw + yon * 1)]).rect(2 * rb + 40, 2))
    else:
        xw = sx * (W / 2 - t)                        # yan duvar iç yüzeyi
        sk = (sk.push([((x + xw + sx * 2) / 2, (z + zw + yon * 2) / 2)]).rect(abs(xw + sx * 2 - x), abs(zw + yon * 2 - z))
                .push([(xw + sx * 1, zw - yon * 9)]).rect(2, 22)       # yan duvar şeridi
                .push([(xw - sx * 9, zw + yon * 1)]).rect(22, 2))      # taban/tavan şeridi
    yuz = _kapanis_kesit(sk, R)
    kat = cq.Solid.extrudeLinear(yuz, cq.Vector(0, 0, L))
    d = cq.Workplane("XY").add(kat).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, DB, 0))
    return d.intersect(prizma(W - .02, DB - L - 1, DB, H - .02, R_DIS))


def ust_yazi():
    """Üst yüze oyulan isim (solda) ve Bluetooth simgesi (sağda)."""
    d, yc = p["simge_der"], p["pot_y"]
    font = "C:/Windows/Fonts/" + p["isim_font"]
    yazi = None
    if p["isim"]:
        yazi = (cq.Workplane("XY").workplane(offset=H - d)
                .center(-p["isim_x"], yc)
                .text(p["isim"], p["isim_boy"], d + .5, kind="bold", fontPath=font,
                      halign="center", valign="center"))
    # Bluetooth (ᛒ) simgesi: tek çizgi yol, kalın kontur
    a, w = p["bt_boy"] / 4, p["bt_kalin"]
    yol = [(-a, -a), (a, a), (0, 2 * a), (0, -2 * a), (a, -a), (-a, a)]
    bx, by = p["isim_x"], yc
    bt = None
    for (x1, y1), (x2, y2) in zip(yol, yol[1:]):
        L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        seg = (cq.Workplane("XY").box(L, w, d + .5, centered=(True, True, False))
               .rotate((0, 0, 0), (0, 0, 1), ang)
               .translate((bx + (x1 + x2) / 2, by + (y1 + y2) / 2, H - d)))
        bt = seg if bt is None else bt.union(seg)
    for x, y in yol[1:-1]:
        bt = bt.union(silZ(w, H - d, H + .5, bx + x, by + y))
    # BT simgesinin aynası: amfi bilgisi, iki satır, simge boyuyla orantılı
    n = len(p["bilgi"])
    for i, satir in enumerate(p["bilgi"]):
        yy = yc + (n - 1 - 2 * i) * p["bilgi_ara"] / 2         # ilk satır arkada (önden bakınca üstte)
        t_ = (cq.Workplane("XY").workplane(offset=H - d).center(-p["isim_x"], yy)
              .text(satir, p["bilgi_boy"], d + .5, kind="bold", fontPath=font,
                    halign="center", valign="center"))
        bt = bt.union(t_)
    bt = bt.union(ses_yay())
    return bt if yazi is None else yazi.union(bt)


def ses_yay():
    """Düğme çevresinde kavisli ses seviyesi kaması: solda ince, saat yönünde (sağa) kalınlaşır; uçlarda − / +."""
    d, cx, cy = p["simge_der"], 0.0, p["pot_y"]
    r1, w0, w1 = p["yay_r"], p["yay_w"][0], p["yay_w"][1]
    a0, a1, n = math.radians(225), math.radians(-45), 72          # önden-sol → arkadan → önden-sağ (saat yönü)
    ic, dis = [], []
    for i in range(n + 1):
        f = i / n
        a = a0 + (a1 - a0) * f
        w = w0 + (w1 - w0) * f ** 1.3
        ic.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a)))
        dis.append((cx + (r1 + w) * math.cos(a), cy + (r1 + w) * math.sin(a)))
    kama = (cq.Workplane("XY").workplane(offset=H - d)
            .polyline(ic + dis[::-1]).close().extrude(d + .5))
    for a, w in ((a0, w0), (a1, w1)):                              # yuvarlak uçlar
        rm = r1 + w / 2
        kama = kama.union(silZ(w, H - d, H + .5, cx + rm * math.cos(a), cy + rm * math.sin(a)))
    # − (sol uç altında) ve + (sağ uç altında)
    L, k, rm = 4.0, 1.0, r1 + 2.0
    for a, arti in ((math.radians(242), False), (math.radians(-62), True)):
        x, y = cx + (rm + 3) * math.cos(a), cy + (rm + 3) * math.sin(a)
        s = cq.Workplane("XY").box(L, k, d + .5, centered=(True, True, False)).translate((x, y, H - d))
        if arti:
            s = s.union(cq.Workplane("XY").box(k, L, d + .5, centered=(True, True, False)).translate((x, y, H - d)))
        kama = kama.union(s)
    return kama


# ---------------------------------------------------------------- gövde
def govde():
    g = prizma(W, 0, DB, H, R).cut(prizma(W - 2 * t, t, DB + 1, H - 2 * t, R - t))

    for sx in (-1, 1):
        cx = sx * p["hop_x"]
        hw, hh = p["hop_w"] / 2, p["hop_h"] / 2
        y_on = t + p["oturak"]                      # hoparlör ön yüzü
        # oturma bloğu + konum çerçevesi (0,4 mm boşluk)
        g = g.union(kutu(cx - hw - .5, cx + hw + .5, t - .1, y_on, ZC - hh - .5, ZC + hh + .5))
        cer = (kutu(cx - hw - 1.6, cx + hw + 1.6, y_on - .1, y_on + 4, ZC - hh - 1.6, ZC + hh + 1.6)
               .cut(kutu(cx - hw - .4, cx + hw + .4, 0, 40, ZC - hh - .4, ZC + hh + .4)))
        g = g.union(cer)
        # arka açıklık: iki sürücüyü kapsayan, pimlerin arasında kalan yuvarlak dikdörtgen
        aw, ah = p["acik_w"], p["acik_h"]
        g = g.cut(kutu(cx - aw / 2, cx + aw / 2, t - .05, y_on + .1, ZC - ah / 2, ZC + ah / 2).edges("|Y").fillet(8))
        # ön yüz: ızgara alanı (gömme yok, düz)
        iw, ih = p["izg_w"], p["izg_h"]
        if p["izg_gom"] > 0:      # 0 = ön yüz dümdüz (baskıda destek oluşmasın)
            g = g.cut(kutu(cx - iw / 2, cx + iw / 2, -.1, p["izg_gom"], ZC - ih / 2, ZC + ih / 2).edges("|Y").fillet(p["izg_r"]))
        # delikler: altıgen dizilim, panelin 2 mm içinde, yuvarlak köşeler dahil
        pit, kd = p["izgara_p"], p["izgara_d"] / 2 + 1.6
        rx, rz, rk = iw / 2 - kd, ih / 2 - kd, max(p["izg_r"] - kd, .1)
        pts = []
        nz = int(rz * 2 / (pit * .866))
        for j in range(nz + 1):
            z = -nz * pit * .866 / 2 + j * pit * .866
            off = pit / 2 if j % 2 else 0
            nx = int((rx * 2) / pit) + 2
            for i in range(-nx, nx + 1):
                x = i * pit + off
                ex, ez = max(abs(x) - (rx - rk), 0), max(abs(z) - (rz - rk), 0)
                if abs(x) <= rx and abs(z) <= rz and ex * ex + ez * ez <= rk * rk:
                    pts.append((cx + x, ZC + z))
        delikler = (cq.Workplane("XZ").pushPoints(pts)
                    .circle(p["izgara_d"] / 2).extrude(-(t + .3)).translate((0, -.15, 0)))
        g = g.cut(delikler)
        # köşe hizalama pimleri + M3 kılavuz deliği
        dx_, dz_ = p["hop_delik"][0] / 2, p["hop_delik"][1] / 2
        for ex in (-1, 1):
            for ez in (-1, 1):
                x, z = cx + ex * dx_, ZC + ez * dz_
                g = g.union(silY(p["pim_d"], y_on - .1, y_on + p["pim_h"], x, z).faces(">Y").chamfer(.6))
                g = g.cut(silY(2.5, 1.0, y_on + p["pim_h"] + .1, x, z))

    # XH-A158 dik montaj: tavandan sarkan iki kolon, kart arkadan 4 vidayla
    for dx in (-1, 1):
        x = dx * p["xh_delik"][0]
        z_alt = Z_XHC + p["xh_delik"][1] - 4.0          # kısa askı: sadece üst delik (alt vida yok)
        zh = Z_XHC + p["xh_delik"][1]                     # üst delik yüksekliği
        y0, y1 = Y_XH - p["kolon_d"], Y_XH - 2.0
        # askı: deliğin çevresinde yarım daire uçlu dil (köşesiz)
        kol = (silY(p["kolon_w"], y0, y1, x, zh)
               .union(kutu(x - p["kolon_w"] / 2, x + p["kolon_w"] / 2, y0, y1, zh, Z_TAVAN + .1)))
        try:
            kol = kol.faces("<Y").edges().fillet(1.0)
        except Exception:
            pass
        # tavana geçiş: 3 mm genişleyen pahlı taban (45° destek)
        kok = kutu(x - p["kolon_w"] / 2 - 3, x + p["kolon_w"] / 2 + 3, Y_XH - p["kolon_d"] - 3, Y_XH - 2.0,
                   Z_TAVAN - 3, Z_TAVAN + .1).edges("<Z").chamfer(2.9)
        g = g.union(kol).union(kok)
        g = g.union(silY(5.5, Y_XH - 2.1, Y_XH, x, Z_XHC + p["xh_delik"][1]))   # delik çevresi temas pulu
        g = g.cut(silY(p["kolon_vida"], Y_XH - p["kolon_d"] + 1, Y_XH + .1, x, Z_XHC + p["xh_delik"][1]))
    # pot mili deliği
    g = g.cut(silZ(p["pot_delik"], Z_TAVAN - 4, H + 1, 0, p["pot_y"]))
    g = g.cut(ust_yazi())                                                    # isim + Bluetooth

    # arka kapak dikmeleri: 4 köşe + alt orta, R kavisli
    for x, z, tur, sx, yon in kapak_vidalari():
        g = g.union(kapak_dikme(x, z, tur, sx, yon))
        g = g.cut(silY(p["insert_d"], DB - p["insert_l"], DB + .1, x, z))      # sıcak gömme somun
        g = g.cut(silY(3.2, DB - p["insert_l"] - 4, DB, x, z))               # vida ucu boşluğu

    # taban: pil tutucu rayları, modül çitleri
    for dy in (-7, 7):
        g = g.union(kutu(-95 + p["pil_x"], -21 + p["pil_x"], p["pil_y"] + dy - 1, p["pil_y"] + dy + 1, t - .1, t + 4))
    # pil tutucunun uç köşesi için iç köşe kavisinde cep
    g = g.cut(kutu(-58 + p["pil_x"] - 40.6, -58 + p["pil_x"] - 36, p["pil_y"] - 11, p["pil_y"] + 11, t - .01, t + 2))
    for (x0, x1, y0, y1) in ((8, 55.5, 34, 50.5), (62, 91.3, 34, 51.4)):
        fr = (kutu(x0 - 2, x1 + 2, y0 - 2, y1 + 2, t - .1, t + 2.5)
              .cut(kutu(x0 - .4, x1 + .4, y0 - .4, y1 + .4, 0, 10))
              .cut(kutu(x0 + 6, x1 - 6, y0 - 5, y1 + 5, 0, 10)))   # kablo boşlukları
        g = g.union(fr)

    # ayak cepleri (Ø10 x 1 lastik ayak)
    for x in (-90, 90):
        for y in (12, DB - 12):
            g = g.cut(silZ(10.5, -.1, 1.0, x, y))
    return g


# ---------------------------------------------------------------- arka kapak
def arka_kapak():
    k = prizma(W, DB, D, H, R)
    # içe giren hizalama dudağı
    iw, ih, ir = W - 2 * t - .6, H - 2 * t - .6, R - t - .3
    dudak = prizma(iw, DB - 3, DB + .1, ih, ir).cut(prizma(iw - 3, DB - 4, DB + 1, ih - 3, ir - 1.5))
    for x, z, tur, sx, yon in kapak_vidalari():
        if tur == "orta":
            z0, z1 = (0, z + 7.5) if yon < 0 else (z - 7.5, H)
            dudak = dudak.cut(kutu(x - 11, x + 11, DB - 5, DB + 1, z0, z1))
        else:
            xa, xb = sorted((x - sx * 9, sx * W))
            za, zb = sorted((z - yon * 9, (H + 5) if yon > 0 else -5))
            dudak = dudak.cut(kutu(xa, xb, DB - 5, DB + 1, za, zb))
    k = k.union(dudak)
    for x, z, *_ in kapak_vidalari():
        k = k.cut(silY(3.4, DB - 1, D + 1, x, z))
        k = k.cut(silY(6.4, D - 1.2, D + 1, x, z))  # vida başı cebi
    k = k.cut(silY(p["usb_delik"], DB - 5, D + 1, p["usb_x"], p["usb_z"]))
    k = k.cut(kutu(p["sw_x"] - p["sw_w"] / 2, p["sw_x"] + p["sw_w"] / 2, DB - 5, D + 1,
                   p["sw_z"] - p["sw_h"] / 2, p["sw_z"] + p["sw_h"] / 2))
    return k


def ses_dugmesi():
    """Basılacak geniş, alçak ses düğmesi: Ø32 x 10, tırtıllı kenar, gösterge çizgisi, Ø6 mil yuvası."""
    d, h, z0, y = p["dugme_d"], p["dugme_h"], H + .6, p["pot_y"]
    k = silZ(d, z0, z0 + h, 0, y)
    k = k.faces(">Z").edges().fillet(2.5).faces("<Z").edges().chamfer(.5)
    for i in range(30):                                   # tırtıl: 30 sığ oluk
        a = math.radians(i * 12)
        k = k.cut(silZ(2.2, z0 + 1.5, z0 + h - 2.0, (d / 2 + .6) * math.cos(a), y + (d / 2 + .6) * math.sin(a)))
    k = k.cut(kutu(-.8, .8, y - d / 2 + 2.5, y - 5, z0 + h - .8, z0 + h + 1))   # gösterge çizgisi (öne bakar)
    k = k.cut(silZ(6.2, z0 - .1, z0 + p["mil_gir"] + .4, 0, y))                     # mil yuvası
    k = k.cut(kutu(-.6, .6, y - 5, y + 5, z0 - .1, z0 + p["mil_gir"] - 1))          # yarık: tırtıllı mile sıkı otursun
    k = k.cut(silZ(20.0, z0 - .1, z0 + 2.0, 0, y).cut(silZ(9.0, z0 - .2, z0 + 2.1, 0, y)))  # altta hafifletme halkası
    return k


def ref(ad):
    return cq.importers.importStep(str(REF / ad))


def hoparlor(cx):
    """Kutu tipi 8 Ω 5 W modül (ref/hoparlor_kutu.stl ölçüleriyle sadeleştirilmiş).
    Ön yüz -Y'ye bakar; lehim ucu ortaya (merkeze) doğru."""
    y0 = t + p["oturak"] + .1
    hw, hh, d = p["hop_w"] / 2, p["hop_h"] / 2, p["hop_d"]
    gov = kutu(cx - hw, cx + hw, y0, y0 + d, ZC - hh, ZC + hh).edges("|Y").fillet(3.6)
    gov = gov.faces(">Y").edges("|X").chamfer(1.9, 3.9)            # arka uzun kenar pahları
    dx_, dz_ = p["hop_delik"][0] / 2, p["hop_delik"][1] / 2
    for ex in (-1, 1):
        for ez in (-1, 1):
            gov = gov.cut(silY(p["hop_delik_d"], y0 - 1, y0 + d + 1, cx + ex * dx_, ZC + ez * dz_))
    zar = None
    for sx2 in (-1, 1):
        ux = cx + sx2 * p["hop_surucu_x"]
        gov = gov.cut(silY(p["hop_acik_d"], y0 - .1, y0 + 3.4, ux, ZC))
        koni = (cq.Workplane("XZ").circle(p["hop_acik_d"] / 2 - .3).workplane(offset=-3.0)
                .circle(5.5).loft().translate((ux, y0 + .5, ZC)))
        kap = silY(10.5, y0 + 1.6, y0 + 3.4, ux, ZC)
        z1 = koni.union(kap)
        zar = z1 if zar is None else zar.union(z1)
        halka = silY(p["hop_surucu_d"], y0, y0 + .4, ux, ZC).cut(silY(p["hop_acik_d"], y0 - 1, y0 + 1, ux, ZC))
        gov = gov.union(halka)
    # lehim ucu (STL: x 49.3..52.3, y −13.5..−10.8, ön yüzden 8.4..9.7 mm geride)
    ic = -1 if cx > 0 else 1
    tx0, tx1 = sorted((cx + ic * (hw - .5), cx + ic * (hw + 2.5)))
    tz = (ZC - 13.5, ZC - 10.8) if cx < 0 else (ZC + 10.8, ZC + 13.5)
    gov = gov.union(kutu(tx0, tx1, y0 + 8.4, y0 + 9.7, *tz))
    return gov, zar


def xh_a158():
    """Kullanıcının çizimi: dik kart + pot + Ø12 düğme. Kart XZ düzleminde, bileşenler -Y (öne)."""
    m = ref("xh_dikey.step")
    kart = m.intersect(kutu(-30, 30, -.01, 1.3, -30, 21.01))                # 1,2 mm kart
    parca = m.cut(kutu(-30, 30, -.01, 1.3, -30, 21.01)).cut(kutu(-30, 30, -30, 30, 22.5, 50))
    def blok(x0, x1, z0, z1, h):                      # kart yüzünden -Y yönünde h yükseklik
        return kutu(x0, x1, -h, 0, z0, z1)
    # ürün resminden (pot yukarı döndürülmüş): soketler alt kenarda, R-OUT solda, 5V ortada, L-OUT sağda
    bil = (blok(-15.5, -5.8, -20.6, -14.6, 7.0)          # R-OUT (beyaz XH)
           .union(blok(-4.2, 2.6, -20.6, -14.6, 7.0))    # 5V (kırmızı)
           .union(blok(7.4, 15.5, -20.6, -14.6, 7.0))    # L-OUT
           .union(silY(6.3, -11.0, 0, -1.3, -6.8))       # 470 µF kondansatör
           .union(blok(-16.0, -12.0, -4.8, 4.8, 1.6))    # PAM8403 (SOP16)
           .union(blok(9.5, 13.5, -4.8, 4.8, 1.6))       # BT entegresi
           .union(blok(-12.5, -9.0, 13.3, 16.3, 3.5))    # tuş ⏮
           .union(blok(10.5, 14.0, 13.3, 16.3, 3.5)))    # tuş ⏭
    parca = parca.union(bil)
    tasi = (0, Y_XH, Z_XHC)
    kart, parca = kart.translate(tasi), parca.translate(tasi)
    mil = silZ(6.0, Z_XHC + 22.5, H + .6 + p["mil_gir"], 0, p["pot_y"])   # 6 mm tırtıllı mil (fazlası kesilir)
    return kart, parca.union(mil)


def yerlestir(obj, rot=None, ofs=(0, 0, 0)):
    if rot:
        obj = obj.rotate((0, 0, 0), rot[0], rot[1])  # rot=(eksen_ucu, derece)
    return obj.translate(ofs)


def referanslar():
    r = {}
    for sx, ad in ((-1, "hoparlor_sol"), (1, "hoparlor_sag")):
        g, z = hoparlor(sx * p["hop_x"])
        r[ad] = g
        r[ad + "_zar"] = z
    kart, parca = xh_a158()
    # 0,1 mm boşluk: görüntüleyicide eş düzlemli yüzey titremesi olmasın (gerçekte de boşluk var)
    r["xh_kart"], r["xh_parca"] = kart.translate((0, .1, 0)), parca
    r["pil_tutucu"] = yerlestir(ref("pil_tutucu.step"), ofs=(-58 + p["pil_x"], p["pil_y"], t + 4.1))
    r["pil_18650"] = yerlestir(ref("pil_18650.step"), ((0, 1, 0), 90), (-90.5 + p["pil_x"], p["pil_y"], t + 4 + 10.5))
    r["tps61088"] = yerlestir(ref("tps61088.step"), ofs=(58.5, 30.5, t + .1))
    r["tp4056"] = yerlestir(ref("tp4056.step"), ((1, 0, 0), 90), (76.1, 45.0, t + 1.9))
    usb = yerlestir(ref("usbc.step"), ofs=(p["usb_x"], D, p["usb_z"]))
    r["usbc"] = usb.intersect(kutu(-200, 200, D - 30, D + 10, -50, 100))
    sw = ref("anahtar.step")
    tus_kutu = cq.Workplane("XY").box(6.1, 10.9, 6, centered=(True, True, False)).translate((0, -.1, -.05))
    sw_tus = sw.intersect(tus_kutu)                       # kırmızı basma kısmı
    sw_cerceve = sw.cut(tus_kutu)                         # siyah çerçeve + gövde
    r["anahtar"] = yerlestir(sw_cerceve, ((1, 0, 0), -90), (p["sw_x"], D, p["sw_z"]))
    r["anahtar_tus"] = yerlestir(sw_tus, ((1, 0, 0), -90), (p["sw_x"], D, p["sw_z"]))
    return r


if __name__ == "__main__":
    import sys
    basilacak = {"govde": govde(), "arka_kapak": arka_kapak(), "ses_dugmesi": ses_dugmesi()}
    for ad, o in basilacak.items():
        cq.exporters.export(o, str(OUT / f"{ad}.stl"), tolerance=0.05, angularTolerance=0.15)
        cq.exporters.export(o, str(OUT / f"{ad}.step"))
        bb = o.val().BoundingBox()
        print(f"{ad:12s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f}  hacim {o.val().Volume()/1000:6.1f} cm3")
    if "--hizli" not in sys.argv:
        for ad, o in referanslar().items():
            cq.exporters.export(o, str(OUT / f"ref_{ad}.stl"), tolerance=0.15, angularTolerance=0.3)
            bb = o.val().BoundingBox()
            try:
                kes = o.intersect(basilacak["govde"]).val().Volume()
            except Exception:
                kes = 0.0
            print(f"cakisma {kes:7.1f} mm3  ref {ad:14s} x {bb.xmin:7.1f}..{bb.xmax:7.1f} y {bb.ymin:6.1f}..{bb.ymax:6.1f} z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
    (OUT / "sahne.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
