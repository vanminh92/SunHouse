/* ============================================================================
   Dữ liệu mẫu cho SunHouse_DienMayXanh (chạy an toàn nhiều lần - idempotent)
   Mật khẩu mặc định cho 4 tài khoản demo: 123456 (SHA-256)
   ============================================================================ */
USE [SunHouse_DienMayXanh];
GO
SET NOCOUNT ON;
GO

-- 1. Nhân viên (4 vai trò theo thiết kế)
IF NOT EXISTS (SELECT 1 FROM dbo.NhanVien WHERE maNV = N'NV01')
    INSERT INTO dbo.NhanVien (maNV, hoTen, vaiTro) VALUES (N'NV01', N'Nguyễn Minh Anh', N'Nhân viên bán hàng');
IF NOT EXISTS (SELECT 1 FROM dbo.NhanVien WHERE maNV = N'NV02')
    INSERT INTO dbo.NhanVien (maNV, hoTen, vaiTro) VALUES (N'NV02', N'Trần Quốc Huy', N'Nhân viên kho');
IF NOT EXISTS (SELECT 1 FROM dbo.NhanVien WHERE maNV = N'NV03')
    INSERT INTO dbo.NhanVien (maNV, hoTen, vaiTro) VALUES (N'NV03', N'Lê Thu Hà', N'Nhân viên dịch vụ');
IF NOT EXISTS (SELECT 1 FROM dbo.NhanVien WHERE maNV = N'NV04')
    INSERT INTO dbo.NhanVien (maNV, hoTen, vaiTro) VALUES (N'NV04', N'Phạm Hoàng Nam', N'Quản lý cửa hàng');

-- 2. Tài khoản (SHA-256 của '123456' = 64 ký tự, thỏa LEN >= 20)
DECLARE @pw NVARCHAR(255) = N'8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92';

IF NOT EXISTS (SELECT 1 FROM dbo.TaiKhoan WHERE tenDangNhap = N'banhang')
    INSERT INTO dbo.TaiKhoan (tenDangNhap, matKhauBam, trangThai, maNV) VALUES (N'banhang', @pw, N'Hoạt động', N'NV01');
IF NOT EXISTS (SELECT 1 FROM dbo.TaiKhoan WHERE tenDangNhap = N'kho')
    INSERT INTO dbo.TaiKhoan (tenDangNhap, matKhauBam, trangThai, maNV) VALUES (N'kho', @pw, N'Hoạt động', N'NV02');
IF NOT EXISTS (SELECT 1 FROM dbo.TaiKhoan WHERE tenDangNhap = N'dichvu')
    INSERT INTO dbo.TaiKhoan (tenDangNhap, matKhauBam, trangThai, maNV) VALUES (N'dichvu', @pw, N'Hoạt động', N'NV03');
IF NOT EXISTS (SELECT 1 FROM dbo.TaiKhoan WHERE tenDangNhap = N'quanly')
    INSERT INTO dbo.TaiKhoan (tenDangNhap, matKhauBam, trangThai, maNV) VALUES (N'quanly', @pw, N'Hoạt động', N'NV04');

-- 3. Sản phẩm (Trigger trg_SanPham_TaoTon tự tạo dòng TonKho tương ứng)
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP001')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP001', N'Nồi cơm điện SUNHOUSE SHD8602', N'Nồi cơm điện', N'1.8 L · 700 W', 890000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 25 WHERE maSP = N'SP001';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP002')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP002', N'Bếp từ SUNHOUSE SHD6800', N'Bếp điện', N'2000 W · Mặt kính', 1290000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 18 WHERE maSP = N'SP002';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP003')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP003', N'Ấm siêu tốc SUNHOUSE SHD1182', N'Ấm đun', N'1.8 L · 1500 W', 329000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 32 WHERE maSP = N'SP003';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP004')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP004', N'Máy xay sinh tố SUNHOUSE SHD5112', N'Máy xay', N'1.2 L · 350 W', 679000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 12 WHERE maSP = N'SP004';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP005')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP005', N'Nồi chiên không dầu SUNHOUSE SHD4026', N'Nồi chiên', N'6 L · 1700 W', 1990000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 8 WHERE maSP = N'SP005';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP006')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP006', N'Quạt điều hòa SUNHOUSE SHD7727', N'Quạt', NULL, 2890000, N'Đang bán');
    UPDATE dbo.TonKho SET soLuongTon = 0 WHERE maSP = N'SP006';
