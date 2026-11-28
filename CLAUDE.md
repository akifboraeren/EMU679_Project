\# EMÜ 679 Dönem Projesi



\## Amaç

Goerigk \& Hartisch (2023), "A framework for inherently interpretable

optimization models" makalesindeki çerçeveyi Python ile kurmak. Ödev pdf'indeki bazı görevleri kullanıcının komutuyla yerine getirmek.



\## Araçlar

Python 3, Gurobi (gurobipy), numpy, pandas, matplotlib.



\## Klasör düzeni

\- documents/     makale ve proje gereksinimleri (değiştirme)

\- goerigk\_repo/  yazarların C++/CPLEX kodu (değiştirme, Git'te yok)

\- src/           Python kodu

\- results/       tablolar, grafikler, deney çıktıları

\- report/        rapor dosyaları

\- venv           virtual environment

\- requirements.txt venv için gerekli dependency'ler

\- CLAUDE.md      claude'un uyacağı kurallar ve talimatlar

&#x20;

\## Gösterim kuralları

\- Makalenin gösterimini kullan: N senaryo sayısı, n boyut, Q derinlik,

&#x20; K = 2^Q yaprak, c\_j senaryo, x^k yaprak çözümü, d\_i^q bölme

&#x20; değişkeni, b\_q eşik, a\_j^k atama.

\- Yeni simgelerde kümeler büyük, parametre ve değişkenler küçük harf.

\- Her simgeyi ilk kullanımda tanımla.

\- Kodda değişken adları bu gösterimle uyumlu olsun.



\## Çalışma kuralları

\- Basit ve çalışan kod yaz

\- Önce plan göster ve onayımı bekle. 

\- Öneri sun dediğimde bir sonraki adım için öneri sun

\- İşleri küçük parçalara böl; her seferinde bir parça yap.

\- Her sonucu doğrula:

&#x20; - Küçük örnekleri elle veya tam sayımla karşılaştır.

&#x20; - Kısıtların sağlandığını modelden ayrı bir kodla denetle.

&#x20; - Amaç değerini çözümden yeniden hesapla.

\- Sayı uydurma; yalnızca çalıştırılan koddan gelen sonuçları yaz.

\- Rastgele deneylerde seed sabitle ve kaydet.

\- Gurobi süresini, gap değerini ve zorlandığı boyutları kaydet.

\- Varsayımları, atlanan ayrıntıları ve makaleden farkları

&#x20; log.md dosyasına yaz.

\- Olumsuz veya uyuşmayan sonuçları gizleme; olası nedenini açıkla.

\- Tüm kod ve yorum satırları İngilizce olsun

