[English](README.md) · **Türkçe**

# hukuk-metni-kalite-kapilari

[![Lisans: MIT](https://img.shields.io/badge/Lisans-MIT-blue.svg)](LICENSE)

**Hukuk metni (dilekçe, ihtarname, görüş, makale) dışarı gitmeden önce üç basit kontrol: dil, kesin ifade ve güvenli düzeltme.**

Yazar: Av. Cem Sinanoğlu · Saf Python 3.9+, yalnız standart kütüphane, ağ erişimi yok.

> Bu araçlar **dili ve biçimi** ölçer. Bir metnin hukuken doğru olup olmadığını söylemez; madde, içtihat ve süre kontrolünün yerini tutmaz. Her uyarı bir öneridir, karar metni yazan kişinindir.

## Ne var

| Dosya | Ne yapar |
|---|---|
| `hukuk_dil_olcer.py` | "Kontrollü hukuk Türkçesi" ölçümü: 25 kelimeyi aşan cümle, ortalama cümle uzunluğu, aynı özneyle art arda cümle, eski kelime (işbu, mezkûr…), zincirleme bağlaç (olup, suretiyle…), edilgen oranı, dilekçe türüne göre kelime bütçesi. `--yz` ile makale ya da sosyal metinde yapay zekâ yazısını ele veren kalıpları sayar. Tırnak içindeki alıntılar cümle ve kelime ölçümüne girmez; kelime bütçesi ise metnin tamamını, alıntılar dahil sayar. |
| `kesin_ifade.py` | Göndermeden önce ölçülmemiş kesin cümleyi yakalar: "dosyada yok", "kesinleşti", "bitti", "yeterli", "3 kat", "süre doldu". Bulguyu dayanağıyla birlikte bir kez daha görmenizi sağlar. |
| `guvenli_duzelt.py` | Bir düzeltme planını (eski metin → yeni metin) uygulamadan önce sınar: eşleşme yoksa ya da birden fazlaysa durur, kesik kalıbı yakalar, değişen paragrafta bozuk birleşme ("gelirinden" gibi ek ortasından kesilme) arar, aynı iddianın geçtiği öteki paragrafları listeler. Tek kalem sorunluysa çıktı dosyasını hiç yazmaz (`--rapor` verildiyse rapor yine yazılır). `--cikti`, `--girdi` ile aynı dosya olamaz; yazım atomiktir. |

## Kullanım

```bash
python3 hukuk_dil_olcer.py dilekce.docx --tur ara
python3 hukuk_dil_olcer.py makale.md --yz
python3 kesin_ifade.py --dosya mesaj.txt
python3 guvenli_duzelt.py --girdi v1.md --cikti v2.md --plan plan.json --kuru
```

`plan.json` örneği:

```json
[{"kod": "K1", "eski": "İşbu dilekçe ile talep olunur.", "yeni": "Talep ederiz."},
 {"kod": "K2", "eski": "süre doldu.", "yeni": "süre 12.03'te doldu.", "hepsi": true}]
```

Kalem seçenekleri: `"hepsi": true` (bütün eşleşmeler) · `"n": 2` (yalnız ikinci eşleşme) · `"kirpik_onay": true` (kalıp bilerek cümle ortasında bitiyor) · `"birlesme_onay": true` (bozuk birleşme uyarısına gözle bakıldı, doğru). Bozuk birleşme taraması değişen paragrafın tamamına baktığı için paragrafta önceden duran bir biçim ("..." ya da "iPhone" gibi) de uyarı verebilir; o durumda `birlesme_onay` kullanılır.

Kendi içinden de çağrılabilir:

```python
import hukuk_dil_olcer, kesin_ifade
r = hukuk_dil_olcer.olc(metin, tur="beyan")   # r["hukum"] → "GEÇTİ" / "SARI", r["sari"] → öneriler
bulgular = kesin_ifade.tara(metin)             # [(tür, bağlam), ...]
```

Çıkış kodları:
- dil ölçer: `0` geçti · `1` öneri var · `2` okunamadı ya da öz test başarısız
- kesin ifade (`--dosya`): `0` bulgu yok · `1` bulgu var · `2` dosya okunamadı ya da kullanım hatası
- güvenli düzelt: `0` yazıldı (`--kuru` ile: engel yok, yazılmadı) · `1` engel var, yazılmadı · `2` eksik argüman ya da `--girdi` = `--cikti`. Argümansız ya da `-h` ile yardım basar, `0` döner.

## Kelime bütçeleri

`--tur` verildiğinde: ara/beyan 500 · mazeret 200 · cevap 1.800 · dava 2.200 · istinaf/temyiz 2.500. Bunlar bir alt sınır ya da kural değil, "bu dilekçenin tek işi ne?" sorusunu sordurmak için konmuş tavanlardır. Kendi ihtiyacınıza göre `BUTCE` sözlüğünü değiştirin.

## Sınama

```bash
python3 hukuk_dil_olcer.py --test
python3 kesin_ifade.py --test
python3 guvenli_duzelt.py --oz-test
```

## Sınırlar

- Cümle bölme kaba bir kuraldır; kısaltmalar (m., E., K., vb.) korunur ama her biçim tanınmaz.
- Edilgen oranı tahminidir (ek kalıbına bakar).
- YZ kalıbı listesi kendi Türkçe listemizdir; kategoriler Wikipedia'daki ["Signs of AI writing"](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) sayfasından esinlenilmiştir. Tek bir kelime suç değildir; yoğunluk ölçülür. Amaç bir dedektörü kandırmak değil, metnin şablon kokmamasıdır.
- `kesin_ifade` bilerek geniş tutulmuştur; yanlış alarm verebilir.

## Lisans

MIT — bkz. [LICENSE](LICENSE).
