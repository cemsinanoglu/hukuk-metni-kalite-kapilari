#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HUKUK DİL ÖLÇER — "Kontrollü Hukuk Türkçesi" için mekanik ölçüm.

Dilekçe, ihtarname ya da görüş metnini okur; uzun cümleyi, eski kelimeyi, zincirleme bağlacı,
edilgen yoğunluğunu ve uzunluk bütçesini işaretler. Ayrıca makale/sosyal metinde yapay zekâ
yazısını ele veren kalıpları sayar. Hukuki doğruluğu ÖLÇMEZ; yalnız dili ölçer.

Ölçtükleri (alıntı içi — tırnak/«» arası — cümle, kelime ve YZ ölçümünün DIŞINDA; kanun ve karar alıntısı
kısaltılmaz. İstisna: 5. maddedeki uzunluk bütçesi metnin tamamını, alıntılar dahil sayar):
  1. Cümle uzunluğu: >25 kelime = uzun; ortalama >18 = uyarı (hedef ortalama 12-16)
  1b. Aynı özneyle (aynı ilk kelime) art arda 3+ cümle = telgraf üslubu uyarısı
  2. Eski kelime: işbu, mezkûr, müstenit, mütevellit, binaen, keza, zira… (ecrimisil gibi kanun terimleri SERBEST)
  3. Zincirleme bağlaç: "olup", "suretiyle", "mahiyetinde olup", "-mek kaydıyla"… cümle içinde
  4. Edilgen yoğunluğu (tahmini): -ılmıştır/-nmiştir/-ılmaktadır sonlu cümle oranı
  5. Uzunluk bütçesi: --tur ara|beyan|mazeret|cevap|dava|istinaf|temyiz → kelime tavanı
  6. YZ kalıbı (Wikipedia "Signs of AI writing" sayfasından esinlenilmiştir,
     https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing): YZ kelime/kalıp yoğunluğu,
     olumsuz paralellik ("sadece X değil, aynı zamanda Y"), uzun tire sıklığı, sohbet kalıbı ("umarım yardımcı olur"),
     satır başı emoji, doldurulmamış yer tutucu ([…], [AD SOYAD]). Amaç dedektör kandırmak değil: metnin
     şablon kokmaması. Yalnız bu ölçüm: --yz (dilekçe dışı metin: makale, tez, sosyal).
Çıkış: 0 = geçti · 1 = SARI (düzeltme önerisi var) · 2 = okunamadı. Dil uyarısı hukuki hata değildir.
Python 3.9+ · yalnız standart kütüphane · ağ erişimi yok.

Kullanım:
  python3 hukuk_dil_olcer.py <taslak.html|.md|.txt|.docx> [--tur ara] [--json]
  python3 hukuk_dil_olcer.py <metin> --yz [--json]     (yalnız YZ kalıbı; makale/tez/sosyal)
  python3 hukuk_dil_olcer.py --test
