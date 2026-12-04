# Thư viện cách dựng theo KÊNH MẪU (ưu tiên)

Học từ @ducthuanreview (review cá nhân, người thật nói) và @macarthur.men (thương hiệu quý ông, có lời /
không lời). Phân tích gốc: `mau/kenh/*/phan-tich.md`. Đây là thư viện **mặc định**: `tools/variety.py` bốc ở đây
với xác suất `uu_tien_kenh_mau` trong `playbook/thu-vien.json` (mặc định 0,9); thư viện 54 cách cũ
(`edit-library/README.md`, kiểu affiliate nhiều hiệu ứng) chỉ còn là dự phòng.

Quy ước tên file: `…-thoai.md` chỉ dùng cho video **có thoại**; `…-khong-loi.md` chỉ cho video **không thoại**;
còn lại dùng được cả hai.

## Cập nhật 04/12/2026 (chiều) — 17 video mẫu → 11 cách dựng mới 112–122 (ưu tiên cao nhất)

Phân tích: `mau/phan-tich/17-video-mau-04-12-2026.md`. Mỗi video mẫu là **một kiểu dựng riêng**; chỉ video cùng
buổi quay, cùng mẫu dựng mới chung mã (115, 116, 118, 119). Mỗi file cách dựng có **Độ dài** (variety.py lấy làm
`target_seconds`, ép 30–49 s) và mục (h) **Dấu hiệu riêng** — điều phải có để video không lẫn sang kiểu khác.
Cảnh trong mỗi kiểu linh hoạt theo clip thô (không cố định số cảnh), nhưng giữ đúng nhịp và dấu hiệu riêng.
- Không SFX ở cả 17 video. Nhạc: kiểu chủ shop gần như không nhạc; kiểu thương hiệu nhạc nền nhẹ rõ.
- Chữ rất ít: hook (hoặc tiêu đề hãng / thẻ tên `brand`) + tối đa 1–2 ý; `plain.max_texts` = 3.
  Kiểu không lời dùng `caption` góc dưới-trái (đếm riêng).
- Giọng mặc định: Giọng Shop (giọng chính của shop, `assets/voices/giong-shop`), speed 1.34.

## Cập nhật 03/12/2026 — đo lại theo yêu cầu shop (ưu tiên hơn các mục bên dưới)

- **Đo thật** (`mau/video/ducthuanreview-7699033201410477319.mp4`, 59 s): quay **một mạch, gần như không cắt**
  (cắt ở 16,8 s và 30,5 s). Chữ chỉ **2 lần** cả video: chữ trắng đậm in hoa, hiện từng từ, đứng ~2–3 s rồi mờ đi.
  Các video khác của 2 kênh TikTok không cho tải khi chưa đăng nhập; `metrics.json` cũ ghi "0 cắt" là đo hỏng.
- Ảnh mẫu shop gửi: @ducthuanreview chữ trắng in hoa đậm không nền, bóng mềm, giữa khung, 2 dòng bằng nhau;
  @macarthur.men tên hãng trắng viền tối dày + dòng sản phẩm vàng, ánh sáng tự nhiên, không màu mè.
- → Style `voice-quy-ong` / `voice-nang-dong` bật `calm` + `min_shot 3.4` (≈ 1 cảnh / câu, cắt thẳng, zoom ≤ 5 %)
  và `text_mode: plain` (`tools/render.py: plain_overlay`): Be Vietnam Pro Black in hoa, mờ vào 0,16 s → đứng yên
  → mờ ra 0,22 s; tiêu đề cỡ 100 (≤ 3,2 s), nhãn cỡ 68 (≤ 2,4 s); **tối đa 4 lần chữ / video**, cách nhau ≥ 2 s;
  bỏ ticker, thẻ HyperFrames 3D, blur-slide, gạch chân, slam/rung, tiếng 'vút' theo chữ. Các kiểu chữ động bên dưới
  chỉ còn dùng cho style không bật `plain`.

## Cập nhật 04/12/2026 — kiểu chữ CapCut của 2 kênh (`plain.look` trong style)

Phông CapCut không lấy ra được; dùng phông OFL (Google Fonts) gần nhất trong `assets/fonts`: **Montserrat**
Black/ExtraBold/Bold, **Anton** (dự phòng chữ hẹp), giữ **Be Vietnam Pro**. Đều đủ dấu tiếng Việt, dùng thương mại được.
Bề rộng thật (libass) của cả 4 phông in hoa ≈ 0,7 × `text_width`.

