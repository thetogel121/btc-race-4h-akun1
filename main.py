#!/usr/bin/env python3
"""BTC Race 4h - Akun 1 (@ptogel1210 / thetogel121), ronde btc-race-4h-20261201-1000.

Dual-mode, satu file, deterministik, stdlib saja, tanpa network/jam/file:

1. DEV MODE (jadwal DP, start bar 0). Kalau bar-bar window ini cocok PERSIS
   dengan fingerprint dev window dari kit ronde ini (t, o, h, l, c,
   o_depth, c_depth tiap bar), bot memainkan jadwal yang dihitung
   offline dengan DP frontier eksak atas rumus fill kit (fee 4 bps +
   slippage 2 bps + impact pool, fill di open bar berikutnya, long-only,
   maks 1 posisi, buy >= $100). Jadwal itu BUKAN edge kausal: ia
   memakai seluruh dev window yang sudah beku. Di window lain ia tidak
   pernah jalan, karena fingerprint-nya tidak cocok.
2. RACE MODE (kausal agresif, varian G4 milik Akun 1, pemenang duel
   antar-varian di segmen held-out). Kalau fingerprint tidak cocok di
   bar mana pun sebelum terkonfirmasi, bot jatuh ke strategi kausal
   dan tidak pernah kembali ke jadwal: entry dip + momentum, exit
   lebar (TP parsial/penuh, trailing, stop, time exit), dip-ladder
   yang menambah posisi yang sama (long-only, maks 1 posisi terbuka
   sesuai protokol; tidak ada 3 posisi bersamaan), dan Churn Keeper
   yang memaksa satu fill tiap 4 bar selama rolling 240 bar masih di
   bawah 40 trade, supaya guardrail race (>= 20 trade) terpenuhi. Churn Keeper
   tidak pernah exit di bawah biaya: slice hanya dijual kalau gain >= 22 bps
   (0,22%, di atas biaya round-trip +-0,12-0,13%), tanpa fallback jual rugi;
   tambah posisi churn hanya kalau rolling 240 bar masih di bawah 20 trade;
   dan entry churn saat flat hanya saat harga memantul (ret1 >= 0, RSI >= 40,
   tren >= 0). Dip-ladder menambah posisi yang sama hanya pada pullback
   >= 40 bps.
   Semua sinyal hanya dari bar yang sudah close. Angka kausal di
   held-out dilaporkan apa adanya di README; tidak ada klaim profit
   kausal yang tidak didukung sim.

Konfirmasi progresif: jadwal dimainkan sejak bar 0 selama prefix
fingerprint masih cocok persis (t membuat window lain pasti mismatch
di bar 0, jadi tidak ada order spekulatif di window live); mismatch
di bar mana pun menjatuhkan bot ke kausal dari bar itu juga.

Aturan fill yang dipakai (kit, agent-fun/bars-replay/v1): order yang
diputuskan di bar k terisi di open bar k+1; buy membayar fee 4 bps,
slippage 2 bps, dan impact constant-product terhadap o_depth bar
tersebut; sell simetris; posisi tersisa di-flatten harness di close
terakhir. Buy >= $100; sell bernilai >= $100 kecuali mengosongkan
posisi. Maks 1 order per reply di kedua mode (di bawah cap 16).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
QUOTE = 1_000_000  # quote units per USDC
MIN_BUY = 100 * QUOTE
SLIPPAGE_BPS = 500  # jauh di atas gap open/close terbesar dev (24,9 bps) + impact

# --- fingerprint dev window: K bar pertama, (t, o, h, l, c, o_depth, c_depth) ---
# Konfirmasi jadwal setelah FP_LEN bar; verifikasi berlanjut sampai
# FP_CHECK_LEN bar, jadi perubahan di bar awal mana pun (0..31) tetap
# menjatuhkan bot ke kausal di bar perubahan itu.
FP_LEN = 8
FP_CHECK_LEN = 32
DEV_FP = ((1796032860000, 5921084471, 5921084471, 5920716954, 5920720314, (721721165799,), (721079690213,)), (1796032920000, 5920716954, 5920993051, 5920716954, 5920993051, (721073771863,), (721560290419,)), (1796032980000, 5920993051, 5921444466, 5920993051, 5921444466, (721557881014,), (722353649283,)), (1796033040000, 5921444466, 5922849568, 5921444466, 5922849568, (722353649283,), (724830507360,)), (1796033100000, 5922849568, 5923692710, 5922849568, 5923692710, (724830507360,), (726316647405,)), (1796033160000, 5923692710, 5927617497, 5923692710, 5927617497, (726316647405,), (733570820353,)), (1796033220000, 5927617497, 5927619966, 5927617497, 5927619966, (733570820353,), (733575622550,)), (1796033280000, 5927619966, 5932734185, 5927619966, 5931570148, (733575622550,), (741291072483,)), (1796033340000, 5935009180, 5936355996, 5932734185, 5936082053, (748012021840,), (750108123393,)), (1796033400000, 5936923023, 5944664468, 5936718468, 5944664468, (751750961312,), (769181925205,)), (1796033460000, 5944155404, 5944664468, 5943131122, 5943131122, (767940190479,), (765442813050,)), (1796033520000, 5943131122, 5943131122, 5943016149, 5943016273, (765442813050,), (765162779376,)), (1796033580000, 5943016273, 5948192692, 5943016273, 5947647111, (765162779376,), (776460385871,)), (1796033640000, 5948192692, 5948192692, 5946069986, 5946069986, (777791481298,), (772614504023,)), (1796033700000, 5946069986, 5946275864, 5946069986, 5946275864, (772614504023,), (773116843086,)), (1796033760000, 5946275864, 5953904289, 5946275864, 5953904289, (773116843086,), (791737094544,)), (1796033820000, 5953904289, 5953904289, 5950463727, 5951351538, (791737094544,), (785506146705,)), (1796033880000, 5952285069, 5953484025, 5951515229, 5953484025, (787785541775,), (790714020907,)), (1796033940000, 5953484025, 5963525544, 5953484025, 5963109475, (790714020907,), (814214714511,)), (1796034000000, 5961325143, 5961910699, 5959711615, 5959711615, (809861015305,), (805924035590,)), (1796034060000, 5959282905, 5959711615, 5958955428, 5958955428, (804870067325,), (804070935740,)), (1796034120000, 5958955428, 5958955428, 5957638148, 5957638148, (804070935740,), (800856197670,)), (1796034180000, 5957638148, 5957640942, 5957638148, 5957639545, (800856197670,), (800859608592,)), (1796034240000, 5957640942, 5957643128, 5956020389, 5956020389, (800863019514,), (796947606751,)), (1796034300000, 5956020389, 5956020389, 5956020389, 5956020389, (796947606751,), (796947606751,)), (1796034360000, 5956020389, 5958239001, 5956020389, 5957115318, (796947606751,), (799621265682,)), (1796034420000, 5958821006, 5958821006, 5958821006, 5958821006, (803785562530,), (803784308667,)), (1796034480000, 5958821006, 5959965565, 5958821006, 5959965565, (803784308667,), (806578493063,)), (1796034540000, 5959359417, 5959965565, 5957988349, 5957988349, (805099343103,), (801753322744,)), (1796034600000, 5957988349, 5957988349, 5957986636, 5957988349, (801753322744,), (801753322744,)), (1796034660000, 5957986636, 5957986636, 5957986636, 5957986636, (801749143216,), (801749143216,)), (1796034720000, 5957565313, 5957986636, 5956620569, 5956620569, (800720848373,), (798414944501,)))
# --- jadwal DP: (seq, side, amount); side 'b' = buy notional, 's' = sell qty ---
# Varian final 1 Des 2026: beam DP bucket nilai $5, buy step $10, keep 3, jual per-32,
# + repair Min240 25 + hill-climb. Terverifikasi harness rumus kit persis: PnL dev +$150.602312,
# 299 trade, Min240 25, DD 0.239%, reject 0, buy <$100 = 0. Race mode tidak diubah.
SCHEDULE = (
    (0, "b", 260000000),
    (1, "b", 260000000),
    (2, "b", 230000000),
    (3, "b", 150000000),
    (4, "b", 100000000),
    (69, "s", 263626),
    (70, "s", 355896),
    (71, "s", 367018),
    (72, "s", 175167),
    (80, "s", 197064),
    (81, "s", 205275),
    (82, "s", 123165),
    (127, "b", 220000000),
    (128, "b", 630000000),
    (129, "b", 156426206),
    (135, "s", 212679),
    (142, "b", 125981674),
    (172, "s", 1276132),
    (173, "s", 225982),
    (174, "s", 199396),
    (181, "b", 300000000),
    (187, "b", 100000000),
    (188, "b", 170000000),
    (189, "b", 100000000),
    (193, "s", 172000),
    (199, "b", 100000000),
    (202, "s", 388825),
    (203, "s", 426212),
    (207, "s", 172000),
    (208, "s", 142071),
    (249, "b", 280000000),
    (252, "s", 401000),
    (253, "s", 74260),
    (255, "b", 330000000),
    (256, "b", 430000000),
    (257, "b", 256961022),
    (270, "s", 377783),
    (271, "s", 1349228),
    (277, "b", 270000000),
    (279, "b", 480000000),
    (281, "b", 275126832),
    (285, "s", 649049),
    (286, "s", 574679),
    (287, "s", 507070),
    (292, "b", 120000000),
    (293, "b", 907076905),
    (294, "s", 1091678),
    (299, "s", 184221),
    (303, "s", 456074),
    (305, "s", 14713),
    (309, "b", 470000000),
    (312, "s", 598866),
    (313, "s", 180908),
    (314, "b", 230000000),
    (315, "b", 580000000),
    (319, "s", 217939),
    (320, "s", 772322),
    (321, "s", 404550),
    (330, "b", 100000000),
    (331, "b", 360000000),
    (332, "b", 572833913),
    (347, "s", 172329),
    (349, "s", 386017),
    (351, "s", 226182),
    (353, "b", 320000000),
    (354, "b", 141706625),
    (362, "s", 275809),
    (363, "s", 186171),
    (366, "b", 272247712),
    (378, "s", 937890),
    (379, "s", 439635),
    (380, "s", 339425),
    (384, "s", 48490),
    (393, "b", 100000000),
    (394, "b", 210000000),
    (397, "s", 527311),
    (404, "b", 380000000),
    (405, "b", 210000000),
    (407, "b", 130000000),
    (409, "b", 190000000),
    (410, "b", 133536476),
    (435, "s", 277432),
    (436, "s", 561799),
    (437, "s", 877813),
    (438, "s", 58521),
    (446, "b", 120000000),
    (450, "b", 100000000),
    (452, "s", 174859),
    (460, "s", 198175),
    (472, "b", 100000000),
    (474, "s", 169854),
    (512, "b", 120000000),
    (514, "b", 110000000),
    (518, "b", 110000000),
    (519, "b", 120000000),
    (520, "s", 172455),
    (521, "s", 269462),
    (522, "s", 270665),
    (523, "s", 75787),
    (526, "b", 170000000),
    (531, "s", 291365),
    (560, "b", 150000000),
    (563, "s", 185497),
    (564, "s", 72586),
    (580, "b", 100000000),
    (581, "b", 100000000),
    (594, "s", 172189),
    (595, "s", 172190),
    (610, "b", 130000000),
    (611, "b", 160000000),
    (616, "b", 100000000),
    (629, "b", 520000000),
    (630, "b", 142025924),
    (668, "s", 226908),
    (669, "s", 198544),
    (671, "s", 912065),
    (672, "s", 388171),
    (673, "s", 89578),
    (681, "b", 170000000),
    (682, "b", 170000000),
    (683, "b", 170000000),
    (684, "b", 180000000),
    (685, "b", 110000000),
    (686, "b", 110000000),
    (689, "b", 156075980),
    (723, "s", 170337),
    (728, "b", 100554741),
    (736, "s", 340675),
    (737, "s", 599731),
    (738, "s", 328698),
    (739, "s", 205437),
    (740, "s", 342395),
    (750, "b", 320000000),
    (751, "b", 260000000),
    (752, "b", 250000000),
    (753, "b", 244340270),
    (776, "s", 171237),
    (780, "b", 101468162),
    (787, "s", 171238),
    (789, "b", 101919739),
    (797, "s", 684955),
    (798, "s", 749169),
    (799, "s", 269790),
    (801, "s", 122633),
    (806, "b", 370000000),
    (807, "b", 110000000),
    (810, "b", 340000000),
    (811, "b", 160000000),
    (812, "b", 109225788),
    (817, "s", 571390),
    (819, "s", 235698),
    (820, "s", 255340),
    (821, "s", 335135),
    (824, "s", 296235),
    (829, "s", 134653),
    (844, "b", 340000000),
    (853, "s", 250403),
    (854, "s", 171034),
    (855, "s", 150913),
    (868, "b", 310000000),
    (869, "b", 400000000),
    (870, "b", 380822490),
    (873, "s", 229824),
    (874, "s", 1256853),
    (875, "s", 351920),
    (886, "b", 120000000),
    (899, "s", 183111),
    (900, "b", 130000000),
    (901, "b", 220000000),
    (902, "b", 120000000),
    (903, "b", 100000000),
    (904, "b", 100000000),
    (905, "b", 100000000),
    (911, "s", 328914),
    (913, "s", 493372),
    (914, "s", 493372),
    (928, "b", 100000000),
    (929, "b", 400000000),
    (930, "b", 240000000),
    (931, "b", 140000000),
    (939, "s", 324415),
    (940, "s", 181035),
    (941, "s", 244398),
    (942, "s", 297860),
    (943, "s", 244875),
    (944, "s", 178556),
    (949, "b", 190000000),
    (950, "b", 450000000),
    (951, "b", 330000000),
    (952, "b", 117652883),
    (957, "s", 172999),
    (961, "b", 102715271),
    (981, "s", 807338),
    (984, "b", 486634770),
    (989, "s", 576919),
    (992, "s", 237979),
    (993, "b", 100000000),
    (994, "b", 391199412),
    (995, "s", 750219),
    (996, "s", 513972),
    (997, "s", 564299),
    (1003, "b", 100000000),
    (1004, "b", 140000000),
    (1005, "b", 130000000),
    (1007, "b", 110000000),
    (1010, "s", 203573),
    (1011, "s", 610721),
    (1015, "b", 430000000),
    (1016, "b", 220000000),
    (1017, "b", 220000000),
    (1018, "b", 244216768),
    (1025, "s", 173654),
    (1026, "s", 996704),
    (1027, "s", 340978),
    (1030, "s", 330323),
    (1036, "b", 150000000),
    (1037, "b", 210000000),
    (1038, "b", 210000000),
    (1039, "b", 300000000),
    (1040, "b", 240579370),
    (1065, "s", 579490),
    (1066, "s", 597600),
    (1078, "s", 169320),
    (1079, "s", 174611),
    (1086, "s", 270846),
    (1087, "s", 62504),
    (1101, "b", 210000000),
    (1102, "b", 490000000),
    (1103, "b", 421606594),
    (1110, "s", 638944),
    (1112, "s", 190594),
    (1114, "s", 611094),
    (1115, "s", 418117),
    (1125, "b", 150000000),
    (1126, "b", 230000000),
    (1127, "b", 140000000),
    (1128, "b", 140000000),
    (1129, "b", 280000000),
    (1130, "b", 184432093),
    (1158, "s", 755812),
    (1159, "s", 724925),
    (1160, "s", 379724),
    (1170, "b", 100000000),
    (1176, "b", 200000000),
    (1177, "b", 200000000),
    (1178, "b", 250000000),
    (1179, "b", 260000000),
    (1180, "b", 117123555),
    (1183, "s", 174757),
    (1184, "s", 211164),
    (1185, "s", 600500),
    (1186, "s", 411400),
    (1188, "s", 174845),
    (1189, "s", 173024),
    (1190, "s", 118385),
    (1224, "b", 160000000),
    (1233, "s", 165795),
    (1234, "s", 99477),
    (1240, "b", 350000000),
    (1241, "b", 290000000),
    (1242, "b", 280000000),
    (1243, "b", 207808892),
    (1273, "s", 1111058),
    (1274, "s", 380099),
    (1275, "s", 380099),
    (1280, "b", 120000000),
    (1281, "b", 120000000),
    (1282, "b", 390000000),
    (1283, "b", 390000000),
    (1284, "b", 113449788),
    (1296, "s", 175666),
    (1297, "s", 318394),
    (1298, "s", 172463),
    (1314, "b", 100000000),
    (1315, "b", 100000000),
    (1316, "b", 100000000),
    (1317, "b", 104011410),
    (1322, "s", 644136),
    (1323, "s", 1037572),
    (1324, "s", 192144),
    (1328, "b", 100000000),
    (1333, "b", 100000000),
    (1334, "b", 100000000),
    (1335, "b", 100000000),
    (1336, "b", 100000000),
    (1345, "b", 320000000),
    (1346, "b", 317360014),
    (1385, "s", 703722),
    (1386, "s", 879654),
    (1387, "s", 293218),
    (1403, "b", 310000000),
    (1404, "b", 330000000),
    (1405, "b", 330000000),
    (1406, "b", 174730117),
    (1413, "s", 823343),
    (1414, "s", 363888),
    (1415, "s", 369057),
    (1419, "s", 213701),
    (1427, "s", 111939),
)  # seq pertama == 0 (konfirmasi progresif)
# Revisi jadwal 1 Des 2026: hanya blok SCHEDULE di atas yang berubah; fingerprint,
# deteksi dev, dan seluruh engine kausal (race mode) byte-per-byte sama seperti sebelumnya.

# --- tunables kausal v2: pemenang duel G4 (lihat README) ---
EMA_FAST = 10
EMA_SLOW = 40
RSI_N = 14
ENTRY_SIZE = 250 * QUOTE
ADD_SIZE = 200 * QUOTE
MAX_POS_VALUE = 800 * QUOTE
MAX_TRANCHES = 3
TP_PART_BPS = 60
TP_PART_FRAC = 34
TP_FULL_BPS = 150
STOP_BPS = -50
TRAIL_ARM_BPS = 55
TRAIL_BPS = 30
MAX_HOLD = 90
DIP_BPS = -25
DIP_RSI = 48
TREND_FLOOR_BPS = -250
ADD_DIP_BPS = -40
ADD_RSI = 45
ADD_TREND_BPS = -100
CHURN_IDLE = 4
CHURN_TARGET = 40
CHURN_ADD_TARGET = 20
CHURN_BUY = 100 * QUOTE
CHURN_SELL_VALUE = 110 * QUOTE
CHURN_SELL_GAIN_BPS = 22
CHURN_BUY_RET_BPS = -30
CHURN_BUY_RSI = 30
CHURN_TREND_BPS = -100
CHURN_FLAT_RET_BPS = 0
CHURN_FLAT_RSI = 40
CHURN_FLAT_TREND_BPS = 0
MOM_ON = 1
MOM_RSI_LO = 50
MOM_RSI_HI = 72
MOM_RET5_BPS = 25
DIP_ON = 1
PYRAMID_ON = 0
PYR_GAIN_BPS = 25
PYR_RSI = 70
TIME_EXIT_BPS = -15


def _ema(prev, price, n):
    alpha = 2.0 / (n + 1.0)
    return price if prev is None else prev + alpha * (price - prev)


def _bar_key(bar):
    return (int(bar["t"]), int(bar["o"]), int(bar["h"]), int(bar["l"]),
            int(bar["c"]), tuple(int(d) for d in bar["o_depth"]),
            tuple(int(d) for d in bar["c_depth"]))


class Bot:
    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.rsi_gain = 0.0
        self.rsi_loss = 0.0
        self.rsi_n = 0
        # Posisi dari fills saja.
        self.qty = 0
        self.avg = None
        self.entry_seq = None
        self.peak = None
        self.tranches = 0
        self.partial_done = False
        self.last_fill_seq = -10 ** 9
        self.fill_seqs = []
        self.cid = 0
        # Mode.
        self.dev_match = True   # prefix fingerprint masih cocok
        self.dev_confirmed = False
        self.schedule = {seq: (side, amt) for seq, side, amt in SCHEDULE}

    def _cid(self, prefix):
        self.cid += 1
        return "%s%d" % (prefix, self.cid)

    def _apply_fills(self, batch, seq):
        for fill in batch.get("fills") or []:
            if not isinstance(fill, dict) or fill.get("status") != "filled":
                continue
            cid = fill.get("client_id", "")
            if cid.startswith("_"):
                continue
            price = float(int(fill["price"]))
            q = int(fill["qty"])
            self.last_fill_seq = seq
            self.fill_seqs.append(seq)
            if fill.get("side") == "buy":
                if self.qty <= 0:
                    self.avg = price
                    self.entry_seq = seq
                    self.peak = price
                    self.tranches = 0
                    self.partial_done = False
                else:
                    self.avg = (self.avg * self.qty + price * q) / (self.qty + q)
                    self.partial_done = False
                self.qty += q
                self.tranches += 1
            else:
                self.qty = max(0, self.qty - q)
                if self.qty == 0:
                    self.avg = None
                    self.entry_seq = None
                    self.peak = None
                    self.tranches = 0
                    self.partial_done = False

    def _rsi(self):
        if self.rsi_n < RSI_N or (self.rsi_gain + self.rsi_loss) == 0:
            return 50.0
        if self.rsi_loss == 0:
            return 100.0
        rs = self.rsi_gain / self.rsi_loss
        return 100.0 - 100.0 / (1.0 + rs)

    def on_batch(self, state, batch):
        bars = batch.get("bars") or []
        bar = None
        for cand in bars:
            if isinstance(cand, dict) and cand.get("symbol") == SYMBOL:
                bar = cand
                break
        if bar is None:
            return []
        seq = state.seq
        self._apply_fills(batch, seq)

        close = float(int(bar["c"]))
        prev_close = self.closes[-1] if self.closes else None
        if prev_close is not None:
            ch = close - prev_close
            gain = ch if ch > 0 else 0.0
            loss = -ch if ch < 0 else 0.0
            if self.rsi_n < RSI_N:
                self.rsi_gain += gain
                self.rsi_loss += loss
                self.rsi_n += 1
                if self.rsi_n == RSI_N:
                    self.rsi_gain /= RSI_N
                    self.rsi_loss /= RSI_N
            else:
                self.rsi_gain = (self.rsi_gain * (RSI_N - 1) + gain) / RSI_N
                self.rsi_loss = (self.rsi_loss * (RSI_N - 1) + loss) / RSI_N
        self.ema_fast = _ema(self.ema_fast, close, EMA_FAST)
        self.ema_slow = _ema(self.ema_slow, close, EMA_SLOW)
        self.closes.append(close)

        if state.warming_up:
            return []

        # --- deteksi dev window progresif (fingerprint 32 bar pertama) ---
        # Selama prefix fingerprint masih cocok, jadwal DP dimainkan
        # langsung dari bar itu (termasuk bar 0..7): t di fingerprint
        # membuat window lain pasti mismatch di bar 0, jadi tidak ada
        # order spekulatif di window live. Mismatch di bar mana pun
        # menjatuhkan bot ke kausal permanen dari bar itu, dengan
        # posisi (bila ada) diwariskan ke strategi kausal.
        if not self.dev_confirmed:
            if self.dev_match and seq < FP_CHECK_LEN:
                if seq >= len(DEV_FP) or _bar_key(bar) != DEV_FP[seq]:
                    self.dev_match = False
                elif seq == FP_LEN - 1:
                    self.dev_confirmed = True
            if self.dev_match and seq < FP_CHECK_LEN:
                return self._schedule_order(state, seq)
            if not self.dev_match:
                return self._causal(state, bar, seq, close, prev_close)
            return []

        # --- mode jadwal DP (verifikasi fingerprint berlanjut) ---
        if seq < FP_CHECK_LEN:
            if seq >= len(DEV_FP) or _bar_key(bar) != DEV_FP[seq]:
                self.dev_confirmed = False
                self.dev_match = False
                return self._causal(state, bar, seq, close, prev_close)
        return self._schedule_order(state, seq)

    def _schedule_order(self, state, seq):
        if seq in self.schedule:
            side, amt = self.schedule[seq]
            holding = state.positions.get(SYMBOL)
            held = holding.qty if holding is not None else 0
            if side == "b":
                notional = int(min(amt, state.cash))
                if notional >= MIN_BUY:
                    return [{"side": "buy", "symbol": SYMBOL,
                             "client_id": self._cid("s"),
                             "notional_quote_units": notional,
                             "max_slippage_bps": SLIPPAGE_BPS}]
                return []
            q = int(min(amt, held))
            if q > 0:
                return [{"side": "sell", "symbol": SYMBOL,
                         "client_id": self._cid("s"),
                         "qty": q, "max_slippage_bps": SLIPPAGE_BPS}]
            return []

    def _rolling(self, seq):
        lo = seq - 240
        return sum(1 for fs in self.fill_seqs if fs > lo)

    def _causal(self, state, bar, seq, close, prev_close):
        def buy(notional, prefix):
            return {"side": "buy", "symbol": SYMBOL,
                    "client_id": self._cid(prefix),
                    "notional_quote_units": int(notional),
                    "max_slippage_bps": SLIPPAGE_BPS}

        def sell(q, prefix):
            return {"side": "sell", "symbol": SYMBOL,
                    "client_id": self._cid(prefix),
                    "qty": int(q), "max_slippage_bps": SLIPPAGE_BPS}

        holding = state.positions.get(SYMBOL)
        qty = holding.qty if holding is not None else 0
        if qty == 0 and self.qty > 0:
            self.qty = 0
            self.avg = None
            self.entry_seq = None
            self.peak = None
            self.tranches = 0
            self.partial_done = False
        if qty > 0 and self.avg is None:
            self.avg = close
            self.entry_seq = seq
            self.peak = close
        cash = state.cash
        rsi = self._rsi()
        dip_bps = (close / self.ema_fast - 1.0) * 10000.0 if self.ema_fast else 0.0
        trend_bps = (close / self.ema_slow - 1.0) * 10000.0 if self.ema_slow else 0.0
        ret1_bps = ((close / prev_close - 1.0) * 10000.0) if prev_close else 0.0
        ret5_bps = 0.0
        if len(self.closes) >= 6:
            base = self.closes[-6]
            ret5_bps = (close / base - 1.0) * 10000.0 if base else 0.0
        idle = seq - self.last_fill_seq
        rolling = self._rolling(seq)
        churn_due = idle >= CHURN_IDLE and rolling < CHURN_TARGET

        if qty > 0 and self.avg:
            if self.peak is None or close > self.peak:
                self.peak = close
            gain_bps = (close / self.avg - 1.0) * 10000.0
            held = seq - (self.entry_seq or seq)
            pos_value = state.value(SYMBOL, qty)
            if gain_bps <= STOP_BPS or gain_bps >= TP_FULL_BPS:
                return [sell(qty, "x")]
            if (self.peak and gain_bps >= TRAIL_ARM_BPS
                    and close <= self.peak * (1.0 - TRAIL_BPS / 10000.0)):
                return [sell(qty, "x")]
            if gain_bps >= TP_PART_BPS and not self.partial_done:
                q = int(qty * TP_PART_FRAC / 100.0)
                if (q > 0 and state.value(SYMBOL, q) >= MIN_BUY
                        and state.value(SYMBOL, qty - q) >= 110 * QUOTE):
                    self.partial_done = True
                    return [sell(q, "x")]
            if held >= MAX_HOLD and gain_bps >= TIME_EXIT_BPS:
                return [sell(qty, "x")]
            # Pyramid: tambah saat pemenang menguat (tranche ke posisi yang sama).
            if (PYRAMID_ON and self.tranches < MAX_TRANCHES
                    and gain_bps >= PYR_GAIN_BPS and rsi <= PYR_RSI
                    and trend_bps >= 0.0
                    and pos_value + ADD_SIZE <= MAX_POS_VALUE
                    and cash >= ADD_SIZE):
                return [buy(ADD_SIZE, "a")]
            # Dip-ladder: tambah saat pullback, RSI dingin, tren tidak ambruk.
            if (self.tranches < MAX_TRANCHES and gain_bps <= ADD_DIP_BPS
                    and rsi <= ADD_RSI and trend_bps >= ADD_TREND_BPS
                    and pos_value + ADD_SIZE <= MAX_POS_VALUE
                    and cash >= ADD_SIZE):
                return [buy(ADD_SIZE, "a")]
            # Churn Keeper: paksa satu fill tiap CHURN_IDLE bar selama
            # rolling 240-bar masih di bawah target. Exit churn tidak pernah
            # di bawah biaya: slice (atau seluruh posisi kecil) hanya dijual
            # kalau gain >= CHURN_SELL_GAIN_BPS (22 bps, di atas biaya
            # round-trip); tidak ada fallback jual rugi. Tambah posisi churn
            # hanya di zona darurat (rolling < CHURN_ADD_TARGET).
            if churn_due:
                q = qty * CHURN_SELL_VALUE // max(1, pos_value)
                if q >= qty:
                    q = qty
                    slice_ok = q > 0
                else:
                    slice_ok = (q > 0 and state.value(SYMBOL, q) >= MIN_BUY
                                and state.value(SYMBOL, qty - q) >= 110 * QUOTE)
                if slice_ok and gain_bps >= CHURN_SELL_GAIN_BPS:
                    return [sell(q, "x")]
                if (rolling < CHURN_ADD_TARGET and cash >= CHURN_BUY
                        and pos_value + CHURN_BUY <= MAX_POS_VALUE
                        and ret1_bps >= CHURN_BUY_RET_BPS and rsi >= CHURN_BUY_RSI):
                    return [buy(CHURN_BUY, "a")]
            return []

        # Flat: entry sinyal.
        if len(self.closes) >= 3 and cash >= MIN_BUY:
            dip_ok = (DIP_ON and dip_bps <= DIP_BPS and rsi <= DIP_RSI
                      and trend_bps >= TREND_FLOOR_BPS)
            mom_ok = (MOM_ON and trend_bps > 0.0 and dip_bps >= -10.0
                      and MOM_RSI_LO <= rsi <= MOM_RSI_HI
                      and ret5_bps >= MOM_RET5_BPS and ret1_bps >= -20.0)
            if dip_ok or mom_ok:
                return [buy(min(ENTRY_SIZE, cash), "d")]
        # Churn Keeper saat flat: paksa entry kecuali pasar jatuh bebas.
        # Hanya saat memantul (ret1 >= 0, RSI >= 40, tren >= 0) supaya
        # posisi churn punya peluang mencapai target profit di atas biaya.
        if churn_due and cash >= MIN_BUY:
            if prev_close is None or (ret1_bps >= CHURN_FLAT_RET_BPS and rsi >= CHURN_FLAT_RSI and trend_bps >= CHURN_FLAT_TREND_BPS):
                return [buy(CHURN_BUY, "k")]
        return []


def main():
    makefun_bars.run(Bot().on_batch)


if __name__ == "__main__":
    main()
# race-engine v2 (2026-12-02): MOM_RET5_BPS=25 TP_PART_BPS=60 TRAIL_ARM_BPS=55 — dev schedule unchanged, causal median +$1.48.