"""
import html, json, re, sys, zipfile

_TR_MAP = str.maketrans("İIŞĞÜÖÇÂÎÛ", "iışğüöçâîû")


def tr_lower(s):
    return s.translate(_TR_MAP).lower()


BUTCE = {"ara": 500, "beyan": 500, "mazeret": 200, "cevap": 1800, "dava": 2200, "istinaf": 2500, "temyiz": 2500}
ESKI = ["işbu", "mezkur", "mezkûr", "müstenit", "mütevellit", "binaen", "keza", "zira", "mumaileyh", "mevcudiyet",
        "hasıl olmuştur", "zaruret hasıl", "arz ve talep olunur", "tebellüğ", "sair", "ihticaç", "müdellel",
        "yukarıda arz ve izah", "izahı gayri kabil", "mahiyetinde", "itibariyle", "nezdinde"]
ZINCIR = [r"\bolup\b", r"\bsuretiyle\b", r"\bkaydıyla\b", r"\bolmakla birlikte\b", r"\bolduğundan dolayı\b",
          r"\bitibariyle\b", r"\bmahiyetinde olup\b", r"\bolması nedeniyle\b"]
EDILGEN = re.compile(r"(ıl|il|ul|ül|ın|in|un|ün|n)(mış|miş|muş|müş|makta|mekte|acak|ecek)(tır|tir|tur|tür|dır|dir|dur|dür)?\s*$")
ALINTI = re.compile(r"[\"“”«»][^\"“”«»]{3,}?[\"“”«»]", re.S)
KUNYE = re.compile(r"\b(E\.|K\.|Esas|Karar|m\.|md\.|madde)\s*\d")


# 6. YZ kalıbı — kendi Türkçe listemiz; kategoriler Wikipedia "Signs of AI writing" sayfasından esinlenilmiştir.
# Tek tek kelime suç değildir; YOĞUNLUK ölçülür. Kanun/karar alıntısı ölçüm dışıdır (ALINTI).
YZ_SOZ = ["kritik öneme sahip", "kritik bir öneme", "hayati öneme sahip", "hayati bir öneme", "büyük önem taşı", "önemli bir rol oyna",
          "kilit rol", "altını çiz", "altı çizil", "ışık tut", "kapı arala", "köprü kur", "yol haritası", "derinlemesine",
          "çok boyutlu", "çok yönlü", "bütüncül", "kapsamlı bir şekilde", "dinamik bir", "zengin bir doku", "yolculuğ",
          "paradigma", "ekosistem", "sinerji", "göz ardı edilmemeli", "unutulmamalıdır ki", "unutmamak gerekir ki",
          "şunu belirtmek gerekir", "belirtmek gerekir ki", "dikkat çekmek gerekir", "tanıklık ed", "bir kanıtıdır",
          "önemli bir yere sahip", "eşsiz bir", "benzersiz bir", "son derece önemli", "oldukça önemli", "göz önünde bulundurulduğunda",
          "sonuç olarak,", "özetle,", "kısacası,", "nihayetinde", "değerli bir katkı", "güçlü bir araç", "yeni bir boyut",
          "ön plana çık", "öne çıkmaktadır", "dikkat çekici bir", "merkezi bir rol", "temel taşı"]
YZ_SOHBET = ["umarım yardımcı olur", "umarım bu yardımcı", "harika bir soru", "harika soru", "elbette!", "kesinlikle!",
             "başka bir konuda yardım", "yardımcı olabileceğim başka", "işte size", "aşağıda bulabilirsiniz",
             "bilgi kesim tarihim", "bir yapay zeka olarak", "bir dil modeli olarak"]
YZ_PARALEL = re.compile(r"\b(sadece|yalnızca|salt)\b[^.!?\n]{1,80}?\bdeğil\b[,;]?\s+(aynı zamanda|ayrıca|bilakis|bir de)\b"
                        r"|\b\w+\s+değil,\s+(bir\s+)?\w+(dır|dir|dur|dür|tır|tir|tur|tür)\b")
# Yer tutucu: en az 3 BÜYÜK harf ([AD SOYAD], [KÖŞELİ], [SEÇENEK-T]) ya da "doldur/ekle/buraya" içeren köşeli parantez.
# Dipnot numarası [58] ve alıntı kısaltması [...] / […] yer tutucu DEĞİLDİR.
YZ_YERTUTUCU = re.compile(r"\[(?:(?=[^\]\n]*[A-ZÇĞİÖŞÜ]{3})[A-ZÇĞİÖŞÜ0-9 /._-]{3,40}|[^\]\n]{0,40}(?:buraya|ekle|doldur|girin|yazın)[^\]\n]{0,40})\]")
YZ_EMOJI = re.compile(r"^\s*[\U0001F300-\U0001FAFF☀-➿]", re.M)


def yz_kalip(t):
    """YZ kalıbı ölçümü. Dönüş: sözlük (+ 'sari' listesi). Eşikler: 1000 kelimede ≥4 YZ sözü · ≥2 olumsuz paralellik ·
    ≥5 ve 1000 kelimede ≥8 uzun tire · herhangi bir sohbet kalıbı / doldurulmamış yer tutucu · ≥2 satır başı emoji."""
    # .md taslak başlık/not satırları (#, >) ve ayırıcılar ölçüm dışı — metnin kendisi ölçülür.
    ham = ALINTI.sub(" ", "\n".join(x for x in t.splitlines() if not x.lstrip().startswith(("#", ">", "---", "|"))))
    lg = tr_lower(ham)
    kel = max(1, len(re.findall(r"\w+", ham)))
    soz = {}
    for k in YZ_SOZ:
        n = lg.count(k)
        if n:
            soz[k] = n
    sohbet = sorted({k for k in YZ_SOHBET if k in lg})
    paralel = [m.group(0)[:90] for m in YZ_PARALEL.finditer(lg)]
    tire = ham.count("—") + len(re.findall(r"\s–\s", ham))
    yer = sorted(set(YZ_YERTUTUCU.findall(ham)))
    emoji = len(YZ_EMOJI.findall(ham))
    soz_top = sum(soz.values())
    r = {"yz_kelime": kel, "yz_soz": soz, "yz_soz_1000": round(1000.0 * soz_top / kel, 1), "yz_paralel": paralel,
         "yz_tire": tire, "yz_sohbet": sohbet, "yz_yertutucu": yer, "yz_emoji": emoji}
    sari = []
    if soz_top and 1000.0 * soz_top / kel >= 4:
        sari.append("YZ sözü yoğun (%d, 1000 kelimede %.1f): %s — düz söyle" % (soz_top, r["yz_soz_1000"], ", ".join(sorted(soz, key=lambda x: -soz[x])[:6])))
    if len(paralel) >= 2:
        sari.append("olumsuz paralellik %d kez (\"X değil, Y\" / \"sadece… değil, aynı zamanda…\") — doğrudan söyle" % len(paralel))
    if tire >= 5 and 1000.0 * tire / kel >= 8:
        sari.append("uzun tire %d kez — virgül/nokta ile böl" % tire)
    if sohbet:
        sari.append("sohbet kalıbı kalmış: " + ", ".join(sohbet))
    if yer:
        sari.append("doldurulmamış yer tutucu: " + ", ".join(yer[:5]))
    if emoji >= 2:
        sari.append("satır başında emoji %d kez" % emoji)
    r["sari"] = sari
    return r


def metin_oku(yol):
    if yol.endswith(".docx"):
        with zipfile.ZipFile(yol) as z:
            x = z.read("word/document.xml").decode("utf-8")
        x = re.sub(r"</w:p>", "\n", x)
        return html.unescape(re.sub(r"<[^>]+>", "", x))
    with open(yol, encoding="utf-8") as f:
        t = f.read()
    if yol.endswith((".html", ".htm")):
        t = re.sub(r"<(br|/p|/tr|/li|/h\d)[^>]*>", "\n", t, flags=re.I)
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return t


def govde_ayikla(t):
    """Başlık/taraf bloğu ve imza/ekler dışında kalan gövdeyi döndürür (kaba ama yeterli)."""
    satirlar = [s.strip() for s in t.splitlines() if s.strip()]
    bas = 0
    for i, s in enumerate(satirlar):
        if tr_lower(s).startswith(("açıklamalar", "açıklama", "olaylar", "izahat")):
            bas = i + 1
            break
    gov = []
    for s in satirlar[bas:]:
        ls = tr_lower(s)
        if ls.startswith(("ekler", "ek liste", "deliller:", "hukuki deliller", "hukuki sebepler", "netice", "sonuç ve istem", "sonuç ve talep")):
            break
        gov.append(s)
    return "\n".join(gov) if gov else "\n".join(satirlar)


def cumleler(t):
    t = ALINTI.sub(" ALINTI ", t)
    t = re.sub(r"\b(m|md|E|K|T|vb|vs|Av|Dr|No|s|bkz|Yrd|Doç|Prof)\.", lambda m: m.group(0).replace(".", "·"), t)
    t = re.sub(r"(\d)\.(\d)", r"\1·\2", t)
    parca = re.split(r"(?<=[.!?;:])\s+|\n+", t)
    return [p.strip() for p in parca if len(p.split()) >= 3]


def olc(t, tur=None):
    gov = govde_ayikla(t)
    cs = cumleler(gov)
    say = [len(c.split()) for c in cs]
    ort = round(sum(say) / len(say), 1) if say else 0
    uzun = [(n, c) for n, c in zip(say, cs) if n > 25 and not KUNYE.search(c)]
    ilk = [tr_lower(c.split()[0]).strip(".,:;") for c in cs]
    tekrar = sorted({ilk[i] for i in range(2, len(ilk)) if ilk[i] == ilk[i - 1] == ilk[i - 2] and len(ilk[i]) > 2 and not ilk[i][:1].isdigit()})
    lg = tr_lower(ALINTI.sub(" ", gov))
    eski = sorted({e for e in ESKI if re.search(r"(?<!\w)" + re.escape(e) + r"(?!\w)", lg)})
    zincir = sorted({re.sub(r"\\b", "", z) for z in ZINCIR if re.search(z, lg)})
    ed = [c for c in cs if EDILGEN.search(tr_lower(c.rstrip(".!?;: ")))]
    edo = round(100.0 * len(ed) / len(cs)) if cs else 0
    toplam = len(re.findall(r"\w+", t))
    sonuc = {"kelime_toplam": toplam, "govde_kelime": sum(say), "cumle": len(cs), "ort_kelime": ort,
             "uzun_cumle": len(uzun), "uzun_ornek": [c[:160] + ("…" if len(c) > 160 else "") + " (%d)" % n for n, c in sorted(uzun, reverse=True)[:5]],
             "eski_kelime": eski, "ozne_tekrar": tekrar, "zincir_baglac": zincir, "edilgen_yuzde": edo}
    sari = []
    if uzun:
        sari.append("%d cümle 25 kelimeyi aşıyor — böl (bir cümlede bir fikir)" % len(uzun))
    if ort > 18:
        sari.append("ortalama %.1f kelime (hedef 12-16)" % ort)
    if 0 < ort < 10 and len(cs) >= 6:
        sari.append("ortalama %.1f kelime — çok kesik (telgraf üslubu); ilgili cümleleri bağla (hedef 12-16)" % ort)
    if tekrar:
        sari.append("aynı özneyle art arda 3+ cümle (%s) — en çok iki, sonra bağla" % ", ".join(tekrar))
    if eski:
        sari.append("eski kelime: " + ", ".join(eski))
    if zincir:
        sari.append("zincirleme bağlaç: " + ", ".join(zincir))
    if edo > 40:
        sari.append("edilgen cümle oranı %%%d — eylemi yapanı söyle (etken çatı)" % edo)
    if tur and tur in BUTCE and toplam > BUTCE[tur]:
        sari.append("uzunluk %d kelime > %s bütçesi %d — tek işi ne? fazlasını çıkar" % (toplam, tur, BUTCE[tur]))
    yz = yz_kalip(t)
    sonuc.update({k: v for k, v in yz.items() if k != "sari"})
    sari += yz["sari"]
    sonuc["sari"] = sari
    sonuc["hukum"] = "GEÇTİ" if not sari else "SARI"
    return sonuc


def test():
    t = ('<p class="orta">X MAHKEMESİNE</p><p>AÇIKLAMALAR</p><p>1. Davalı kira bedelini ödemedi. Bu nedenle dava açtık.</p>'
         '<p>2. İşbu davada müvekkil tarafından ödeme yapılmış olup davalıya bildirilmiş olmakla birlikte cevap verilmemiş ve konu taraflar arasında aylarca bir türlü çözülememiş, bu nedenle de mahkemeye başvurulması zorunlu hale gelmiştir.</p>'
         '<p>3. Mahkeme "bu çok uzun bir alıntı cümlesidir ve ölçüme girmemelidir çünkü kanun metni kısaltılmaz ve aynen aktarılır her zaman" demiştir.</p>'
         '<p>EKLER: EK-1</p>')
    r = olc(re.sub(r"<(br|/p)[^>]*>", "\n", t).replace("<p>", "").replace('<p class="orta">', ""), "ara")
    ok = [r["uzun_cumle"] == 1, "işbu" in r["eski_kelime"], "olup" in r["zincir_baglac"], r["hukum"] == "SARI",
          tr_lower("İŞBU") == "işbu", olc("AÇIKLAMALAR\nDavacı ödedi. Davalı reddetti. Mahkeme dinledi.")["hukum"] == "GEÇTİ"]
    ok += [olc("AÇIKLAMALAR\nDavalı kirayı ödemedi. Davalı evden kaçtı. Davalı ihtara sustu.")["ozne_tekrar"] == ["davalı"]]
    y = yz_kalip("Bu düzenleme sadece hukuki değil, aynı zamanda toplumsal bir dönüşümün kapısını aralar. Kritik öneme sahip bu adım, "
                 "bütüncül bir yaklaşımın altını çizer — ekosistemin temel taşıdır. Bu bir son değil, bir başlangıçtır. Umarım yardımcı olur! [AD SOYAD]")
    ok += [len(y["yz_paralel"]) == 2, "umarım yardımcı olur" in y["yz_sohbet"], y["yz_yertutucu"] == ["[AD SOYAD]"], len(y["sari"]) >= 4,
           yz_kalip("Davalı kirayı ödemedi. İhtarname 12.03.2026'da tebliğ edildi. Süre doldu, ödeme yapılmadı.")["sari"] == [],
           yz_kalip('Kanun "sadece kiracı değil, aynı zamanda kefil de sorumludur" der.')["yz_paralel"] == []]
    print("öz test: %d/%d" % (sum(ok), len(ok)))
    return 0 if all(ok) else 2


def main():
    a = sys.argv[1:]
    if "--test" in a:
        sys.exit(test())
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if a else 2)
    tur = a[a.index("--tur") + 1] if "--tur" in a else None
    if "--yz" in a:
        try:
            r = yz_kalip(metin_oku(a[0]))
        except Exception as e:
            print("OKUNAMADI: %s" % e)
            sys.exit(2)
        if "--json" in a:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        else:
            print("YZ KALIBI · %s · %d kelime · YZ sözü %d (1000'de %.1f) · paralellik %d · uzun tire %d · emoji %d" % (
                a[0].split("/")[-1], r["yz_kelime"], sum(r["yz_soz"].values()), r["yz_soz_1000"], len(r["yz_paralel"]), r["yz_tire"], r["yz_emoji"]))
            for p_ in r["yz_paralel"][:5]:
                print("  ↳ " + p_)
            print("HÜKÜM: " + ("GEÇTİ" if not r["sari"] else "SARI — " + " · ".join(r["sari"])))
        sys.exit(0 if not r["sari"] else 1)
    try:
        r = olc(metin_oku(a[0]), tur)
    except Exception as e:
        print("OKUNAMADI: %s" % e)
        sys.exit(2)
    if "--json" in a:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("DİL ÖLÇER · %s · tür=%s" % (a[0].split("/")[-1], tur or "-"))
        print("kelime %d (gövde %d) · cümle %d · ort %.1f · uzun %d · edilgen %%%d" % (
            r["kelime_toplam"], r["govde_kelime"], r["cumle"], r["ort_kelime"], r["uzun_cumle"], r["edilgen_yuzde"]))
        for s in r["uzun_ornek"]:
            print("  ↳ " + s)
        print("HÜKÜM: " + r["hukum"] + ("" if not r["sari"] else " — " + " · ".join(r["sari"])))
    sys.exit(0 if r["hukum"] == "GEÇTİ" else 1)


if __name__ == "__main__":
    main()