- `"look": "macarthur"` (style `voice-quy-ong`, chỉ cho `title`): dòng 1 Be Vietnam Pro Black trắng **viền đen 6**,
  2 **gạch đôi** dài ~1/3 dòng (trên-trái, dưới-phải, quét ra 0,3 s); dòng 2 **Montserrat Black** trắng viền đen 5 +
  **phát sáng vàng** (`glow_color`, viền 14 nhoè 9) cách dòng 1 ×1,5 cỡ chữ; 5 **sao ✦ lấp lánh** quanh dòng 2.
  Nhãn khác: Montserrat ExtraBold trắng viền đen (`label_font`).
- `"look": "review"` (style `voice-nang-dong`, mọi loại chữ): **Montserrat ExtraBold** trắng, **không viền**, bóng
  đen lệch 5 px, giãn chữ (`fscx` 112, `fsp` 3), dòng rộng ~850 px như mẫu (tiêu đề cỡ 96, nhãn 90, số to 150),
  giữa khung y ≈ 900–1000; **hiện từng từ** 75 ms/từ, mỗi từ mờ vào 110 ms (hiệu ứng "đánh máy" của CapCut).
- Không đặt `look` → kiểu `plain` cũ (Be Vietnam Pro Black, mờ vào/ra).
- Chỉ **chữ hook** tự xếp 2 dòng cân (`balance_lines`); chữ khác giữ cách xếp đa dạng như kịch bản viết.

### Chữ hook đầu video (`"type": "hook"`) — đo 04/12/2026, 3 video review, 8 khung/s
| Video | Lời nói đầu (giây) | Chữ trên hình | Hiện → đủ câu → tắt |
|---|---|---|---|
| 7714291453484174610 | "Với chiếc sơ mi mình đang mặc thì xứng đáng từng đồng từng xu…" (0–3,3) | SƠ MI NÀY XỨNG ĐÁNG / TỪNG ĐỒNG TỪNG XU | 0,13 → 0,63 → 3,25 |
| 7713979935114759442 | "Anh em… tầm mét 7 hoặc dưới mét 7 thì cực kỳ cần thiết" (0–4,4) | ANH EM DƯỚI 1M7 / CỰC KỲ CẦN ĐÔI NÀY | 0,13 → 0,63 → 3,25 |
| 7714680798430907700 | "Bụng to mà quần chun đi đám cưới được không anh em?" (0–1,9) | BỤNG TO MẶC QUẦN CHUN / ĐI ĐÁM CƯỚI ĐƯỢC KO | 0,13 → 0,38 → 2,3 |

- Chữ = câu nói đầu **rút gọn ý**, 2 dòng cân; hiện từng từ ~75 ms; tắt khi hết câu đầu (tối đa ~3,2 s), mờ ~0,15 s.
- **Âm thanh:** không có tiếng hiệu ứng riêng khi chữ hiện/tắt — đo dải > 5 kHz theo khung 20 ms: các đỉnh trùng
  phụ âm s/x của giọng; lúc chữ tắt rơi vào khoảng lặng giữa câu (−51 dB) mà không có tiếng gì. Giọng nói bắt đầu ngay 0 s.
- Chữ trắng rất đậm, không viền, bóng đen cứng lệch xuống-phải, dòng dài nhất ~80 % bề ngang, giữa khung (ngang ngực).

## Nhịp cảnh chung (đơn vị giây)

| Loại cảnh | Kênh review (người nói) | Kênh thương hiệu |
|---|---|---|
| Người nói đứng một chỗ (cắt nhảy đổi cỡ khung) | 2,5–4,5 | 3–5 |
| Cận chi tiết (vải, đường may, logo, khuy) | 1,2–2,5 | 2–3 (zoom chậm) |
| Toàn thân / xoay một vòng | 2–3 | 2,5–4 |
| Không lời, cắt theo phách nhạc | — | 1,5–2,5 |
| Hook | 2–4 | 3–5 |

Nhịp lời: review ≈ 1,6 s / cụm lời, nói liền không lặng; thương hiệu ≈ 2,3 s / cụm. (Ước lượng từ phụ đề tự
động; khi có file video mẫu trong `mau/video/`, nhánh `hoc-tu-mau` đo lại và sửa bảng này.)

## Chữ thương hiệu / sản phẩm (KHÔNG hộp nền)

