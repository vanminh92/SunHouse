# SunHouse — Hệ thống quản lý kinh doanh tại cửa hàng Điện máy Xanh

Đồ án môn **Phân tích thiết kế hướng đối tượng** — Khoa Công nghệ thông tin, Trường Đại học Sư phạm TP.HCM.

## 1. Giới thiệu

SunHouse là dự án hệ thống quản lý kinh doanh nội bộ tại cửa hàng điện máy. Hệ thống hỗ trợ các nghiệp vụ bán hàng, quản lý sản phẩm và khách hàng, quản lý kho, giao hàng, bảo hành, báo cáo và phân quyền người dùng.

Dự án được phát triển dựa trên báo cáo phân tích thiết kế của nhóm SunHouse. Báo cáo, đặc tả Use Case, sơ đồ UML, mô hình dữ liệu quan hệ và bản thiết kế giao diện là căn cứ chính để triển khai hệ thống.

**Trạng thái:** Giai đoạn khởi tạo; chưa triển khai mã nguồn chức năng.

## 2. Thành viên

| STT | Họ và tên | Nhiệm vụ triển khai |
| --- | --- | --- |
| 1 | Võ Văn Minh |  |
| 2 | Hồ Minh Sang |  |
| 3 | Trần Minh Quân |  |
| 4 | Trịnh Phương Nam |  |
| 5 | Nguyễn Huỳnh Ngọc Nhân |  |

Giảng viên hướng dẫn: TS. Nguyễn Văn Thịnh.

## 3. Phạm vi chức năng

Hệ thống gồm 15 Use Case theo báo cáo của nhóm.

| Mã | Tên chức năng | Trạng thái |
| --- | --- | --- |
| UC01 | Tra cứu sản phẩm | Chưa thực hiện |
| UC02 | Lập hóa đơn | Chưa thực hiện |
| UC03 | Kiểm tra tồn kho | Chưa thực hiện |
| UC04 | Nhập kho | Chưa thực hiện |
| UC05 | Xác nhận giao hàng | Chưa thực hiện |
| UC06 | Xem báo cáo | Chưa thực hiện |
| UC07 | Quản lý tài khoản và phân quyền | Chưa thực hiện |
| UC08 | Quản lý khách hàng | Chưa thực hiện |
| UC09 | Quản lý sản phẩm | Chưa thực hiện |
| UC10 | Tiếp nhận bảo hành | Chưa thực hiện |
| UC11 | Cập nhật và trả bảo hành | Chưa thực hiện |
| UC12 | Kiểm kê và điều chỉnh tồn | Chưa thực hiện |
| UC13 | Đăng nhập | Chưa thực hiện |
| UC14 | Tra cứu và đối chiếu hóa đơn | Chưa thực hiện |
| UC15 | Tra cứu tiến độ bảo hành | Chưa thực hiện |

Mọi chức năng phải tuân thủ đặc tả nghiệp vụ và quyền truy cập tương ứng trong báo cáo.

## 4. Kiến trúc dự kiến

Dự án được định hướng theo mô hình ba lớp:

| Lớp | Trách nhiệm |
| --- | --- |
| Presentation Layer | Hiển thị giao diện, tiếp nhận thao tác và phản hồi cho người dùng. |
| Business Logic Layer | Xử lý nghiệp vụ, kiểm tra dữ liệu và thực thi quy tắc hệ thống. |
| Data Access Layer | Truy cập, truy vấn và cập nhật dữ liệu. |

Luồng phụ thuộc dự kiến: Presentation → Business Logic → Data Access → Database.

### Công nghệ sử dụng

| Thành phần | Công nghệ |
| --- | --- |
| Ngôn ngữ lập trình | Chờ thống nhất |
| Giao diện | Chờ thống nhất |
| Xử lý nghiệp vụ | Chờ thống nhất |
| Hệ quản trị cơ sở dữ liệu | Chờ thống nhất |
| Kiểm thử | Chờ thống nhất |
| Quản lý phiên bản | Git |

Nhóm cần thống nhất công nghệ trước khi cài đặt thư viện, cấu hình môi trường hoặc bắt đầu viết mã nguồn.

## 5. Cấu trúc thư mục dự kiến

```text
SunHouse/
├── README.md
├── AGENTS.md
├── .gitignore
├── docs/
│   ├── requirements/
│   ├── use-cases/
│   ├── uml/
│   ├── database/
│   ├── ui-design/
│   └── reports/
├── src/
│   ├── presentation/
│   ├── business/
│   └── data-access/
├── tests/
│   ├── unit/
│   └── integration/
├── assets/
└── scripts/
```

| Thư mục / Tệp | Mục đích |
| --- | --- |
| `README.md` | Giới thiệu, phạm vi và hướng dẫn phối hợp phát triển dự án. |
| `AGENTS.md` | Quy định làm việc dành cho trợ lý AI. |
| `docs/requirements/` | Yêu cầu hệ thống và quy tắc nghiệp vụ. |
| `docs/use-cases/` | Đặc tả 15 Use Case. |
| `docs/uml/` | Các sơ đồ phân tích và thiết kế UML. |
| `docs/database/` | Mô hình dữ liệu quan hệ và ràng buộc toàn vẹn. |
| `docs/ui-design/` | Mẫu thiết kế giao diện. |
| `docs/reports/` | Báo cáo chính thức và tài liệu tham chiếu. |
| `src/presentation/` | Mã nguồn lớp giao diện. |
| `src/business/` | Mã nguồn lớp xử lý nghiệp vụ. |
| `src/data-access/` | Mã nguồn lớp truy cập dữ liệu. |
| `tests/` | Kiểm thử đơn vị và kiểm thử tích hợp. |
| `assets/` | Tài nguyên dùng chung của hệ thống. |
| `scripts/` | Các tập lệnh hỗ trợ thiết lập hoặc vận hành về sau. |

