#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GÜVENLİ DÜZELT — metin düzeltme planını yazmadan ÖNCE sınayan bul-değiştir aracı.

Bir taslağa (dilekçe, rapor, makale) bir yapay zekâ ya da betik ile toplu düzeltme uygulanırken iki
hata sık görülür:
  YARIM DÜZELTME — aynı ifade metinde iki yerde geçer; betik yalnız ilkini değiştirir, ikincisi kalır,
      metin kendi içinde çelişir ama düzeltme "yapıldı" sayılır.
  KIRPIK KALIP — eşleşme kalıbı bir çıktıdan kesik alınır; betik "6/6 uygulandı" der ama cümle bozulur:
      "…anlamına gelirinden hesaplanan…".

NE YAPAR (yazmadan ÖNCE, her kalem için)
  (i)   eşleşme sayısını basar: 0 → ⛔ · >1 → DURUR, hepsini ¶ numarasıyla gösterir (kalem "hepsi": true ya da
        "n": k demedikçe yazmaz)
  (ii)  kalıbın CÜMLE SINIRINDA bittiğini doğrular (. ; : ! ? " ) … ya da paragraf sonu); değilse KIRPIK sayar ve
        YAZMAZ — bilerek kırpık ise kalemde "kirpik_onay": true
  (iii) yazımdan sonra değişen paragraflarda BOZUK BİRLEŞME tarar: art arda aynı kelime · eski paragrafta da
        `yeni` metninde de olmayan "türemiş" kelime (ek ortasından kesilme) · çift boşluk / " ." gibi noktalama
  (iv)  KAVRAMSAL EŞ kontrol listesi: kalıbın ayırt edici kelimelerini taşıyan öteki paragrafları listeler —
        "aynı iddia başka cümlede de duruyor mu?" sorusunu yanıtlamak için liste verir
  planlanan/uygulanan sayımı korunur; TEK kalem bile eşleşmez/kırpık/çoklu ise ÇIKTI DOSYASI YAZILMAZ.
  Bozuk birleşme taraması değişen paragrafın tamamına bakar; paragrafta önceden duran bir biçim (örn. "..." ya da
  "iPhone") da uyarı verebilir. Gözle bakıp doğru bulduysan kalemde "birlesme_onay": true ver.
  --rapor verilirse rapor dosyası her durumda (engelde ve kuru koşuda da) yazılır; --cikti, --girdi ile aynı olamaz.

KULLANIM
  python3 guvenli_duzelt.py --girdi v1.md --cikti v2.md --plan plan.json [--kuru] [--rapor rapor.md]
  plan.json: [{"kod":"K1","eski":"…","yeni":"…"}, {"kod":"S1b","eski":"…","yeni":"…","hepsi":true},
              {"kod":"K2","eski":"…","yeni":"…","n":2}, {"kod":"K3","eski":"…","yeni":"…","kirpik_onay":true}]
  python3 guvenli_duzelt.py --oz-test
Çıkış: 0 yazıldı (--kuru: engel yok, yazılmadı) · 1 yazılmadı (engel var) · 2 kullanım hatası (eksik argüman,
--girdi = --cikti). Argümansız ya da -h: bu yardım, çıkış 0. Python 3.9+ · yalnız standart kütüphane.
"""
import json, re, sys, tempfile
from pathlib import Path

_TR_MAP = str.maketrans("İIŞĞÜÖÇ", "iışğüöç")
def tr_lower(s): return s.translate(_TR_MAP).lower()
SINIR = '.;:!?"”»)…'
KELIME = re.compile(r"[\wçğıöşüâîû]+", re.IGNORECASE)


def paragraflar(metin):
    return [p for p in metin.split("\n")]


def paragraf_no(metin, konum):
    """0-tabanlı karakter konumu → 1-tabanlı ¶ no (boş olmayan satır sayımı)."""
    return sum(1 for l in metin[:konum].split("\n")[:-1] if l.strip()) + 1


def eslesmeler(metin, eski):
    out = []; i = metin.find(eski)
    while i != -1:
        out.append(i); i = metin.find(eski, i + 1)
    return out


def sinir_uygun(metin, bas, eski):
    """Kalıp cümle/paragraf sınırında bitiyor mu? Son karakter SINIR'da ya da hemen ardından satır sonu / dosya sonu."""
    son = eski.rstrip()[-1:] if eski.strip() else ""
    sonraki = metin[bas + len(eski):bas + len(eski) + 1]
    if son in SINIR: return True
    if sonraki in ("", "\n"): return True
    return False


def bozuk_birlesme(eski_p, yeni_p, yeni_metinler):
    """Değişen paragrafta: art arda aynı kelime · türemiş kelime (ne eski ¶'da ne yeni metinlerde) · noktalama kusuru."""
    sorun = []
    for m in re.finditer(r"\b([\wçğıöşü]{3,})\s+\1\b", yeni_p, re.IGNORECASE):
        sorun.append("art arda aynı kelime: '%s'" % m.group(0))
    izinli = set(tr_lower(w) for w in KELIME.findall(eski_p)) | set(tr_lower(w) for y in yeni_metinler for w in KELIME.findall(y))
    turemis = [w for w in KELIME.findall(yeni_p) if tr_lower(w) not in izinli and len(w) >= 4]
    for w in sorted(set(turemis)):
        sorun.append("türemiş kelime (eski ¶'da da yeni metinde de yok, ek ortasından kesilme?): '%s'" % w)
    for m in re.finditer(r"  +|\s[.,;:](?=\s)|[.,;:]{2,}(?!\.)|\b[a-zçğıöşü]+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+", yeni_p):
        if re.match(r"\s[.,;:]", m.group(0)) or "  " in m.group(0) or re.match(r"[.,;:]{2,}", m.group(0)):
            sorun.append("noktalama/boşluk kusuru: '%s'" % m.group(0).replace("\n", "⏎"))
        else:
            sorun.append("kelime ortasında büyük harf (yapışma?): '%s'" % m.group(0))
    return sorun


def kavramsal_esler(metin, eski, atla_konumlar, en_az=3):
    """Kalıbın ayırt edici kelimelerinden (≥6 harf) en az `en_az` tanesini taşıyan öteki ¶'lar."""
    anahtar = [tr_lower(w) for w in KELIME.findall(eski) if len(w) >= 6]
    anahtar = list(dict.fromkeys(anahtar))
    if len(anahtar) < en_az: return []
    out = []
    konum = 0
    for i, p in enumerate(metin.split("\n")):
        if p.strip():
            pn = tr_lower(p)
            if not any(konum <= k < konum + len(p) + 1 for k in atla_konumlar):
                ortak = [w for w in anahtar if w in pn]
                if len(ortak) >= en_az and len(ortak) >= len(anahtar) * 0.5:
                    out.append((sum(1 for l in metin[:konum].split("\n")[:-1] if l.strip()) + 1, p[:110], ortak))
        konum += len(p) + 1
    return out


def uygula(metin, plan, kirpik_onay_kodlar=(), hepsi_kodlar=()):
    """→ (yeni_metin_veya_None, rapor_satirlari, engel_sayisi, uygulanan_kodlar)"""
    rapor, engel, uygulanan = [], 0, []
    yeni_metin = metin
    degisen = []          # (kod, eski_paragraf, yeni_paragraf)
    yeni_metinler = [k.get("yeni", "") for k in plan]
    for k in plan:
        kod, eski, yeni = k.get("kod", "?"), k.get("eski", ""), k.get("yeni", "")
        if not eski:
            rapor.append("⛔ %s: 'eski' boş" % kod); engel += 1; continue
        es = eslesmeler(yeni_metin, eski)
        if not es:
            rapor.append("⛔ %s: EŞLEŞMEDİ (0) — kalıp metinde yok (daha önce değişti mi? kırpık mı?)" % kod); engel += 1; continue
        hepsi = k.get("hepsi") or kod in hepsi_kodlar
        secili = k.get("n")
        if len(es) > 1 and not hepsi and not secili:
            rapor.append("⛔ %s: %d EŞLEŞME — hangisi? (yarım düzeltme tuzağı) → kalemde \"hepsi\": true ya da \"n\": k" % (kod, len(es)))
            for j, pos in enumerate(es, 1):
                rapor.append("     %d) ¶%d: …%s…" % (j, paragraf_no(yeni_metin, pos), yeni_metin[max(0, pos - 40):pos + len(eski) + 40].replace("\n", "⏎")))
            engel += 1; continue
        if secili and not (1 <= int(secili) <= len(es)):
            rapor.append("⛔ %s: n=%s ama %d eşleşme var" % (kod, secili, len(es))); engel += 1; continue
        hedefler = es if hepsi else [es[int(secili) - 1] if secili else es[0]]
        kirpik = [pos for pos in hedefler if not sinir_uygun(yeni_metin, pos, eski)]
        if kirpik and not (k.get("kirpik_onay") or kod in kirpik_onay_kodlar):
            pos = kirpik[0]
            rapor.append("⛔ %s: KIRPIK KALIP — cümle sınırında bitmiyor: '…%s' ⟶ sonrası: '%s…' → tam cümleyi ver ya da \"kirpik_onay\": true" % (
                kod, eski[-40:], yeni_metin[pos + len(eski):pos + len(eski) + 30].replace("\n", "⏎"))); engel += 1; continue
        # uygula (sondan başa, konumlar kaymasın)
        for pos in sorted(hedefler, reverse=True):
            p_bas = yeni_metin.rfind("\n", 0, pos) + 1; p_son = yeni_metin.find("\n", pos)
            p_son = len(yeni_metin) if p_son == -1 else p_son
            eski_p = yeni_metin[p_bas:p_son]
            yeni_metin = yeni_metin[:pos] + yeni + yeni_metin[pos + len(eski):]
            yeni_p_son = yeni_metin.find("\n", p_bas); yeni_p_son = len(yeni_metin) if yeni_p_son == -1 else yeni_p_son
            degisen.append((kod, eski_p, yeni_metin[p_bas:yeni_p_son]))
        uygulanan.append(kod)
        rapor.append("✅ %s: %d eşleşme%s, ¶%s" % (kod, len(es), " (hepsi değiştirildi)" if hepsi and len(es) > 1 else "", ",".join(str(paragraf_no(metin, p)) for p in hedefler)))
        if kirpik: rapor.append("   ⚠️ kırpık kalıp ONAYLA yazıldı — bozuk birleşme taramasına bak")
        # kavramsal eşler (orijinal metinde, hedef ¶'lar hariç)
        esler = kavramsal_esler(metin, eski, hedefler)
        if esler:
            rapor.append("   🔎 KAVRAMSAL EŞ ADAYI (%d) — aynı iddia burada da duruyor mu?" % len(esler))
            for no, ozet, ortak in esler[:6]:
                rapor.append("      ¶%d [%s]: %s…" % (no, ", ".join(ortak[:4]), ozet))
    # bozuk birleşme
    bozuk = 0
    for kod, ep, yp in degisen:
        for s in bozuk_birlesme(ep, yp, yeni_metinler):
            rapor.append("⚠️ %s BOZUK BİRLEŞME: %s" % (kod, s)); bozuk += 1
    onaylı = all(k.get("birlesme_onay") for k in plan if k.get("kod") in [d[0] for d in degisen]) if bozuk else True
    if bozuk and not onaylı:
        engel += 1
        rapor.append("⛔ %d bozuk birleşme şüphesi — çıktı YAZILMADI; kalıbı/yeni metni düzelt (gerçekten doğruysa kalemde \"birlesme_onay\": true)" % bozuk)
    elif bozuk:
        rapor.append("⚠️ %d bozuk birleşme şüphesi \"birlesme_onay\" ile kabul edildi — çıktıyı gözle kontrol et" % bozuk)
    return (yeni_metin if engel == 0 else None), rapor, engel, uygulanan


def kos(girdi, cikti, plan_yolu, kuru=False, rapor_yolu=None, sessiz=False):
    if sessiz:
        import io as _io, contextlib
        with contextlib.redirect_stdout(_io.StringIO()):
            return kos(girdi, cikti, plan_yolu, kuru, rapor_yolu)
    if Path(girdi).resolve() == Path(cikti).resolve():
        print("⛔ --cikti, --girdi ile aynı dosya olamaz (yedeksiz üzerine yazmayı önler); yeni bir ad ver, örn. v2.md"); return 2
    metin = Path(girdi).read_text(encoding="utf-8")
    plan = json.loads(Path(plan_yolu).read_text(encoding="utf-8"))
    if isinstance(plan, list) and plan and isinstance(plan[0], list):
        plan = [{"kod": p[0], "eski": p[1], "yeni": p[2]} for p in plan]
    yeni, rapor, engel, uygulanan = uygula(metin, plan)
    bas = ["# DÜZELTME RAPORU — %s → %s" % (Path(girdi).name, Path(cikti).name), "PLANLANAN: %d · UYGULANAN: %d · ENGEL: %d" % (len(plan), len(uygulanan), engel), ""]
    print("\n".join(bas + rapor))
    if rapor_yolu: Path(rapor_yolu).write_text("\n".join(bas + rapor) + "\n", encoding="utf-8")
    if yeni is None:
        print("\n❌ ÇIKTI YAZILMADI — %d engel. Hiçbir kalem uygulanmadan yazılmaz (yarım sürüm üretilmez)." % engel); return 1
    if kuru:
        print("\n(kuru koşu) yazılmadı; %d kalem hazır." % len(uygulanan)); return 0
    hedef = Path(cikti)
    gecici = hedef.with_name(hedef.name + ".yaziliyor")
    gecici.write_text(yeni, encoding="utf-8")
    gecici.replace(hedef)  # atomik: yarım yazılmış çıktı kalmaz
    print("\n✅ yazıldı: %s (%d bayt) · %d/%d kalem" % (cikti, len(yeni.encode("utf-8")), len(uygulanan), len(plan))); return 0


def oz_test():
    g = b = 0
    def k(ad, kosul):
        nonlocal g, b
        if kosul: g += 1
        else: b += 1; print("  ✗ " + ad)
    metin = ("# Rapor\n"
             "Ceza gelir üzerinden hesaplanmaktadır; bu ağır bir sonuçtur.\n"
             "Özet: hapis cezası ve brüt hizmet geliri üzerinden idari para cezası anlamına gelir.\n"
             "Rapor notu: anılan mahkeme kararlarının tam metinleri okunmuştur.\n"
             "Sonuç bölümü: anılan mahkeme kararlarının tam metinleri okunmuştur.\n"
             "Kiralama serbesttir.\n")
    # 1) tek eşleşme, cümle sınırı → uygulanır
    y, r, e, u = uygula(metin, [{"kod": "K1", "eski": "Ceza gelir üzerinden hesaplanmaktadır;", "yeni": "Cezanın üst sınırı gelire bağlıdır;"}])
    k("tek eşleşme uygulandı", e == 0 and "Cezanın üst sınırı gelire bağlıdır; bu ağır" in y and u == ["K1"])
    # 2) çift eşleşme → DUR, konumlar listelenir
    y, r, e, u = uygula(metin, [{"kod": "K2", "eski": "anılan mahkeme kararlarının tam metinleri okunmuştur.", "yeni": "…"}])
    k("2 eşleşme → engel, yazılmaz", y is None and e == 1 and any("2 EŞLEŞME" in x for x in r))
    k("eşleşmelerin ¶ numaraları gösterildi (¶4 ve ¶5)", any("¶4:" in x for x in r) and any("¶5:" in x for x in r))
    # 3) "hepsi": true → ikisi de değişir
    y, r, e, u = uygula(metin, [{"kod": "K2", "eski": "anılan mahkeme kararlarının tam metinleri okunmuştur.", "yeni": "anılan kararların on beşi tam metinden, dördü şerhten okunmuştur.", "hepsi": True}])
    k("hepsi → 2 yer değişti, eski kalıp kalmadı", e == 0 and y.count("on beşi tam metinden") == 2 and "tam metinleri okunmuştur" not in y)
    # 4) "n": 2 → yalnız ikinci
    y, r, e, u = uygula(metin, [{"kod": "K2", "eski": "anılan mahkeme kararlarının tam metinleri okunmuştur.", "yeni": "X.", "n": 2}])
    k("n=2 → yalnız ikinci değişti", e == 0 and y.count("tam metinleri okunmuştur") == 1 and "Sonuç bölümü: X." in y)
    # 5) kırpık kalıp → engel
    y, r, e, u = uygula(metin, [{"kod": "S1b", "eski": "hapis cezası ve brüt hizmet geliri üzer", "yeni": "hapis cezası ve üst sınırı gelire bağlı ceza"}])
    k("kırpık kalıp → engel", y is None and any("KIRPIK KALIP" in x for x in r))
    y, r, e, u = uygula(metin, [{"kod": "S1b", "eski": "hapis cezası ve brüt hizmet geliri üzer", "yeni": "hapis cezası ve üst sınırı gelire bağlı ceza", "kirpik_onay": True}])
    k("kirpik_onay ile yazılır ama bozuk birleşme yakalar ('cezainden')", y is None and any("BOZUK BİRLEŞME" in x and "cezainden" in x for x in r))
    # 6) sıfır eşleşme → engel; başka kalem uygulanmış olsa da dosya yazılmaz
    y, r, e, u = uygula(metin, [{"kod": "K1", "eski": "Ceza gelir üzerinden hesaplanmaktadır;", "yeni": "A;"}, {"kod": "K9", "eski": "bu cümle yok.", "yeni": "B."}])
    k("bir kalem eşleşmezse hiçbiri yazılmaz", y is None and u == ["K1"] and e == 1)
    # 7) art arda aynı kelime yakalanır
    y, r, e, u = uygula(metin, [{"kod": "K3", "eski": "Kiralama serbesttir.", "yeni": "Kiralama kiralama sınırlı biçimde serbesttir."}])
    k("art arda aynı kelime → bozuk birleşme", y is None and any("art arda aynı kelime" in x for x in r))
    # 8) kavramsal eş listesi: ¶4 değişince ¶5 aday olarak listelenir
    y, r, e, u = uygula(metin, [{"kod": "K4", "eski": "Rapor notu: anılan mahkeme kararlarının tam metinleri okunmuştur.", "yeni": "Rapor notu: anılan mahkeme kararlarının on beşi tam metinden okunmuştur."}])
    k("kavramsal eş adayı ¶5 listelendi", e == 0 and any("KAVRAMSAL EŞ" in x for x in r) and any(x.strip().startswith("¶5") for x in r))
    # 9) paragraf sonunda biten, noktasız kalıp → sınır uygun
    y, r, e, u = uygula("Başlık satırı\nCümle burada biter\n", [{"kod": "K5", "eski": "Cümle burada biter", "yeni": "Cümle şurada biter"}])
    k("paragraf sonu = sınır", e == 0 and "Cümle şurada biter\n" in y)
    # 10) kos(): dosya yazımı, kuru koşu, rapor dosyası, liste biçimli plan
    d = Path(tempfile.mkdtemp()); (d / "g.md").write_text(metin, encoding="utf-8")
    (d / "p.json").write_text(json.dumps([["K1", "Kiralama serbesttir.", "Kiralama sınırlıdır."]], ensure_ascii=False), encoding="utf-8")
    k("kuru koşu yazmaz", kos(d / "g.md", d / "c.md", d / "p.json", kuru=True, sessiz=True) == 0 and not (d / "c.md").exists())
    k("gerçek koşu yazar + rapor", kos(d / "g.md", d / "c.md", d / "p.json", rapor_yolu=d / "r.md", sessiz=True) == 0 and "Kiralama sınırlıdır." in (d / "c.md").read_text(encoding="utf-8") and "PLANLANAN: 1 · UYGULANAN: 1" in (d / "r.md").read_text(encoding="utf-8"))
    (d / "p2.json").write_text(json.dumps([{"kod": "X", "eski": "yok yok yok.", "yeni": "y."}]), encoding="utf-8")
    k("engelli koşu çıkış 1, dosya yok", kos(d / "g.md", d / "c2.md", d / "p2.json", sessiz=True) == 1 and not (d / "c2.md").exists())
    k("--cikti = --girdi → çıkış 2, girdi değişmez", kos(d / "g.md", d / "g.md", d / "p.json", sessiz=True) == 2 and (d / "g.md").read_text(encoding="utf-8") == metin)
    # 11) birlesme_onay: bozuk birleşme kabul edilince yazılır, rapor "YAZILMADI" demez
    y, r, e, u = uygula(metin, [{"kod": "K3", "eski": "Kiralama serbesttir.", "yeni": "Kiralama kiralama sınırlı biçimde serbesttir.", "birlesme_onay": True}])
    k("birlesme_onay → yazılır, 'YAZILMADI' satırı yok", e == 0 and y is not None and not any("YAZILMADI" in x for x in r) and any("kabul edildi" in x for x in r))
    print("SONUÇ: %d geçti, %d kaldı" % (g, b)); return 0 if b == 0 else 1


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 0
    if "--oz-test" in a: return oz_test()
    def al(b): return a[a.index(b) + 1] if b in a and len(a) > a.index(b) + 1 else None
    if not (al("--girdi") and al("--cikti") and al("--plan")): print(__doc__); return 2
    return kos(al("--girdi"), al("--cikti"), al("--plan"), kuru="--kuru" in a, rapor_yolu=al("--rapor"))


if __name__ == "__main__":
    sys.exit(main())