Mọi chữ: trắng, viền tối 4–6 px + bóng mềm, không hộp/dải nền (yêu cầu shop 03/12/2026). Phông trong
`assets/fonts`: **Be Vietnam Pro** Black/ExtraBold (đủ dấu tiếng Việt, kiểu năng động) và **Playfair Display**
(có chân, kiểu quý ông). Màu nhấn: vàng đồng `&H0070C8E0` (quý ông) hoặc vàng `&H0000D7FF` (năng động).

- **Logo hãng** góc trên trái cả video (`logo.png` trong thư mục sản phẩm, x 40 y 40, rộng ~190).
- **Tiêu đề hook** (`title`): 1–2 dòng ≤ 18 ký tự/dòng, 0–3,5 s đầu. Dòng 1 phóng to chiếm khung rồi thu về
  (lead-word-zoom), dòng 2 hiện từng cụm từ nhoè ra nét (blur-slide), tô màu nhấn. Có mặt người ở khung → y
  1000–1100; không có → y 420–480.
- **Nhãn từ khoá** (`label`): 2–6 chữ, hiện đúng lúc giọng đọc nhắc tới, từng cụm nhoè ra nét + gạch nhấn mảnh quét
  dưới chân chữ, 2–3 s, tối đa 1 nhãn / 6 s, y ≈ 1100.
- **Dải chữ chạy** (`ticker`): style quý ông: "THƯƠNG HIỆU • TÊN DÒNG • ĐẶC ĐIỂM THẬT", chạy suốt video y ≈ 1200.
- **CTA** (`cta`): giọng đọc nói câu "bấm giỏ hàng góc trái…"; hình **chỉ có mũi tên** vàng bật ra rồi nhún về góc
  trái dưới (không chữ).

## Chữ động (học từ video-shotcraft, chuyển sang ASS)

Nguồn: `references/shots/typography/*` và `aesthetic-rules.md` của github.com/Vincentwei1021/video-shotcraft
(Remotion). Chỉ lấy kỹ thuật (thời gian, đường cong), cài lại bằng thẻ ASS trong `tools/render.py`.

| Loại `overlays` | Thẻ gốc | Cách chạy | Khi dùng |
|---|---|---|---|
| `title` | lead-word-zoom-assemble + blur-slide | dòng 1: 175 % → 185 % (đẩy gần 6 %) → 100 % trên 1 đường cong; dòng 2: từng cụm y +34 px, nhoè 18 → 0, mờ → rõ, cách 110 ms | Hook |
| `label` | blur-slide + marker-underline | cụm từ cách 90 ms, gạch nhấn quét 330 ms sau khi chữ đứng | Từ khoá đúng lúc nói |
| `marker` | marker-underline-title | chữ lớn hiện xong + 150 ms mới quét nét bút dạ hơi xiên lên, sát chân chữ | Một cụm ưu điểm chính |
| `outline` | outline-word-fill | chữ rỗng 320 % co về 100 % trong 0,37 s, viền ấm dần, lấp đầy tức thì ở `fill_at` + loé 0,27 s | Một con số/từ "đinh" (81, 7 MÀU) |
| `slam` | slam-entrance (score-slam) | rơi từ 260 % ease-in 0,2 s → 94 % → 100 %, rung khung 1 lần + tiếng thump | Con số thật, ≤ 2 lần/video |
| `ticker` | — | chữ chạy phải → trái, không dải nền | Style quý ông |

Luật rút ra từ `aesthetic-rules.md`: chữ quan trọng đứng yên ≥ 1 s trước khi cắt (R1); mọi chuyển động có gia tốc,
không đều (R2); cú đập/rung toàn khung ≤ 3 lần cả video (R4); hiệu ứng loé sáng chỉ cho một chữ chính (Q4);
mỗi kiểu chữ động chỉ "làm vai chính" một lần (P4) — một video dùng tối đa 1 `slam` + 1 `outline` + 1 `marker`.

Thử nhanh không cần giọng: `PY tools/thu_chu.py voice-quy-ong <video> --start <giây>`.

## Mục lục