Cấu trúc trên là đề xuất khởi tạo và có thể được tinh chỉnh sau khi nhóm thống nhất công nghệ. Không thay đổi cấu trúc nghiệp vụ đã được duyệt. Có thể dùng tệp `.gitkeep` trong các thư mục trống cần được lưu trên Git.

## 6. Quy trình làm việc nhóm

### Quản lý công việc

- Tạo Issue cho từng chức năng hoặc nhiệm vụ, kèm mã Use Case nếu có.
- Thành viên chỉ bắt đầu triển khai sau khi được phân công và thống nhất phạm vi.
- Đọc đặc tả Use Case, sơ đồ lớp, sơ đồ tuần tự và thiết kế cơ sở dữ liệu liên quan trước khi lập trình.
- Cập nhật trạng thái công việc và báo cáo vướng mắc trên Issue.

### Quy ước nhánh Git (đề xuất)

| Nhánh | Mục đích |
| --- | --- |
| `main` | Phiên bản ổn định đã được kiểm tra. |
| `develop` | Tích hợp công việc của các thành viên. |
| `feature/ucXX-ten-chuc-nang` | Phát triển một Use Case. |
| `fix/ten-loi` | Sửa lỗi. |
| `docs/ten-tai-lieu` | Cập nhật tài liệu. |

Ví dụ tên nhánh: `feature/uc13-dang-nhap`.

Các thành viên không đẩy trực tiếp mã nguồn lên `main`. Thay vào đó, tạo nhánh riêng từ `develop`, thực hiện công việc, tự kiểm tra và gửi Pull Request để nhóm xem xét trước khi hợp nhất.

### Quy ước commit

Sử dụng thông điệp commit ngắn gọn, mô tả đúng nội dung thay đổi.

- `docs: update project README`
- `feat(UC13): implement authentication`
- `fix(UC02): correct invoice validation`
- `test(UC03): add inventory test cases`

Đây chỉ là ví dụ quy ước; chưa xác nhận bất kỳ chức năng nào đã được triển khai.

### Tiêu chí hoàn thành một chức năng

- Đáp ứng đặc tả Use Case và các luồng xử lý tương ứng.
- Tuân thủ mô hình dữ liệu và quy tắc nghiệp vụ.
- Không gây ảnh hưởng ngoài phạm vi chức năng được giao.
- Có kết quả kiểm thử cho luồng chính và các trường hợp ngoại lệ phù hợp.
- Được thành viên khác xem xét trước khi hợp nhất.

## 7. Nguyên tắc phát triển

1. Lấy báo cáo đã được thống nhất của nhóm làm nguồn tham chiếu chính.
2. Giữ nguyên 15 Use Case; không tự ý mở rộng phạm vi.
3. Không tự ý thêm hoặc thay đổi thực thể, thuộc tính, quan hệ, ràng buộc hay bội số trong thiết kế.
4. Nếu phát hiện mâu thuẫn giữa đặc tả Use Case, sơ đồ UML và mô hình dữ liệu, ghi nhận vấn đề và thống nhất cách xử lý trước khi sửa.
5. Chỉ thực hiện công việc thuộc phạm vi được giao; trao đổi trước khi thay đổi thành phần dùng chung.
6. Không đưa mật khẩu, token, khóa API, dữ liệu cá nhân thật hoặc cấu hình bí mật vào Git.
7. Duy trì tài liệu đồng bộ với các quyết định kỹ thuật đã được nhóm phê duyệt.

## 8. Lộ trình phát triển

| Giai đoạn | Nội dung | Trạng thái |
| --- | --- | --- |
| 01 | Khởi tạo cấu trúc dự án và tài liệu | Đang chuẩn bị |
| 02 | Thống nhất công nghệ, kiến trúc và phân công | Chưa thực hiện |
| 03 | Chuẩn bị cơ sở dữ liệu và các thành phần dùng chung | Chưa thực hiện |
| 04 | Phát triển các Use Case | Chưa thực hiện |
| 05 | Tích hợp giao diện và xử lý nghiệp vụ | Chưa thực hiện |
| 06 | Kiểm thử, sửa lỗi và hoàn thiện tài liệu | Chưa thực hiện |
| 07 | Chuẩn bị bản demo và bàn giao | Chưa thực hiện |

## 9. Hướng dẫn bắt đầu

Ở giai đoạn hiện tại, mỗi thành viên cần:

1. Đọc README và báo cáo phân tích thiết kế hệ thống.
2. Thống nhất công nghệ, cấu trúc mã nguồn và quy ước Git với nhóm.
3. Nhận nhiệm vụ, xác định Use Case và tài liệu liên quan.
4. Phối hợp xác nhận các thành phần dùng chung trước khi lập trình.

Hướng dẫn cài đặt môi trường, cấu hình cơ sở dữ liệu, chạy ứng dụng và chạy kiểm thử sẽ được bổ sung sau khi công nghệ được thống nhất. Hiện tại chưa có ứng dụng để chạy.

## 10. Tài liệu tham chiếu

- Bản báo cáo đồ án **[Lần 4] Nhom5_SunHouse.docx**, và các bản cập nhật được nhóm thống nhất.
- Chương 2: Phân tích hệ thống — Use Case, đặc tả, mô hình hóa nghiệp vụ và sơ đồ lớp mức phân tích.
- Chương 3: Thiết kế hệ thống — cơ sở dữ liệu, giao diện, sơ đồ lớp mức thiết kế và thiết kế chức năng.

Chỉ bổ sung các bản tài liệu được phép chia sẻ vào thư mục `docs/`.

---

**SunHouse — Nhóm 5 | Phân tích thiết kế hướng đối tượng | 2026**
