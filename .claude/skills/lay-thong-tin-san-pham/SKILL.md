---
name: lay-thong-tin-san-pham
description: Lấy thông tin sản phẩm từ link bán hàng (TikTok Shop vt.tiktok.com / tiktok.com/view/product, và các trang có thẻ og như Shopee, Lazada, website shop) — một hoặc nhiều link, hoặc file chứa link. Mỗi sản phẩm được tạo một thư mục riêng gồm file thông tin chi tiết và 1 ảnh sản phẩm làm dẫn chứng. Dùng skill này bất cứ khi nào người dùng gửi link sản phẩm / link TikTok Shop / file danh sách link và muốn lấy tên, thông tin, đặc điểm, ảnh sản phẩm, kể cả khi họ chỉ dán link mà không nói gì thêm, hoặc nói "lấy info sản phẩm", "tạo thư mục sản phẩm", "chuẩn bị tư liệu sản phẩm để làm video".
---

# Lấy thông tin sản phẩm từ link

Mục tiêu: từ link (hoặc file chứa link), mỗi sản phẩm có một thư mục:

```
SanPham/
└── 01_<Ten_San_Pham_Khong_Dau>/
    ├── anh_san_pham.jpg          # 1 ảnh dẫn chứng, ảnh gốc độ phân giải cao nhất lấy được
    ├── meta.json                 # dữ liệu thô do script ghi (dùng để chống trùng)
    └── thong_tin_san_pham.md     # thông tin chi tiết, do bạn viết
```

Thư mục gốc mặc định là `SanPham` trong thư mục làm việc hiện tại, trừ khi người dùng chỉ định nơi khác.

## Bước 0 — Sản phẩm đã có thì KHÔNG làm lại (shop 04/12/2026)

Trong dự án EDITVIDEOAI, mở `SanPham/DANH-SACH.md` (bảng mọi sản phẩm đã làm: ảnh, tên, link) trước. Link thuộc
sản phẩm đã có thư mục — trùng link gốc, link sản phẩm, một link trong `link_khac` của `meta.json`, hoặc trùng mã
sản phẩm — thì dùng luôn thư mục đó: **không chạy lại script, không xem lại ảnh, không viết lại
`thong_tin_san_pham.md`**. Lệnh `make.py lay-sp` / `make.py lo` tự làm việc này (hàm `lay_link`): chỉ link mới mới
được mở mạng; link rút gọn khác của sản phẩm cũ được ghi vào `link_khac` để lần sau nhận ra ngay. Chỉ làm lại khi
người dùng bảo rõ (vd "cập nhật giá sản phẩm 05").

## Bước 1 — Chạy script lấy tên + ảnh

Script làm phần cố định: tách link từ đầu vào, bỏ link trùng, đi theo redirect của link rút gọn, đọc tên + ảnh, tải ảnh gốc, tạo thư mục, ghi `meta.json`. Truyền nguyên các link và/hoặc đường dẫn file (txt, csv, md…) mà người dùng đưa:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<thư mục skill>\scripts\fetch_products.ps1" -OutDir "<cwd>\SanPham" "<link hoặc file 1>" "<link hoặc file 2>" ...
```

Nếu file chứa link là .xlsx / .docx / .pdf, tự đọc file đó để lấy link rồi truyền link vào script, vì script chỉ đọc file văn bản thuần.

Script in ra JSON, mỗi link một mục, với trường `status`:

| status | Ý nghĩa | Việc cần làm |
|---|---|---|
| `ok` | Đã tạo thư mục, có tên (và thường có ảnh) | Sang bước 2 |
| `da_co` | Sản phẩm đã có thư mục từ trước (trùng product_id) | Không làm lại; báo cho người dùng biết |
| `thieu_thong_tin` | Không đọc được tên/ảnh (thường do captcha/đăng nhập) | Xem "Khi script không lấy được" |
| `link_video` | Link video TikTok, không phải link sản phẩm | Xem "Khi script không lấy được" |
| `loi` | Lỗi mạng / đầu vào không có link | Báo lỗi, chạy lại nếu là lỗi mạng |

Vì sao làm vậy: với TikTok Shop, link rút gọn redirect sang `tiktok.com/view/product/<id>?...&og_info={title,image}`, sau đó trang thật bắt đăng nhập + captcha. Script bắt `og_info` ngay ở bước redirect nên lấy được tên đầy đủ và ảnh bìa chính thức mà không cần đăng nhập. Với ảnh ibyteimg, script đổi hậu tố `~tplv-xxx-resize-webp:260:260` thành `~tplv-xxx-origin-jpeg.jpeg` để tải ảnh gốc (~1254px) thay vì ảnh thu nhỏ.

## Bước 2 — Đọc ảnh và viết `thong_tin_san_pham.md`

Với mỗi thư mục `ok`: đọc `meta.json` và **xem ảnh** `anh_san_pham.*` (dùng Read). Ảnh bìa sản phẩm trên sàn thường là infographic ghi sẵn đặc điểm (chất liệu, màu, tính năng, phụ kiện…), đây là nguồn chi tiết chính bên cạnh tên sản phẩm.

Có thể tìm thêm trên web (tên thương hiệu + tên sản phẩm) để đối chiếu, nhưng chỉ ghi thông tin tìm được khi nó chắc chắn đúng là sản phẩm này. Nếu không tìm được trang khớp thì ghi rõ là không có.

Nguyên tắc: thông tin này dùng để làm nội dung bán hàng, nên một chi tiết sai (giá, chất liệu, thành phần) gây hại hơn là để trống. Chỉ ghi những gì thấy trong tên, ảnh hoặc nguồn đã xác minh. Những gì không lấy được (giá, size, đánh giá, đã bán, tên shop…) thì liệt kê ở mục "Chưa lấy được" thay vì đoán.

Dùng đúng khung sau:

```markdown
# <Tên rút gọn dễ đọc> (<mã nếu có>)

