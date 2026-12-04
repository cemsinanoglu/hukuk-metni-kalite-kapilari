#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KESİN İFADE KAPISI — ölçülmeden yazılmış kesin cümleyi göndermeden önce yakalar.

Dışarı giden metinde olgu ya da sonuç iddia eden kesin bir ifade varsa ("dosyada yok", "kesinleşti",
"bitti", "yeterli", "3 kat", "süre doldu") bunu listeler. Amaç engellemek değil: gönderen kişinin bu
cümlenin dayanağını (dosya yolu, evrak no, ölçüm) bir kez daha görmesi. Bir e-posta, mesaj ya da
yapay zekâ çıktısı gönderilmeden önce çağrılan bir kapı olarak kullanılabilir.

  import kesin_ifade; kesin_ifade.tara(metin) → [(tür, bağlam)]
  python3 kesin_ifade.py --test
  python3 kesin_ifade.py --dosya <metin.txt>      (çıkış 0 bulgu yok · 1 bulgu var · 2 okunamadı/kullanım)

Python 3.9+ · yalnız standart kütüphane · ağ erişimi yok.
"""
import re, sys

KALIPLAR = [
    (r"(dosyada|evrak\w*|karar\w*|süre\w*|tebligat\w*|kayıt\w*|belge\w*|cevab\w*)(\s+\S+){0,3}?\s+(hiç\s+)?(yok|bulunmuyor|bulunmamaktadır|gelmedi|inmedi)\b", "yokluk iddiası"),
    (r"\bkesinleş(ti|miş|miştir)\b", "kesinleşme iddiası"),
    (r"\b(bitti|bitmiştir|tamamlandı|tamamlanmıştır)\b", "tamamlanma iddiası"),
    (r"\b(yeterli(dir)?|yeter)\b", "yeterlilik iddiası"),
    (r"\b(kesinlikle|asla|garanti(li|dir)?|mutlaka\s+kazan)", "mutlak ifade"),
    (r"\b\d+([.,]\d+)?\s*(ila\s*\d+\s*)?kat(ı|ına|ına)?\b", "oran iddiası"),
    (r"\bsüre\w*\s+(geçti|doldu|kaçtı)\b", "süre iddiası"),
]


def tara(metin):
    t = str(metin or "")
    bul = []
    for k, ad in KALIPLAR:
        for m in re.finditer(k, t, re.I):
            bas = max(0, m.start() - 40)
            bul.append((ad, t[bas:m.end() + 40].replace("\n", " ")))
    return bul


def test():
    v = [
        ("Dosyada banka cevabı yok, maaş ödenmiyor.", True),
        ("Karar 08.10.2026'da kesinleşti.", True),
        ("Kira bedelleri üç yılda 3 kat arttı.", True),
        ("Merhaba canım, nasılsın? Akşam görüşelim 🌸", False),
        ("Acele yok, bulabildiğin kadarını toparla.", False),
        ("Bu iş için 200 sorgu yeterli.", True),
    ]
    ok = 0
    for metin, beklenen in v:
        r = bool(tara(metin)); ok += (r == beklenen)
        print(("✓ " if r == beklenen else "✗ ") + metin[:50], "→", tara(metin)[:1])
    print("öz test: %d/%d" % (ok, len(v)))
    return 0 if ok == len(v) else 1


def main():
    a = sys.argv[1:]
    if "--test" in a:
        return test()
    if "--dosya" in a and len(a) > a.index("--dosya") + 1:
        try:
            with open(a[a.index("--dosya") + 1], encoding="utf-8") as f:
                bul = tara(f.read())
        except (OSError, UnicodeDecodeError) as e:
            print("OKUNAMADI: %s" % e)
            return 2
        for x in bul:
            print(" · ".join(x))
        return 1 if bul else 0
    print(__doc__)
    return 0 if a and a[0] in ("-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main())
