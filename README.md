# İzdüşüm · Vektör Uzayı Modeli (VSM) ve TF-IDF Arama Motoru

Proje 3.1 · Arama Modelleri ve Performans Analizi

| Ekip | Öğrenci no | Modül sorumluluğu |
|---|---|---|
| Efekan Kıyak (lider) | 2309011103 | Metin işleme, seyrek indeks, SMART ve kosinüs sıralaması |
| Muhammed Burak Karataş | 2309011102 | Deney verileri, metrikler, web arayüzü ve analiz paneli |

[Teknik proje raporu](Teknik_Rapor.pdf) · [Sorgular ve alaka etiketleri](data/queries.tsv) · [Deney çıktısı](sonuclar.csv)

## Kurulum

Python 3.10 veya üstü, Git ve güncel bir web tarayıcısı yeterlidir. Python 3.12 ile yerel olarak test edilmiştir. Harici Python paketi, Node.js, veri indirme, anahtar, .env veya veritabanı gerekmez. requirements.txt yalnız açıklama içerir. UTF-8 biçimli 60 belge ve 28 sorgu depodadır. İndeks açılışta bellekte oluşturulur.

Depoyu klonlayıp proje klasörüne geçin.

    git clone https://github.com/kiyakefe/vsm-arama.git vsm-arama
    cd vsm-arama

### macOS / Linux

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

### Windows PowerShell

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

Tarayıcıda **http://127.0.0.1:8000/** adresini açın. Terminali açık bırakın. Durdurmak için Ctrl+C kullanın. Port doluysa son komuta `--port 8080` ekleyip aynı adreste 8080 portuna gidin. Linux'ta venv eksikse dağıtımınızın python3-venv paketini kurun. Uygulama yerel demo amaçlıdır.

## Deneyi tekrarlama

Aşağıdaki komutlarda python yerine yukarıdaki sanal ortam yorumlayıcısını da kullanabilirsiniz.

    python -m unittest discover -v
    python evaluate.py
    python evaluate.py --csv

Son komut sorgu bazında CSV verisini standart çıktıya yazar. Paneldeki **CSV indir** aynı veriyi UTF-8 olarak verir. P, R, AP ve RR tek sorguya, aşağıdaki değerler 28 sorgunun aritmetik ortalamasına aittir.

| SMART | Precision@10 | Recall@10 | MAP@10 | MRR@10 |
|---|---:|---:|---:|---:|
| ltc.ntc | 0.22857 | 0.95238 | 0.91875 | 0.94643 |
| nnc.atc | 0.22857 | 0.95238 | 0.90238 | 0.92262 |

## Uygulama ve veri

- engine.py Türkçe küçük harf dönüşümü ve sözcük ayrımından sonra başlık ve metni eşit ağırlıkla işler. Kök bulma ve durak sözcük filtresi yoktur. İki modelin normalize edilmiş belge ağırlıkları terim bazlı seyrek listelerde tutulur.
- SMART kodunda önce belge, sonra sorgu gelir. n ham TF veya ikinci konumda IDF olmaması, l logaritmik TF, a artırılmış TF, t IDF, c L2 normalizasyonudur. Sözlük dışı terimler atılır. Sadece pozitif skorlar döner. Eşitlikte küçük belge numarası önce gelir.
- evaluate.py sabit ikili alaka etiketlerini kullanır. P paydası daima 10, AP paydası min(10, ilgili belge sayısı) olur. İsabetsiz sorgu sıfır puan alır.
- app.py HTTP sunucusunu, web/ arama ve analiz ekranlarını içerir. tests/ altında yoğun vektörlerle bağımsız skor kontrolü ve sınır durumları bulunur.
- data/documents.tsv (id, title, body) ve data/queries.tsv (id, query, relevant, intent) bu demo için hazırlanmış küçük yapay bir koleksiyondur. relevant alanı boşlukla ayrılan belge numaralarından oluşur. Yeni kayıt eklerken benzersiz pozitif tamsayı kimliği kullanın. Sorgu başına en az bir ilgili belge belirtin. Veriyi değiştirdikten sonra sunucuyu yeniden başlatın.

## Kısa sunum akışı

1. “son erişim bellek sayfa” sorgusunu aratın. Modeli değiştirince B13 birinci sıradan üçüncüye geçer. Sağdaki sorgu ağırlıklarını ve belgedeki farklı ağırlıklandırmayı açıklayın.
2. Performans ekranında 6. sorguyu açın. Tek ilgili belge için AP ve RR değerlerinin 1 ve 1/3 olduğunu gösterin.
3. “veritabanı dizinleri” sorgusuyla tam sözcük eşleşmesinin sınırını gösterin. “veri tabanı indeks” yazarak yeniden deneyin.
4. CSV çıktısını açın. 28. sorgunun 15 ilgili belgesinden en fazla 10 tanesinin getirilebildiğini gösterin.

## Ek deney ve sorgu karşılaştırması

Teknik rapor ve sonuclar.csv, 28 sorguluk ana deneyi anlatır. Performans sekmesindeki **Ek deney** seçeneği [8 ayrı sorguyu](data/extra.tsv) değerlendirir. İki kümenin ortalamaları ayrı hesaplanır. Ek sorgularda büyük harf, kelime tekrarı ve eş anlamlı ifadelerin sonuçlara etkisi incelenebilir.

Ölçütü AP seçip **Yalnızca puanı farklı olanlar** kutusunu işaretleyin. Ana deneyde 6 sorgu kalır. En büyük fark 6. sorgudadır. Sorguyu açıp **Aramada dene** ile belge metinlerine dönebilirsiniz. Metin ve fark filtreleri sadece ayrıntı listesini etkiler. Grafik ve indirilen CSV seçili deneyin tamamını kapsar.

    python evaluate.py --extra
    python evaluate.py --extra --csv

Ek deneyde iki model de Precision@10 için 0,11250, Recall@10 için 0,87500, MAP@10 için 0,85417 ve MRR@10 için 0,87500 elde etti. Aynı ortalamalar sıralamanın tamamen aynı olduğu anlamına gelmez. Örneğin 29. sorguda ilk sonuç aynı olsa da ikinci belge farklıdır.