**Tên đầy đủ trên <nền tảng>:**
<title nguyên văn>

| Mục | Thông tin |
|---|---|
| Thương hiệu | ... |
| Loại sản phẩm | ... |
| Mã mẫu | ... (nếu có) |
| Nền tảng bán | ... |
| Product ID | ... |
| Link chia sẻ gốc | <input_url> |
| Link sản phẩm | <product_url> |

## Đặc điểm chi tiết

- **<Nhóm đặc điểm>:** ... (gạch đầu dòng theo nhóm: chất liệu, thiết kế, tính năng, màu sắc/phân loại, kích thước, phụ kiện… tùy loại sản phẩm)
- **Ưu điểm nổi bật (theo ảnh):** ...

## Ảnh dẫn chứng

![Ảnh sản phẩm](anh_san_pham.jpg)

`anh_san_pham.jpg` (<rộng>×<cao>): <ảnh thể hiện những gì, dùng làm dẫn chứng cho đặc điểm nào>.

## Chưa lấy được

<các trường không lấy được và lý do>

*Nguồn: <data_source trong meta.json> + nội dung ảnh<, + nguồn web nếu có>. Ngày lấy: <dd/mm/yyyy>.*
```

Viết bằng tiếng Việt có dấu. Kích thước ảnh lấy bằng:
`Add-Type -AssemblyName System.Drawing; $i=[System.Drawing.Image]::FromFile("<ảnh>"); "$($i.Width)x$($i.Height)"; $i.Dispose()`

## Khi script không lấy được

- **`thieu_thong_tin` (captcha/đăng nhập):** thử mở link trong trình duyệt tích hợp (built-in browser). Người dùng có thể đã đăng nhập ở đó. Nếu trang hiện thông tin thì lấy tên, giá, ảnh từ trang, tự tạo thư mục theo cùng quy ước (`NN_<slug>` nối tiếp số lớn nhất hiện có) và ghi `meta.json` với các trường như script. Gặp captcha thì không tự giải: báo người dùng tự giải hoặc đăng nhập, rồi tiếp tục.
- **`link_video`:** một video có thể gắn nhiều sản phẩm. Mở video trong trình duyệt tích hợp để xem giỏ hàng / thẻ sản phẩm. Nếu thấy link sản phẩm thì chạy lại script với các link đó (mỗi sản phẩm một thư mục). Nếu không xem được thì báo người dùng gửi link sản phẩm (nút "Chia sẻ" trên trang sản phẩm).

## Báo cáo cho người dùng

Kết thúc bằng tóm tắt ngắn: bao nhiêu link, bao nhiêu sản phẩm mới, đường dẫn từng thư mục (dạng link markdown), sản phẩm nào đã có sẵn, link nào lỗi kèm lý do, và các trường chung chưa lấy được (ví dụ giá, vì captcha).