| # | Cách | Ý tưởng một câu | Năng lượng | Hợp với | Style |
|---|---|---|---|---|---|
| 101 | [Nói thẳng, cắt nhảy đổi khung](approaches/101-noi-thang-cat-nhay-thoai.md) | Giữ lời người nói, bỏ lặng/lặp, cắt ở ranh giới câu và đổi cỡ khung xen kẽ để giấu điểm cắt. | Trung bình | Mọi video có người nói | `review-noi` |
| 102 | [Ba lý do đánh số](approaches/102-ba-ly-do-danh-so-thoai.md) | Người nói kể 2–3 điểm; mỗi điểm một nhãn số + từ khoá, đổi khung ở mỗi điểm. | Trung bình cao | Video người nói liệt kê ưu điểm | `review-noi` |
| 103 | [Tình huống mở đầu](approaches/103-tinh-huong-mo-dau-thoai.md) | Đưa câu nêu tình huống/độ tuổi/dịp mặc lên đầu, tiêu đề hook 2 dòng, rồi mới giới thiệu sản phẩm. | Trung bình cao | Có câu kiểu 'anh em đi làm / đi cưới / ngoài 30' | `review-noi` |
| 104 | [Soi chi tiết khi nói](approaches/104-soi-chi-tiet-khi-noi-thoai.md) | Khi lời nhắc tới chi tiết, phóng cận đúng chỗ đó 1,5–2,5 s kèm nhãn, tiếng vẫn chạy. | Trung bình | Clip có đoạn cầm/chỉ vào chi tiết | `review-noi` |
| 105 | [Triết lý quý ông](approaches/105-triet-ly-quy-ong-thoai.md) | Hook là câu quan điểm mặc đẹp; dựng chậm, logo + dải chữ chạy thương hiệu, chữ không nền. | Thấp | Quần âu, sơ mi, đồ công sở cao cấp | `quy-ong` |
| 106 | [Một món nhiều cách mặc](approaches/106-mot-mon-nhieu-cach.md) | Chia video theo từng kiểu mặc/phối, mỗi kiểu một nhãn 'Kiểu 1/2/3'. | Trung bình | Áo khoác, áo len, đồ phối được nhiều kiểu | `review-noi` |
| 107 | [Không lời, chữ chạy thương hiệu](approaches/107-chu-chay-thuong-hieu-khong-loi.md) | Nhạc + hình bày phẳng/mặc thử cắt theo phách, logo góc trái, dải chữ chạy, 3–4 nhãn đặc điểm. | Trung bình | Clip không thoại, có cảnh sản phẩm đẹp | `quy-ong` |
| 108 | [Chi tiết trước, toàn thân sau](approaches/108-chi-tiet-truoc-khong-loi.md) | Mở bằng 3–4 cận chi tiết nhanh, lộ toàn thân ở giữa, kết bằng CTA. | Trung bình cao | Clip không thoại có nhiều cảnh cận | `quy-ong` |
| 109 | [Lồng voice: số liệu đinh mở đầu](approaches/109-voice-so-lieu-dinh.md) | Hook là một con số/tên vải thật hiện kiểu chữ rỗng lấp đầy, giọng đọc liệt kê điểm thật, mỗi điểm một nhãn. | Trung bình cao | Sản phẩm có mã vải/số liệu thật | `voice-nang-dong` |
| 110 | [Lồng voice: câu chuyện quý ông](approaches/110-voice-cau-chuyen-quy-ong.md) | Hook tình huống đi làm 2 dòng, dải chữ chạy thương hiệu, cảnh chậm, chốt bằng màu/size. | Thấp | Đồ công sở nam | `voice-quy-ong` |
| 111 | [Lồng voice: nỗi lo → chi tiết giải quyết](approaches/111-voice-noi-lo-chi-tiet.md) | Hook gọi tên nỗi lo, cận đúng chi tiết giải quyết nó kèm gạch chân, rồi dịp mặc + CTA. | Trung bình | Sản phẩm có chi tiết thiết kế rõ (cổ, lưng, khoá) | `voice-quy-ong` |
| 112 | [Cầm sát ống kính ↔ người nói](approaches/112-cam-can-xen-nguoi-noi.md) | Mở bằng tay cầm sản phẩm sát ống kính (2 món so sánh), xen kẽ người nói trung cảnh; mỗi lần nhắc chi tiết là quay lại cận tay. | Trung bình cao | Phụ kiện nhỏ: thắt lưng, ví, đồng hồ, kính | `voice-nang-dong` |
| 113 | [Bằng chứng dùng lâu + cảnh mặc thật](approaches/113-bang-chung-dung-lau.md) | Hook khẳng định đáng tiền trên cảnh toàn thân mặc đồ; thân kể 'dùng 1 năm vẫn đẹp' và cắt sang cận chỗ dễ hỏng; xen cảnh phối đồ (vest/sơ mi). | Trung bình cao | Đồ dùng lâu: thắt lưng, giày, ví, quần âu | `voice-nang-dong` |
| 114 | [Demo thao tác một mạch](approaches/114-demo-mot-mach.md) | Câu so sánh lạ mở đầu, rồi một cảnh cận liền 10–14 s quay trọn thao tác (tháo, đổi, lắp) theo lời giải thích; ít cảnh, cảnh dài. | Trung bình | Sản phẩm có cơ chế: thắt lưng 2 mặt, đồ gấp gọn, khoá, túi nhiều ngăn | `voice-nang-dong` |
| 115 | [Lookbook nhiều bộ theo dịp](approaches/115-lookbook-nhieu-bo-theo-dip.md) | Mặc cùng một món qua nhiều bộ/nhiều nơi (cạnh xe, văn phòng, vườn); hook dịp tặng quà hoặc người thân xác nhận; chèn cận co giãn, đá chân, cạp trong. | Trung bình cao | Quần âu, kaki, chino, áo phối được nhiều kiểu | `voice-nang-dong` |
| 116 | [Mặc thử theo chiều cao / size](approaches/116-mac-thu-theo-chieu-cao.md) | Hook cầm giơ các bản sản phẩm (3 độ dài) trước người; thân đứng yên một khung, nhảy cắt qua các bộ mặc thử; nói rõ cao bao nhiêu mặc số mấy. | Cao | Quần jean/kaki có nhiều độ dài, đồ nhiều size | `voice-nang-dong` |
| 117 | [Tay xoay sản phẩm ↔ cảnh mang thật](approaches/117-tay-xoay-va-canh-mang.md) | Không lộ mặt: tay xoay sản phẩm khoe từng mặt (mũi, đế, lót) xen đều với cảnh chân mang đi/đứng; nhịp đều ~3,6 s. | Trung bình | Giày, dép, túi, đồng hồ — đồ cầm xoay được và mang lên người | `voice-quy-ong` |
| 118 | [Người nói cầm sản phẩm + ảnh đời thật](approaches/118-nguoi-noi-cam-sp-anh-that.md) | Người nói cầm sản phẩm ngang ngực kể chuyện riêng/dịp quan trọng; chèn cận chi tiết và 1–2 ảnh/cảnh đời thật (đám cưới, đi làm) làm bằng chứng. | Trung bình cao | Giày, túi, đồng hồ, đồ đi sự kiện | `voice-nang-dong` |
| 119 | [Thương hiệu: xoè màu rồi sờ chất liệu](approaches/119-thuong-hieu-xoe-mau-so-chat.md) | Mở bằng các màu xếp xoè + tiêu đề hãng/tên sản phẩm; toàn bộ thân là tay sờ, kéo, gập vải cận cảnh, hoà tan 0,3–0,5 s; logo góc, dải chữ chạy, kết logo. | Thấp | Quần kaki, quần âu, áo polo, sơ mi của thương hiệu | `voice-quy-ong` |
| 120 | [Thương hiệu: mở hộp rồi soi chất](approaches/120-thuong-hieu-mo-hop.md) | Mở bằng hộp thương hiệu đóng → mở nắp → sản phẩm gấp trong hộp + tiêu đề; rồi tay lấy ra soi đường ly, chất vải, khuy, logo thêu. | Thấp | Quần âu, sơ mi, đồ có hộp đẹp / làm quà | `voice-quy-ong` |
| 121 | [Thương hiệu: thẻ tên hộp trắng + soi điểm nhấn](approaches/121-thuong-hieu-the-ten.md) | Tiêu đề kiểu thẻ tên: tên hãng chữ khít dần + [hộp trắng 'ÁO POLO'] + chữ ánh kim tên dòng; thân soi điểm nhấn thiết kế (cổ, logo thêu) cận sát. | Thấp | Áo polo, áo thun, đồ có dòng/collection riêng | `voice-quy-ong` |
| 122 | [Không lời: chú thích tính năng góc dưới](approaches/122-khong-loi-chu-thich-tinh-nang.md) | Chỉ nhạc + hình; mỗi khối tính năng một chú thích nhỏ góc dưới-trái (tiêu đề + 2 ý cách nhau '•'); cảnh dài 9–16 s chuyển động chậm, hoà tan. | Thấp | Áo polo, sơ mi, đồ có nhiều công nghệ vải | `voice-quy-ong` |
