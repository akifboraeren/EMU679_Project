# Hangi dosya ne yapıyor (Türkçe)

İngilizce kopya: `files_en.md`.

## 1. `goerigk_repo_py/` — yazarların C++/CPLEX kodunun Python/Gurobi portu

| Dosya | Ne yapar | Girdi | Çıktı |
|---|---|---|---|
| `sp.py` | Ana kod: grid örnek üreteci, Chicago veri okuyucusu, nominal ve alt sınır çözümleri, min-sum-min, greedy (G2/G4), ağaçlı IP | seed (grid) veya iki CSV (Chicago) | Python sözlükleri, ekrana `ex;4;vals;...` gibi satırlar |
| `main.py` | Komut satırı girişi: yazarların `grid` ve `chicago` deneyleri | komut satırı argümanları | değer ve süre satırları |
| `verify_port.py` | Portun bağımsız kontrolleri (kendi Dijkstra'm, tam sayım, yol kontrolü) | iki CSV dosyası | `ALL CHECKS PASSED` veya hata |
| `graph.csv` (tablo) | Chicago yol ağı, 1308 kenar: id, orijinal id, başlangıç düğümü, bitiş düğümü, başlangıç/bitiş boylam ve enlem | — | `sp.py` okur |
| `data-all.csv` (tablo) | Chicago trafiği: 4363 satır = senaryo; 1045 hız sütunu (her yol parçası için bir tane), sonra gün, ay, saat. Başlık = yol parçası id'leri. | — | `sp.py` okur; hız, maliyete çevrilir: uzunluk / hız |
| `README.md`, `log.md` | Yazarların readme'si; bizim isim eşlemesi ve C++ koduna göre farklar | — | — |

Yazarların orijinal kodu `goerigk_repo/` içinde (değiştirilmedi).

## 2. `src/` — bizim kodumuz (makalenin gösterimiyle)

| Dosya | Ne yapar | Girdi | Çıktı |
|---|---|---|---|
| `tree_model.py` | Model (2) ve doğrusallaştırma (3), Gurobi ile. Uygun küme X dışarıdan verilir, her probleme uyar. Ayrıca `assign_leaves` (senaryonun yaprağı). | senaryo matrisi `c`, X'i ekleyen fonksiyon, derinlik Q | sözlük: yaprak çözümleri `x`, bölmeler `d`, eşikler `b`, amaç, süre, gap, bound |
| `example_projects.py` | Bölüm 2.2 proje seçimi örneği; çözer, tam sayımla doğrular, Tablo 1 ile karşılaştırır | dosyaya yazılmış Tablo 1 verisi | `results/table1_comparison.csv`, ekrana özet |
| `experiment1.py` | Deney 1 (Bölüm 5.1): 5x5 grid, IP2, IP4, G2, G4, eğitim ve 1000 test senaryosu. Paralel, yarıda kesilirse devam eder. | seed (1000*N + rep) ile üretilir | `<out>/raw.csv` |
| `plot_exp1.py` | `raw.csv`'yi özetler, Şekil 2 ve 3'e benzer grafikleri çizer | `<out>/raw.csv` | `<out>/summary.csv` ve 3 grafik |

## 3. `results/` — tablolar, loglar, grafikler

**Tablolar**
- `table1_comparison.csv`: Bölüm 2.2 örneği, her satır bir senaryo. `c1..c5` proje maliyetleri; `paper_alloc`/`paper_cost`: makalenin kuralının seçtiği çözüm ve maliyeti; `gurobi_alloc`/`gurobi_cost`: model (2)'nin bulduğu kural için aynısı; `optimal_cost`: o senaryoda mümkün en iyi maliyet; `*_interp_cost`: maliyet eksi optimal maliyet (yorumlanabilirlik maliyeti).
- `exp1/raw.csv`: her (örnek, yöntem) için bir satır. `N` eğitim senaryosu sayısı, `rep` örnek no, `seed`, `method` (G2, G4, IP2, IP4), `time` (sn), `gap` ve `bound` (Gurobi, yalnızca IP), `status` (Gurobi kodu: 2 = optimal, 9 = süre sınırında durdu; G2/G4 için `greedy`), `perf_train`/`perf_test` (ortalama performans: 1 = her senaryoda optimal, 0 = nominal çözümle aynı), `n_excl_*` (nominal zaten optimal olduğu için, yani 0/0, dışarıda bırakılan senaryo sayısı), `obj_*` (kuralın ortalama maliyeti), `nominal_*` (nominal çözümün ortalama maliyeti), `d`, `b` (bölmelerin kenarları ve eşikleri).
- `exp1/summary.csv`: `raw.csv`'nin yöntem ve N başına özeti: ortalama performans, medyan ve en büyük süre, ortalama ve en büyük gap, `hit_limit` = optimalliği kanıtlamak yerine süre sınırında duran IP koşuları.

**Grafikler** (`exp1/`)
- `fig2_performance.png`: eğitim senaryosu sayısına göre ortalama performans, (a) eğitim (b) test (makalenin Şekil 2'si gibi).
- `fig3_time.png`: medyan çözüm süresi, log eksen (Şekil 3 gibi).
- `fig_gap.png`: IP2/IP4'ün durduğu andaki ortalama Gurobi gap'i.

**Loglar ve notlar**
- `exp1.log`: tam koşunun konsol kaydı (yalnızca ilerleme).
- `results1.md`: Deney 1'in yazılı özeti.
- `log.md` (proje kökü) ve `goerigk_repo_py/log.md`: varsayımlar, makaleden farklar, olumsuz sonuçlar. `progress.md` (proje kökü): ilerleme notları.
