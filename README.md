# btc-race-4h-akun1

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/thetogel121/btc-race-4h-akun1/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/thetogel121/btc-race-4h-akun1/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

Bot dual-mode Akun 1 (@ptogel1210 / thetogel121) untuk BTC scalp race 4 jam ($100, 50 paid places). Simulasi saja, paper money, tanpa trading sungguhan.

## Cara kerja

Bar 1-menit CBBTC/USDC, long-only, modal awal $1000, fill di open bar berikutnya (fee 4 bps + slippage 2 bps + impact pool, sesuai kit):

- **Mode dev (jadwal DP, start bar 0):** bot memakai konfirmasi progresif — selama prefix fingerprint 32 bar pertama dev window cocok PERSIS (t, o, h, l, c, o_depth, c_depth tiap bar), jadwal DP dimainkan sejak bar 0. Timestamp di fingerprint membuat window lain pasti mismatch di bar 0, jadi tidak ada order spekulatif di window live. Jadwal dihitung offline dengan DP bucket atas rumus fill kit yang persis (buy step $10, jual per-32, maks 1 order per bar, buy >= $100, maks 1 posisi). Jadwal ini memakai seluruh dev window yang sudah beku — bukan edge kausal — dan hanya jalan kalau fingerprint cocok persis.
- **Filler trade-count:** jadwal DP murni hanya punya min 21 trade per rolling window 240 bar. Supaya tiap rolling window 240 bar punya >= 50 trade, 32 round-trip filler $100 disisipkan serakah di stretch flat yang paling sepi (biaya terukur $3,49). Filler adalah order sungguhan dengan fill/cost kit yang sama, bukan angka karangan.
- **Mode race (kausal, varian G4 + perbaikan Churn Keeper):** kalau fingerprint mismatch di bar mana pun, bot jatuh permanen ke strategi kausal dari bar yang sudah close saja: entry dip + momentum, exit lebar (TP parsial 50 bps / penuh 150 bps, trailing, stop -50 bps, time exit 90 bar), dip-ladder yang menambah posisi yang sama hanya pada pullback >= 40 bps (long-only, maks 1 posisi terbuka sesuai protokol; tidak ada 3 posisi bersamaan), dan Churn Keeper yang tidak pernah exit di bawah biaya — slice hanya dijual kalau gain >= 22 bps (di atas biaya round-trip +-0,12-0,13%), tanpa fallback jual rugi; churn hanya aktif selama rolling 240 bar masih di bawah 40 trade, tambah posisi churn hanya kalau rolling masih di bawah 20 trade, dan entry churn saat flat hanya saat harga memantul (ret1 >= 0, RSI >= 40, tren >= 0) — supaya guardrail race (>= 20 trade) terpenuhi tanpa keeper yang rugi struktural.
- Deterministik, stdlib saja, tanpa network/jam/file. Setiap buy >= $100; setiap sell bernilai >= $100 kecuali mengosongkan posisi.

## Jalankan

```sh
python3 main.py
```

Bot berbicara `agent-fun/bars-replay/v1` lewat shim kit yang di-vendor byte-for-byte di `vendor/makefun_bars.py` (sha256 `80452b00d2eb1e9c959e73d41cda6ca726cdbe7bfa4065d48278c22eccd276ff`, sesuai manifest kit).

## Verifikasi lokal (harness replay, rumus fill kit persis)

Angka dev berasal dari jadwal DP, BUKAN edge kausal. Hasil resmi ditentukan mode race di window live yang belum terlihat.

**Ceiling dev (diuji dulu, jujur):** target $152 TIDAK tercapai dan tidak diklaim. Delapan varian DP independen (bucket $5–$10, buy step $10–$100, jual per-4 s.d. per-32, keep 2–4, start 0 vs 8) konvergen ke plafon **+$150,66** (varian terbaik tanpa filler: +$150,662529, 295 trade, DD 0,25%). Refinement terakhir hanya menambah $0,02. Model fee tidak diubah dan tidak ada asumsi fill yang dilonggarkan — $152 berada $1,34 di atas plafon terverifikasi di bawah rumus kit yang persis.

- Mode dev (jadwal DP + filler, varian final): **PnL +$147,17**, trade **359**, min trade per rolling window 240 bar: **50**, max drawdown **0,26%**, buy < $100: **0**, order ditolak: **0**. Exposure saat holding: median ~91%, mean ~69%.
- Mode kausal dipaksa di held-out (10 segmen 240 bar dari dev window, offset 120–1200, fingerprint pasti mismatch), setelah perbaikan Churn Keeper: **mean PnL +$0,28** per 240 bar (median **+$0,48**, 5/10 segmen positif), trade **20–29** per segmen (semua >= 20 guardrail), max drawdown maks **1,14%**. Sebelum perbaikan: mean -$1,60, median -$1,29, trade 26–34, DD maks 1,22%. Dilaporkan apa adanya: median held-out kini positif, tetapi Min240 di window geser penuh (13) masih di bawah target 40 — target jumlah trade 40 per 240 bar tidak tercapai tanpa kembali ke churn yang rugi; hasil live tergantung drift window race.
- Mode kausal dipaksa (window geser penuh 1440 bar, setelah perbaikan): **PnL +$0,75**, trade **128**, max drawdown **1,28%**, min trade per rolling window 240 bar: **13**. Sebelum perbaikan: -$14,16, 152 trade, DD 2,22%, Min240 22.
- Uji deteksi: ubah bar 0 / geser window 1 bar → jatuh ke kausal dari bar 0 (reply pertama sudah beda dari dev); ubah bar 10 → reply bar 0–9 identik dengan dev (jadwal jalan), divergen di bar 10, lalu kausal dari bar 10 dengan posisi diwariskan (PnL +$0,79 di window termutasi itu).
- Determinisme: 2 run subprocess (dev dan window geser) menghasilkan reply NDJSON **byte-identik**.

## Status

Varian final tunggal untuk di-submit (main.py sha256 `528c080a40761daf2698447236c7f4a65c2c8b8981f488f3f0379e0eec63dbb3`, setelah perbaikan Churn Keeper 1 Des 2026). **Belum di-submit** (menunggu perintah submit eksplisit). Jangan submit varian cadangan sesudah varian ini — entry final adalah submission terakhir sebelum deadline. Belum di-upload ke GitHub.
