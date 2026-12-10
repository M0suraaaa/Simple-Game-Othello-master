# Othello: MiniMax & Alpha-Beta Pruning

Permainan Othello (Reversi) 8 × 8 berbasis Python dan Pygame. Pemain manusia (Hitam) melawan AI (Putih). AI dapat memakai beberapa algoritma pencarian, yaitu MiniMax, MiniMax dengan Alpha-Beta Pruning, dan Greedy sebagai pembanding. Program juga menampilkan tabel statistik setiap langkah AI, seperti waktu berpikir, jumlah simpul yang diperiksa, dan jumlah cabang yang dipotong.

## Fitur

- Papan Othello 8 × 8 dengan aturan standar, termasuk pass otomatis jika satu pemain tidak punya langkah legal.
- Tiga tingkat kesulitan yang diatur melalui kedalaman pencarian:

  | Level   | Kedalaman |
  |---------|-----------|
  | Mudah   | 1         |
  | Sedang  | 3         |
  | Sulit   | 4         |

- Tiga algoritma AI yang bisa dipilih dari menu:
  - **Alpha-Beta**: MiniMax dengan pemangkasan Alpha-Beta (default).
  - **MiniMax**: MiniMax murni tanpa pemangkasan.
  - **Greedy**: memilih langkah yang menghasilkan selisih disk terbesar saat itu juga, tanpa lookahead.
- Fungsi evaluasi yang menggabungkan:
  - bobot posisi petak (sudut bernilai tinggi, petak dekat sudut bernilai rendah),
  - mobilitas (selisih jumlah langkah legal), dan
  - selisih jumlah disk, yang bobotnya naik seiring papan terisi.
- Pengurutan langkah berdasarkan bobot petak untuk mempercepat pemangkasan Alpha-Beta.
- Tabel hasil berisi skor, waktu berpikir pemain, level, rata-rata waktu per langkah AI, jumlah simpul, dan jumlah cabang yang dipotong. Tabel muncul otomatis saat game selesai dan juga bisa ditampilkan kapan saja dengan tombol `T`. Saat game selesai, tabel juga dicetak di terminal.

## Persyaratan

- Python 3.8 atau lebih baru
- Pygame

Pasang Pygame dengan perintah:

```bash
pip install pygame
```

## Cara Menjalankan

```bash
python main.py
```

## Kontrol

### Menu utama

| Tombol / Aksi            | Fungsi                                        |
|--------------------------|-----------------------------------------------|
| Panah atas / bawah       | Memilih tombol menu                           |
| Enter, Spasi, atau klik  | Menjalankan tombol yang dipilih               |
| Esc                      | Keluar dari program                           |

Tombol **Algoritma** berpindah secara berurutan: Alpha-Beta → MiniMax → Greedy → Alpha-Beta. Tombol **Mulai** memulai game baru, dan tombol **Keluar** menutup program.

### Saat bermain

| Tombol / Aksi      | Fungsi                                              |
|--------------------|-----------------------------------------------------|
| Klik kotak         | Menaruh disk pada langkah legal (titik kuning)      |
| `1` / `2` / `3`    | Mengganti level ke Mudah / Sedang / Sulit (mulai ulang) |
| `R`                | Mulai game baru dengan level yang sama              |
| `T`                | Menampilkan atau menyembunyikan tabel statistik     |
| `M`                | Kembali ke menu utama                               |

## Struktur Proyek

```
.
├── board.py   # Aturan papan: langkah legal, pembalikan disk, kondisi akhir
├── ai.py      # Fungsi evaluasi, MiniMax, Alpha-Beta, Greedy, dan SearchStats
├── report.py  # Pembuatan dan format tabel hasil
└── main.py    # Menu, tampilan Pygame, dan game loop
```

### Ringkasan modul

- **`board.py`** menyediakan `new_board`, `get_valid_moves`, `apply_move`, `count_discs`, dan `game_over`. Papan direpresentasikan sebagai list 8 × 8 dengan nilai `EMPTY = 0`, `BLACK = 1`, dan `WHITE = -1`.
- **`ai.py`** berisi fungsi `ai_choose_move(board, player, depth, algo, stats)` sebagai antarmuka utama. `SearchStats` mencatat waktu, jumlah simpul, dan jumlah cabang yang dipotong untuk setiap langkah AI.
- **`report.py`** membuat baris tabel hasil dan mencetaknya dalam bentuk teks rata kolom.

## Catatan Pengukuran

- **Simpul diperiksa**: jumlah pemanggilan fungsi pencarian untuk satu langkah AI.
- **Cabang dipotong**: jumlah cabang langsung yang tidak diperiksa karena `alpha >= beta`. MiniMax murni selalu bernilai 0.
- **Waktu**: lama AI memilih satu langkah, dalam milidetik. Untuk pemain manusia, waktu dihitung dari saat giliran dimulai sampai klik.

## Rencana Pengembangan

- Mode AI vs AI untuk membandingkan algoritma secara otomatis dalam jumlah pertandingan yang besar.
- Pengujian fungsional dan pengumpulan data perbandingan antaralgoritma.

## Lisensi

Proyek ini dibuat untuk keperluan pembelajaran.