END
IF NOT EXISTS (SELECT 1 FROM dbo.SanPham WHERE maSP = N'SP007')
BEGIN
    INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai)
    VALUES (N'SP007', N'Bếp hồng ngoại SUNHOUSE SHD6011', N'Bếp điện', N'2000 W', 799000, N'Ngừng bán');
    UPDATE dbo.TonKho SET soLuongTon = 5 WHERE maSP = N'SP007';
END

-- 4. Khách hàng
IF NOT EXISTS (SELECT 1 FROM dbo.KhachHang WHERE maKH = N'KH001')
    INSERT INTO dbo.KhachHang (maKH, hoTen, soDienThoai, diaChi) VALUES (N'KH001', N'Nguyễn Văn An', N'0901234567', N'TP. Hồ Chí Minh');
IF NOT EXISTS (SELECT 1 FROM dbo.KhachHang WHERE maKH = N'KH002')
    INSERT INTO dbo.KhachHang (maKH, hoTen, soDienThoai, diaChi) VALUES (N'KH002', N'Trần Thị Lan', N'0912345678', N'TP. Hồ Chí Minh');

-- 5. Nhà cung cấp
IF NOT EXISTS (SELECT 1 FROM dbo.NhaCungCap WHERE maNCC = N'NCC01')
    INSERT INTO dbo.NhaCungCap (maNCC, tenNCC) VALUES (N'NCC01', N'Công ty CP Tập đoàn SUNHOUSE');
IF NOT EXISTS (SELECT 1 FROM dbo.NhaCungCap WHERE maNCC = N'NCC02')
    INSERT INTO dbo.NhaCungCap (maNCC, tenNCC) VALUES (N'NCC02', N'Tổng kho Điện máy Miền Nam');

-- 6. Đơn vị bảo hành
IF NOT EXISTS (SELECT 1 FROM dbo.DonViBaoHanh WHERE maDV = N'TTBH01')
    INSERT INTO dbo.DonViBaoHanh (maDV, tenDV) VALUES (N'TTBH01', N'Trung tâm Bảo hành SUNHOUSE TP.HCM');
IF NOT EXISTS (SELECT 1 FROM dbo.DonViBaoHanh WHERE maDV = N'TTBH02')
    INSERT INTO dbo.DonViBaoHanh (maDV, tenDV) VALUES (N'TTBH02', N'Trạm Bảo hành Ủy quyền Khu Đông');

-- 7. Hóa đơn hoàn tất mẫu HD0001 (tạo qua usp_HoanTatHoaDon để sinh sẵn PhieuXuat PX-HD0001)
IF NOT EXISTS (SELECT 1 FROM dbo.HoaDon WHERE maHD = N'HD0001')
BEGIN
    INSERT INTO dbo.HoaDon (maHD, tongTien, trangThai, maNV, maKH)
    VALUES (N'HD0001', 890000, N'Nháp', N'NV01', N'KH001');

    INSERT INTO dbo.CTHoaDon (maHD, maSP, soLuong, donGiaBan)
    VALUES (N'HD0001', N'SP001', 1, 890000);

    INSERT INTO dbo.ThanhToan (maHD, soTien, hinhThuc, trangThai)
    VALUES (N'HD0001', 890000, N'Tiền mặt', N'Đã thanh toán');

    EXEC dbo.usp_HoanTatHoaDon @tenDangNhap = N'banhang', @maHD = N'HD0001';
END
GO

SELECT N'Đã nạp dữ liệu mẫu thành công!' AS KetQua;
SELECT maSP, tenSP, giaBan, soLuongTon, trangThai FROM dbo.vw_TonKho ORDER BY maSP;
GO
