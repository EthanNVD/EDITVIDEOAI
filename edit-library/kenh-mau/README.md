# Thư viện cách dựng theo KÊNH MẪU (ưu tiên)

Học từ @ducthuanreview (review cá nhân, người thật nói) và @macarthur.men (thương hiệu quý ông, có lời /
không lời). Phân tích gốc: `mau/kenh/*/phan-tich.md`. Đây là thư viện **mặc định**: `tools/variety.py` bốc ở đây
với xác suất `uu_tien_kenh_mau` trong `playbook/thu-vien.json` (mặc định 0,9); thư viện 54 cách cũ
(`edit-library/README.md`, kiểu affiliate nhiều hiệu ứng) chỉ còn là dự phòng.

Quy ước tên file: `…-thoai.md` chỉ dùng cho video **có thoại**; `…-khong-loi.md` chỉ cho video **không thoại**;
còn lại dùng được cả hai.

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

- **Logo hãng** góc trên trái cả video (`logo.png` trong thư mục sản phẩm, x 60 y 300, rộng ~190).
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
