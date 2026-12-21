/*
*/
USE master;
GO
IF DB_ID(N'SunHouse_DienMayXanh') IS NULL
    EXEC(N'CREATE DATABASE [SunHouse_DienMayXanh]');
GO
USE [SunHouse_DienMayXanh];
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
GO
IF EXISTS (SELECT 1 FROM sys.tables WHERE schema_id = SCHEMA_ID(N'dbo')
    AND name IN (N'NhanVien',N'TaiKhoan',N'KhachHang',N'SanPham',N'TonKho',
     N'HoaDon',N'CTHoaDon',N'ThanhToan',N'PhieuXuat',N'NhaCungCap',N'PhieuNhap',
     N'CTPhieuNhap',N'BienBanKiemKe',N'CTKiemKe',N'DonViBaoHanh',N'PhieuBaoHanh',N'LichSuBaoHanh'))
BEGIN
    PRINT N'Database đã có bảng của đồ án. Bỏ qua script để không ghi đè.';
    SET NOEXEC ON;
END;
GO
-- Khi cài đã có schema, dùng migration riêng; NOEXEC bỏ qua các batch phía dưới.

-- 01-05. Người dùng, khách hàng, sản phẩm, tồn kho.
CREATE TABLE dbo.NhanVien (
    maNV NVARCHAR(30) NOT NULL CONSTRAINT PK_NhanVien PRIMARY KEY,
    hoTen NVARCHAR(150) NOT NULL,
    vaiTro NVARCHAR(40) NOT NULL,
    CONSTRAINT CK_NhanVien_VaiTro CHECK (vaiTro IN
      (N'Nhân viên bán hàng',N'Nhân viên kho',N'Nhân viên dịch vụ',N'Quản lý cửa hàng'))
);
CREATE TABLE dbo.TaiKhoan (
    tenDangNhap NVARCHAR(80) NOT NULL CONSTRAINT PK_TaiKhoan PRIMARY KEY,
    matKhauBam NVARCHAR(255) NOT NULL,
    trangThai NVARCHAR(20) NOT NULL CONSTRAINT DF_TaiKhoan_TrangThai DEFAULT N'Hoạt động',
    maNV NVARCHAR(30) NOT NULL CONSTRAINT UQ_TaiKhoan_maNV UNIQUE,
    CONSTRAINT FK_TaiKhoan_NhanVien FOREIGN KEY (maNV) REFERENCES dbo.NhanVien(maNV),
    CONSTRAINT CK_TaiKhoan_TrangThai CHECK (trangThai IN (N'Hoạt động',N'Khóa')),
    CONSTRAINT CK_TaiKhoan_MatKhauBam CHECK (LEN(matKhauBam) >= 20)
);
CREATE TABLE dbo.KhachHang (
    maKH NVARCHAR(40) NOT NULL CONSTRAINT PK_KhachHang PRIMARY KEY
      CONSTRAINT DF_KhachHang_maKH DEFAULT CONVERT(NVARCHAR(36), NEWID()),
    hoTen NVARCHAR(150) NULL,
    soDienThoai NVARCHAR(20) NULL,
    diaChi NVARCHAR(255) NULL
);
CREATE TABLE dbo.SanPham (
    maSP NVARCHAR(30) NOT NULL CONSTRAINT PK_SanPham PRIMARY KEY,
    tenSP NVARCHAR(200) NOT NULL,
    nhomHang NVARCHAR(100) NOT NULL,
    thongSo NVARCHAR(MAX) NULL,
    giaBan DECIMAL(19,2) NOT NULL,
    trangThai NVARCHAR(20) NOT NULL CONSTRAINT DF_SanPham_TrangThai DEFAULT N'Đang bán',
    CONSTRAINT CK_SanPham_GiaBan CHECK (giaBan >= 0),
    CONSTRAINT CK_SanPham_TrangThai CHECK (trangThai IN (N'Đang bán',N'Ngừng bán'))
);
CREATE TABLE dbo.TonKho (
    maSP NVARCHAR(30) NOT NULL CONSTRAINT PK_TonKho PRIMARY KEY,
    maKho NVARCHAR(30) NOT NULL CONSTRAINT DF_TonKho_maKho DEFAULT N'KHO01',
    soLuongTon INT NOT NULL CONSTRAINT DF_TonKho_soLuongTon DEFAULT 0,
    khoaKiemKe BIT NOT NULL CONSTRAINT DF_TonKho_khoaKiemKe DEFAULT 0,
    CONSTRAINT FK_TonKho_SanPham FOREIGN KEY (maSP) REFERENCES dbo.SanPham(maSP),
    CONSTRAINT CK_TonKho_SoLuong CHECK (soLuongTon >= 0)
);

-- 06-09. Bán hàng và giao hàng.
CREATE TABLE dbo.HoaDon (
    maHD NVARCHAR(40) NOT NULL CONSTRAINT PK_HoaDon PRIMARY KEY
      CONSTRAINT DF_HoaDon_maHD DEFAULT CONVERT(NVARCHAR(36), NEWID()),
    ngayLap DATETIME2(0) NOT NULL CONSTRAINT DF_HoaDon_NgayLap DEFAULT SYSDATETIME(),
    tongTien DECIMAL(19,2) NOT NULL CONSTRAINT DF_HoaDon_TongTien DEFAULT 0,
    trangThai NVARCHAR(20) NOT NULL CONSTRAINT DF_HoaDon_TrangThai DEFAULT N'Nháp',
    maNV NVARCHAR(30) NOT NULL,
    maKH NVARCHAR(40) NULL,
    CONSTRAINT FK_HoaDon_NhanVien FOREIGN KEY (maNV) REFERENCES dbo.NhanVien(maNV),
    CONSTRAINT FK_HoaDon_KhachHang FOREIGN KEY (maKH) REFERENCES dbo.KhachHang(maKH),
    CONSTRAINT CK_HoaDon_TongTien CHECK (tongTien >= 0),
    CONSTRAINT CK_HoaDon_TrangThai CHECK (trangThai IN (N'Nháp',N'Hoàn tất',N'Hủy'))
);
CREATE TABLE dbo.CTHoaDon (
    maHD NVARCHAR(40) NOT NULL,
    maSP NVARCHAR(30) NOT NULL,
    soLuong INT NOT NULL,
    donGiaBan DECIMAL(19,2) NOT NULL,
    CONSTRAINT PK_CTHoaDon PRIMARY KEY (maHD,maSP),
    CONSTRAINT FK_CTHoaDon_HoaDon FOREIGN KEY (maHD) REFERENCES dbo.HoaDon(maHD),
    CONSTRAINT FK_CTHoaDon_SanPham FOREIGN KEY (maSP) REFERENCES dbo.SanPham(maSP),
    CONSTRAINT CK_CTHoaDon_SoLuong CHECK (soLuong > 0),
    CONSTRAINT CK_CTHoaDon_DonGia CHECK (donGiaBan >= 0)
);
CREATE TABLE dbo.ThanhToan (
    maHD NVARCHAR(40) NOT NULL CONSTRAINT PK_ThanhToan PRIMARY KEY,
    soTien DECIMAL(19,2) NOT NULL,
    hinhThuc NVARCHAR(50) NOT NULL,
    trangThai NVARCHAR(30) NOT NULL CONSTRAINT DF_ThanhToan_TrangThai DEFAULT N'Chưa xác nhận',
    CONSTRAINT FK_ThanhToan_HoaDon FOREIGN KEY (maHD) REFERENCES dbo.HoaDon(maHD),
    CONSTRAINT CK_ThanhToan_SoTien CHECK (soTien >= 0),
    CONSTRAINT CK_ThanhToan_TrangThai CHECK (trangThai IN (N'Chưa xác nhận',N'Đã thanh toán'))
);
CREATE TABLE dbo.PhieuXuat (
    maPX NVARCHAR(50) NOT NULL CONSTRAINT PK_PhieuXuat PRIMARY KEY,
    trangThaiGiao NVARCHAR(20) NOT NULL CONSTRAINT DF_PhieuXuat_TrangThai DEFAULT N'Chờ giao',
    nguoiNhan NVARCHAR(150) NULL,
    ngayGiao DATETIME2(0) NULL,
    maHD NVARCHAR(40) NOT NULL CONSTRAINT UQ_PhieuXuat_maHD UNIQUE,
    CONSTRAINT FK_PhieuXuat_HoaDon FOREIGN KEY (maHD) REFERENCES dbo.HoaDon(maHD),
    CONSTRAINT CK_PhieuXuat_TrangThai CHECK (
     (trangThaiGiao=N'Chờ giao' AND ngayGiao IS NULL) OR
     (trangThaiGiao=N'Đã giao' AND ngayGiao IS NOT NULL AND nguoiNhan IS NOT NULL AND LEN(LTRIM(RTRIM(nguoiNhan)))>0))
);

-- 10-12. Nhập kho.
CREATE TABLE dbo.NhaCungCap (
    maNCC NVARCHAR(30) NOT NULL CONSTRAINT PK_NhaCungCap PRIMARY KEY,
    tenNCC NVARCHAR(200) NOT NULL
);
CREATE TABLE dbo.PhieuNhap (
    maPN NVARCHAR(40) NOT NULL CONSTRAINT PK_PhieuNhap PRIMARY KEY,
    ngayNhap DATETIME2(0) NOT NULL CONSTRAINT DF_PhieuNhap_NgayNhap DEFAULT SYSDATETIME(),
    soChungTu NVARCHAR(100) NOT NULL,
    trangThai NVARCHAR(25) NOT NULL CONSTRAINT DF_PhieuNhap_TrangThai DEFAULT N'Chờ xác nhận',
    maNCC NVARCHAR(30) NOT NULL,
    CONSTRAINT FK_PhieuNhap_NhaCungCap FOREIGN KEY (maNCC) REFERENCES dbo.NhaCungCap(maNCC),
    CONSTRAINT UQ_PhieuNhap_ChungTu UNIQUE (maNCC,soChungTu),
    CONSTRAINT CK_PhieuNhap_TrangThai CHECK (trangThai IN (N'Chờ xác nhận',N'Đã xác nhận',N'Hủy'))
);
CREATE TABLE dbo.CTPhieuNhap (
    maPN NVARCHAR(40) NOT NULL,
    maSP NVARCHAR(30) NOT NULL,
    soLuongSo INT NOT NULL, -- giữ đúng ERD; số lượng thực nhận hợp lệ
    donGiaNhap DECIMAL(19,2) NOT NULL,
    CONSTRAINT PK_CTPhieuNhap PRIMARY KEY (maPN,maSP),
    CONSTRAINT FK_CTPhieuNhap_PhieuNhap FOREIGN KEY (maPN) REFERENCES dbo.PhieuNhap(maPN),
    CONSTRAINT FK_CTPhieuNhap_SanPham FOREIGN KEY (maSP) REFERENCES dbo.SanPham(maSP),
    CONSTRAINT CK_CTPhieuNhap_SoLuong CHECK (soLuongSo > 0),
    CONSTRAINT CK_CTPhieuNhap_DonGia CHECK (donGiaNhap >= 0)
);

-- 13-14. Kiểm kê.
CREATE TABLE dbo.BienBanKiemKe (
    maBB NVARCHAR(40) NOT NULL CONSTRAINT PK_BienBanKiemKe PRIMARY KEY,
    ngayKiemKe DATETIME2(0) NOT NULL CONSTRAINT DF_BienBanKiemKe_Ngay DEFAULT SYSDATETIME(),
    lyDo NVARCHAR(500) NULL,
    nguoiLap NVARCHAR(30) NOT NULL,
    nguoiDuyet NVARCHAR(30) NULL,
    trangThai NVARCHAR(30) NOT NULL CONSTRAINT DF_BienBanKiemKe_TrangThai DEFAULT N'Đang kiểm kê',
    CONSTRAINT FK_BienBanKiemKe_NguoiLap FOREIGN KEY (nguoiLap) REFERENCES dbo.NhanVien(maNV),
    CONSTRAINT FK_BienBanKiemKe_NguoiDuyet FOREIGN KEY (nguoiDuyet) REFERENCES dbo.NhanVien(maNV),
    CONSTRAINT CK_BienBanKiemKe_TrangThai CHECK (trangThai IN (N'Đang kiểm kê',N'Chờ duyệt',N'Đã duyệt',N'Từ chối',N'Đã áp dụng')),
    CONSTRAINT CK_BienBanKiemKe_Duyet CHECK (nguoiDuyet IS NULL OR nguoiDuyet <> nguoiLap),
    CONSTRAINT CK_BienBanKiemKe_NguoiDuyet CHECK (trangThai NOT IN (N'Đã duyệt',N'Đã áp dụng',N'Từ chối') OR nguoiDuyet IS NOT NULL)
);
CREATE TABLE dbo.CTKiemKe (
    maBB NVARCHAR(40) NOT NULL,
    maSP NVARCHAR(30) NOT NULL,
    soLuongSo INT NOT NULL,
    soLuongThucTe INT NOT NULL,
    chenhLech INT NOT NULL,
    CONSTRAINT PK_CTKiemKe PRIMARY KEY (maBB,maSP),
    CONSTRAINT FK_CTKiemKe_BienBan FOREIGN KEY (maBB) REFERENCES dbo.BienBanKiemKe(maBB),
    CONSTRAINT FK_CTKiemKe_SanPham FOREIGN KEY (maSP) REFERENCES dbo.SanPham(maSP),
    CONSTRAINT CK_CTKiemKe_SoLuong CHECK (soLuongSo >= 0 AND soLuongThucTe >= 0),
    CONSTRAINT CK_CTKiemKe_ChenhLech CHECK (chenhLech = soLuongThucTe - soLuongSo)
);

-- 15-17. Bảo hành.
CREATE TABLE dbo.DonViBaoHanh (
    maDV NVARCHAR(30) NOT NULL CONSTRAINT PK_DonViBaoHanh PRIMARY KEY,
    tenDV NVARCHAR(200) NOT NULL
);
CREATE TABLE dbo.PhieuBaoHanh (
    maPBH NVARCHAR(40) NOT NULL CONSTRAINT PK_PhieuBaoHanh PRIMARY KEY,
    moTaLoi NVARCHAR(1000) NOT NULL,
    serial NVARCHAR(100) NULL,
    trangThai NVARCHAR(30) NOT NULL CONSTRAINT DF_PhieuBaoHanh_TrangThai DEFAULT N'Đã tiếp nhận',
    ngayHen DATETIME2(0) NULL,
    ngayTra DATETIME2(0) NULL,
    thongTinLienHe NVARCHAR(255) NOT NULL,
    maHD NVARCHAR(40) NOT NULL,
    maSP NVARCHAR(30) NOT NULL,
    maDV NVARCHAR(30) NULL,
    CONSTRAINT FK_PhieuBaoHanh_CTHoaDon FOREIGN KEY (maHD,maSP) REFERENCES dbo.CTHoaDon(maHD,maSP),
    CONSTRAINT FK_PhieuBaoHanh_DonVi FOREIGN KEY (maDV) REFERENCES dbo.DonViBaoHanh(maDV),
    CONSTRAINT CK_PhieuBaoHanh_TrangThai CHECK (trangThai IN (N'Đã tiếp nhận',N'Đang xác minh',N'Đã bàn giao',N'Có kết quả',N'Đã trả')),
    CONSTRAINT CK_PhieuBaoHanh_NgayTra CHECK (
       (trangThai=N'Đã trả' AND ngayTra IS NOT NULL) OR
       (trangThai<>N'Đã trả' AND ngayTra IS NULL))
);
CREATE TABLE dbo.LichSuBaoHanh (
    maLS BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_LichSuBaoHanh PRIMARY KEY,
    maPBH NVARCHAR(40) NOT NULL,
    thoiDiem DATETIME2(0) NOT NULL CONSTRAINT DF_LichSuBaoHanh_ThoiDiem DEFAULT SYSDATETIME(),
    noiDung NVARCHAR(1000) NOT NULL,
    canCu NVARCHAR(1000) NOT NULL,
    nguoiThucHien NVARCHAR(30) NOT NULL,
    CONSTRAINT FK_LichSuBaoHanh_Phieu FOREIGN KEY (maPBH) REFERENCES dbo.PhieuBaoHanh(maPBH),
    CONSTRAINT FK_LichSuBaoHanh_NhanVien FOREIGN KEY (nguoiThucHien) REFERENCES dbo.NhanVien(maNV)
);
GO
-- Chỉ mục hỗ trợ 15 Use Case, không đổi ERD.
CREATE INDEX IX_KhachHang_SDT ON dbo.KhachHang(soDienThoai);
CREATE INDEX IX_SanPham_NhomHang ON dbo.SanPham(nhomHang);
CREATE INDEX IX_HoaDon_TrangThai_NgayLap ON dbo.HoaDon(trangThai,ngayLap);
CREATE INDEX IX_HoaDon_maKH ON dbo.HoaDon(maKH);
CREATE INDEX IX_CTHoaDon_maSP ON dbo.CTHoaDon(maSP);
CREATE INDEX IX_CTPhieuNhap_maSP ON dbo.CTPhieuNhap(maSP);
CREATE INDEX IX_CTKiemKe_maSP ON dbo.CTKiemKe(maSP);
CREATE INDEX IX_PhieuBaoHanh_HoaDon ON dbo.PhieuBaoHanh(maHD,maSP);
CREATE INDEX IX_PhieuBaoHanh_Serial ON dbo.PhieuBaoHanh(serial);
CREATE INDEX IX_LichSuBaoHanh_Phieu_ThoiDiem ON dbo.LichSuBaoHanh(maPBH,thoiDiem,maLS);
GO
-- Khởi tạo tồn 0 cho mỗi sản phẩm, không cho giá bán thay đổi chứng từ cũ.
CREATE TRIGGER dbo.trg_SanPham_TaoTon ON dbo.SanPham AFTER INSERT AS
BEGIN
    SET NOCOUNT ON;
    INSERT dbo.TonKho(maSP) SELECT maSP FROM inserted;
END;
GO
-- Không thay đổi chi tiết/thu tiền của chứng từ đã hoàn tất hoặc đã hủy.
CREATE TRIGGER dbo.trg_CTHoaDon_BaoToan ON dbo.CTHoaDon AFTER INSERT, UPDATE, DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1 FROM dbo.HoaDon h WITH (UPDLOCK,HOLDLOCK)
        JOIN (SELECT maHD FROM inserted UNION SELECT maHD FROM deleted) d ON d.maHD=h.maHD
        WHERE h.trangThai<>N'Nháp')
        THROW 50001,N'Chỉ được sửa chi tiết hóa đơn nháp.',1;
END;
GO
CREATE TRIGGER dbo.trg_ThanhToan_BaoToan ON dbo.ThanhToan AFTER INSERT, UPDATE, DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1 FROM dbo.HoaDon h WITH (UPDLOCK,HOLDLOCK)
        JOIN (SELECT maHD FROM inserted UNION SELECT maHD FROM deleted) d ON d.maHD=h.maHD
        WHERE h.trangThai<>N'Nháp')
        THROW 50002,N'Không được sửa thanh toán của hóa đơn đã khóa.',1;
END;
GO
-- 3.2.2.2-3.2.2.5: mọi lần chuyển Nháp -> Hoàn tất kiểm tra và trừ tồn đúng một lần.
-- Trigger nằm trong transaction của câu UPDATE; lỗi sẽ rollback toàn bộ thao tác.
CREATE TRIGGER dbo.trg_HoaDon_HoanTat ON dbo.HoaDon AFTER INSERT, UPDATE, DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1 FROM deleted WHERE trangThai IN (N'Hoàn tất',N'Hủy'))
        THROW 50003,N'Không được sửa/xóa hóa đơn đã khóa.',1;
    IF EXISTS (SELECT 1 FROM inserted i LEFT JOIN deleted d ON d.maHD=i.maHD
        WHERE i.trangThai<>N'Nháp' AND d.maHD IS NULL)
        THROW 50004,N'Hóa đơn mới phải ở trạng thái Nháp.',1;
    IF EXISTS (SELECT 1 FROM inserted i JOIN deleted d ON d.maHD=i.maHD
        WHERE i.trangThai=N'Hoàn tất' AND d.trangThai<>N'Nháp')
        THROW 50005,N'Chuyển trạng thái hóa đơn không hợp lệ.',1;
    IF NOT EXISTS (SELECT 1 FROM inserted WHERE trangThai=N'Hoàn tất') RETURN;
    IF (SELECT COUNT(*) FROM inserted)<>1
        THROW 50006,N'Hoàn tất từng hóa đơn trong một giao dịch.',1;
    DECLARE @maHD NVARCHAR(40), @tong DECIMAL(19,2);
    SELECT @maHD=maHD,@tong=tongTien FROM inserted WHERE trangThai=N'Hoàn tất';
    IF NOT EXISTS(SELECT 1 FROM dbo.CTHoaDon WITH (UPDLOCK,HOLDLOCK) WHERE maHD=@maHD)
        THROW 50007,N'Hóa đơn phải có ít nhất một dòng hàng.',1;
    IF @tong<>(SELECT SUM(CONVERT(DECIMAL(38,2),soLuong)*donGiaBan) FROM dbo.CTHoaDon WHERE maHD=@maHD)
        THROW 50008,N'Tổng tiền không khớp chi tiết hóa đơn.',1;
    IF NOT EXISTS(SELECT 1 FROM dbo.ThanhToan WITH (UPDLOCK,HOLDLOCK)
        WHERE maHD=@maHD AND soTien=@tong AND trangThai=N'Đã thanh toán')
        THROW 50009,N'Chưa xác nhận thanh toán đủ.',1;
    IF EXISTS(SELECT 1 FROM dbo.CTHoaDon c
        JOIN dbo.SanPham s WITH (UPDLOCK,HOLDLOCK) ON c.maSP=s.maSP
        LEFT JOIN dbo.TonKho k WITH (UPDLOCK,HOLDLOCK) ON c.maSP=k.maSP
        WHERE c.maHD=@maHD AND (s.trangThai<>N'Đang bán' OR k.maSP IS NULL OR k.khoaKiemKe=1 OR k.soLuongTon<c.soLuong))
        THROW 50010,N'Sản phẩm ngừng bán, thiếu tồn hoặc đang khóa kiểm kê.',1;
    UPDATE k SET soLuongTon=k.soLuongTon-c.soLuong
        FROM dbo.TonKho k JOIN dbo.CTHoaDon c ON c.maSP=k.maSP WHERE c.maHD=@maHD;
    INSERT dbo.PhieuXuat(maPX,maHD) VALUES (N'PX-'+@maHD,@maHD);
END;
GO
CREATE TRIGGER dbo.trg_PhieuXuat_GiaoHang ON dbo.PhieuXuat AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted d LEFT JOIN inserted i ON i.maPX=d.maPX
        WHERE i.maPX IS NULL OR d.trangThaiGiao=N'Đã giao' OR i.maHD<>d.maHD)
        THROW 50011,N'Không xóa, đổi hóa đơn hoặc sửa phiếu đã giao.',1;
    IF EXISTS(SELECT 1 FROM inserted i JOIN dbo.HoaDon h ON h.maHD=i.maHD WHERE h.trangThai<>N'Hoàn tất')
        THROW 50012,N'Phiếu xuất phải thuộc hóa đơn hoàn tất.',1;
    IF EXISTS(SELECT 1 FROM inserted i LEFT JOIN deleted d ON i.maPX=d.maPX
        WHERE d.maPX IS NULL AND i.trangThaiGiao<>N'Chờ giao')
        THROW 50013,N'Phiếu mới phải chờ giao.',1;
    -- Tuyệt đối không giảm TonKho tại UC05.
END;
GO
CREATE TRIGGER dbo.trg_CTPhieuNhap_BaoToan ON dbo.CTPhieuNhap AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM dbo.PhieuNhap p WITH (UPDLOCK,HOLDLOCK)
        JOIN (SELECT maPN FROM inserted UNION SELECT maPN FROM deleted) d ON d.maPN=p.maPN
        WHERE p.trangThai<>N'Chờ xác nhận')
        THROW 50014,N'Chỉ được chỉnh sửa phiếu nhập chưa xác nhận.',1;
END;
GO
-- Nhập kho chỉ tăng tồn khi chuyển Chờ xác nhận -> Đã xác nhận.
CREATE TRIGGER dbo.trg_PhieuNhap_XacNhan ON dbo.PhieuNhap AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted WHERE trangThai<>N'Chờ xác nhận')
        THROW 50015,N'Phiếu nhập đã khóa không được sửa/xóa.',1;
    IF EXISTS(SELECT 1 FROM inserted i LEFT JOIN deleted d ON i.maPN=d.maPN WHERE i.trangThai<>N'Chờ xác nhận' AND d.maPN IS NULL)
        THROW 50016,N'Phiếu nhập mới phải chờ xác nhận.',1;
    IF NOT EXISTS(SELECT 1 FROM inserted WHERE trangThai=N'Đã xác nhận') RETURN;
    IF (SELECT COUNT(*) FROM inserted)<>1 THROW 50017,N'Xác nhận từng phiếu nhập.',1;
    DECLARE @maPN NVARCHAR(40);
    SELECT @maPN=maPN FROM inserted WHERE trangThai=N'Đã xác nhận';
    IF NOT EXISTS(SELECT 1 FROM dbo.CTPhieuNhap WITH (UPDLOCK,HOLDLOCK) WHERE maPN=@maPN)
        THROW 50018,N'Phiếu nhập chưa có hàng thực nhận.',1;
    IF EXISTS(SELECT 1 FROM dbo.CTPhieuNhap c
        LEFT JOIN dbo.TonKho k WITH (UPDLOCK,HOLDLOCK) ON k.maSP=c.maSP
        WHERE c.maPN=@maPN AND (k.maSP IS NULL OR k.khoaKiemKe=1))
        THROW 50019,N'Hàng chưa có tồn kho hoặc đang kiểm kê.',1;
    UPDATE k SET soLuongTon=k.soLuongTon+c.soLuongSo
        FROM dbo.TonKho k JOIN dbo.CTPhieuNhap c ON c.maSP=k.maSP WHERE c.maPN=@maPN;
END;
GO
-- Phân quyền nghiệp vụ: chỉ truyền tài khoản đã được FastAPI xác thực.
CREATE PROCEDURE dbo.usp_KiemTraQuyen
    @tenDangNhap NVARCHAR(80), @vaiTro NVARCHAR(40), @maNV NVARCHAR(30) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @maNV=NULL;
    SELECT @maNV=n.maNV FROM dbo.TaiKhoan t JOIN dbo.NhanVien n ON n.maNV=t.maNV
      WHERE t.tenDangNhap=@tenDangNhap AND t.trangThai=N'Hoạt động' AND n.vaiTro=@vaiTro;
    IF @maNV IS NULL THROW 50020,N'Tài khoản không hoạt động hoặc không đúng quyền.',1;
END;
GO
CREATE PROCEDURE dbo.usp_HoanTatHoaDon @tenDangNhap NVARCHAR(80), @maHD NVARCHAR(40)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên bán hàng',@nv OUTPUT;
      IF NOT EXISTS(SELECT 1 FROM dbo.HoaDon WITH(UPDLOCK,HOLDLOCK) WHERE maHD=@maHD AND maNV=@nv AND trangThai=N'Nháp')
          THROW 50021,N'Hóa đơn không phải nháp của nhân viên này hoặc đã hoàn tất.',1;
      UPDATE dbo.HoaDon SET tongTien=COALESCE((SELECT SUM(CONVERT(DECIMAL(38,2),soLuong)*donGiaBan) FROM dbo.CTHoaDon WHERE maHD=@maHD),0),
          trangThai=N'Hoàn tất' WHERE maHD=@maHD;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE PROCEDURE dbo.usp_XacNhanNhapKho @tenDangNhap NVARCHAR(80), @maPN NVARCHAR(40)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên kho',@nv OUTPUT;
      UPDATE dbo.PhieuNhap SET trangThai=N'Đã xác nhận' WHERE maPN=@maPN AND trangThai=N'Chờ xác nhận';
      IF @@ROWCOUNT<>1 THROW 50022,N'Phiếu nhập không tồn tại hoặc đã xử lý.',1;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE PROCEDURE dbo.usp_XacNhanGiaoHang @tenDangNhap NVARCHAR(80), @maPX NVARCHAR(50), @nguoiNhan NVARCHAR(150)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên kho',@nv OUTPUT;
      UPDATE dbo.PhieuXuat SET trangThaiGiao=N'Đã giao',nguoiNhan=@nguoiNhan,ngayGiao=SYSDATETIME()
        WHERE maPX=@maPX AND trangThaiGiao=N'Chờ giao';
      IF @@ROWCOUNT<>1 THROW 50023,N'Phiếu không ở trạng thái chờ giao.',1;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
-- UC12: bảng tham số chứa danh sách sản phẩm và lượng kiểm đếm (không phải bảng ERD).
CREATE TYPE dbo.DanhSachKiemKe AS TABLE (
    maSP NVARCHAR(30) NOT NULL PRIMARY KEY,
    soLuongThucTe INT NOT NULL CHECK (soLuongThucTe>=0)
);
GO
-- Bước 1: khóa biến động TRƯỚC KHI nhân viên đếm hàng.
CREATE TYPE dbo.PhamViKiemKe AS TABLE (maSP NVARCHAR(30) NOT NULL PRIMARY KEY);
GO
CREATE PROCEDURE dbo.usp_BatDauKiemKe
    @tenDangNhap NVARCHAR(80), @maBB NVARCHAR(40), @phamVi dbo.PhamViKiemKe READONLY
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên kho',@nv OUTPUT;
      IF NOT EXISTS(SELECT 1 FROM @phamVi) THROW 50024,N'Phải có sản phẩm kiểm kê.',1;
      IF EXISTS(SELECT 1 FROM @phamVi d LEFT JOIN dbo.TonKho k WITH(UPDLOCK,HOLDLOCK) ON d.maSP=k.maSP
          WHERE k.maSP IS NULL OR k.khoaKiemKe=1)
        THROW 50025,N'Sản phẩm không tồn tại hoặc thuộc đợt kiểm kê khác.',1;
      INSERT dbo.BienBanKiemKe(maBB,nguoiLap) VALUES (@maBB,@nv);
      -- Giá trị tạm, phải gọi usp_LapBienBanKiemKe để ghi kết quả đếm thực tế.
      INSERT dbo.CTKiemKe(maBB,maSP,soLuongSo,soLuongThucTe,chenhLech)
        SELECT @maBB,d.maSP,k.soLuongTon,k.soLuongTon,0
          FROM @phamVi d JOIN dbo.TonKho k ON k.maSP=d.maSP;
      UPDATE k SET khoaKiemKe=1 FROM dbo.TonKho k JOIN @phamVi d ON k.maSP=d.maSP;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
-- Bước 2: sau khi đếm, nhập đầy đủ số thực tế và lập biên bản chờ duyệt.
CREATE PROCEDURE dbo.usp_LapBienBanKiemKe
    @tenDangNhap NVARCHAR(80), @maBB NVARCHAR(40), @lyDo NVARCHAR(500),
    @ds dbo.DanhSachKiemKe READONLY
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên kho',@nv OUTPUT;
      IF NOT EXISTS(SELECT 1 FROM dbo.BienBanKiemKe WITH(UPDLOCK,HOLDLOCK)
         WHERE maBB=@maBB AND nguoiLap=@nv AND trangThai=N'Đang kiểm kê')
        THROW 50051,N'Chưa bắt đầu kiểm kê hoặc không đúng người lập.',1;
      IF EXISTS(SELECT maSP FROM @ds EXCEPT SELECT maSP FROM dbo.CTKiemKe WHERE maBB=@maBB)
      OR EXISTS(SELECT maSP FROM dbo.CTKiemKe WHERE maBB=@maBB EXCEPT SELECT maSP FROM @ds)
        THROW 50052,N'Danh sách kiểm đếm phải khớp phạm vi đã khóa.',1;
      IF EXISTS(SELECT 1 FROM @ds d JOIN dbo.CTKiemKe c ON c.maSP=d.maSP AND c.maBB=@maBB WHERE d.soLuongThucTe<>c.soLuongSo)
         AND NULLIF(LTRIM(RTRIM(@lyDo)),N'') IS NULL
        THROW 50026,N'Phải ghi lý do chênh lệch.',1;
      UPDATE c SET soLuongThucTe=d.soLuongThucTe,chenhLech=d.soLuongThucTe-c.soLuongSo
        FROM dbo.CTKiemKe c JOIN @ds d ON c.maSP=d.maSP WHERE c.maBB=@maBB;
      UPDATE dbo.BienBanKiemKe SET lyDo=@lyDo,trangThai=N'Chờ duyệt' WHERE maBB=@maBB;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE TRIGGER dbo.trg_CTKiemKe_BaoToan ON dbo.CTKiemKe AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT 1 FROM dbo.BienBanKiemKe b WITH(UPDLOCK,HOLDLOCK)
      JOIN (SELECT maBB FROM inserted UNION SELECT maBB FROM deleted) d ON d.maBB=b.maBB
      WHERE b.trangThai<>N'Đang kiểm kê')
      THROW 50027,N'Chỉ sửa chi tiết trong khi đang kiểm kê.',1;
END;
GO
CREATE TRIGGER dbo.trg_BienBanKiemKe_TrangThai ON dbo.BienBanKiemKe AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted d LEFT JOIN inserted i ON i.maBB=d.maBB WHERE i.maBB IS NULL)
      THROW 50028,N'Không xóa trực tiếp biên bản kiểm kê.',1;
    IF EXISTS(SELECT 1 FROM inserted i LEFT JOIN deleted d ON i.maBB=d.maBB
      WHERE (d.maBB IS NULL AND i.trangThai<>N'Đang kiểm kê')
         OR (d.maBB IS NOT NULL AND NOT (
           (d.trangThai=N'Đang kiểm kê' AND i.trangThai IN(N'Chờ duyệt',N'Từ chối'))
           OR (d.trangThai=N'Chờ duyệt' AND i.trangThai IN(N'Đã duyệt',N'Từ chối'))
           OR (d.trangThai=N'Đã duyệt' AND i.trangThai=N'Đã áp dụng'))))
      THROW 50029,N'Trình tự kiểm kê không hợp lệ.',1;
    IF EXISTS(SELECT 1 FROM inserted i JOIN deleted d ON i.maBB=d.maBB
           WHERE i.nguoiLap<>d.nguoiLap OR i.ngayKiemKe<>d.ngayKiemKe
           OR (d.trangThai=N'Đã duyệt' AND (i.nguoiDuyet<>d.nguoiDuyet OR ISNULL(i.lyDo,N'')<>ISNULL(d.lyDo,N''))))
      THROW 50030,N'Không được thay đổi thông tin biên bản đã lập/duyệt.',1;
    IF EXISTS(SELECT 1 FROM inserted WHERE trangThai IN(N'Đã duyệt',N'Đã áp dụng',N'Từ chối'))
    BEGIN
      IF (SELECT COUNT(*) FROM inserted)<>1 THROW 50031,N'Xử lý từng biên bản.',1;
      DECLARE @bb NVARCHAR(40),@tt NVARCHAR(30);
      SELECT @bb=maBB,@tt=trangThai FROM inserted;
      IF NOT EXISTS(SELECT 1 FROM dbo.CTKiemKe WITH(UPDLOCK,HOLDLOCK) WHERE maBB=@bb)
        THROW 50032,N'Biên bản không có chi tiết.',1;
      IF @tt<>N'Từ chối' AND EXISTS(SELECT 1 FROM dbo.CTKiemKe c
        LEFT JOIN dbo.TonKho k WITH(UPDLOCK,HOLDLOCK) ON k.maSP=c.maSP
        WHERE c.maBB=@bb AND (k.maSP IS NULL OR k.khoaKiemKe=0 OR k.soLuongTon<>c.soLuongSo))
        THROW 50033,N'Tồn đã thay đổi hoặc chưa khóa; phải kiểm kê lại.',1;
      IF @tt=N'Đã áp dụng'
        UPDATE k SET soLuongTon=c.soLuongThucTe,khoaKiemKe=0
          FROM dbo.TonKho k JOIN dbo.CTKiemKe c ON c.maSP=k.maSP WHERE c.maBB=@bb;
      IF @tt=N'Từ chối'
        UPDATE k SET khoaKiemKe=0 FROM dbo.TonKho k JOIN dbo.CTKiemKe c ON c.maSP=k.maSP WHERE c.maBB=@bb;
    END
END;
GO
CREATE PROCEDURE dbo.usp_DuyetKiemKe
    @tenDangNhap NVARCHAR(80),@maBB NVARCHAR(40),@chapNhan BIT
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Quản lý cửa hàng',@nv OUTPUT;
      IF @chapNhan IS NULL THROW 50034,N'Phải chọn duyệt hoặc từ chối.',1;
      UPDATE dbo.BienBanKiemKe SET nguoiDuyet=@nv,trangThai=CASE WHEN @chapNhan=1 THEN N'Đã duyệt' ELSE N'Từ chối' END
        WHERE maBB=@maBB AND (trangThai=N'Chờ duyệt' OR (@chapNhan=0 AND trangThai=N'Đang kiểm kê')) AND nguoiLap<>@nv;
      IF @@ROWCOUNT<>1 THROW 50035,N'Biên bản không hợp lệ, đã xử lý hoặc người lập tự duyệt.',1;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE PROCEDURE dbo.usp_ApDungKiemKe @tenDangNhap NVARCHAR(80),@maBB NVARCHAR(40)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên kho',@nv OUTPUT;
      UPDATE dbo.BienBanKiemKe SET trangThai=N'Đã áp dụng' WHERE maBB=@maBB AND trangThai=N'Đã duyệt';
      IF @@ROWCOUNT<>1 THROW 50036,N'Biên bản chưa duyệt hoặc đã áp dụng.',1;
      -- Ghi thời điểm và người áp dụng vào audit log FastAPI: ERD không có cột đó.
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO

-- 3.2.2.7: bảo hành chỉ liên kết đúng dòng hóa đơn đã hoàn tất.
-- Mọi thao tác tạo/cập nhật phiếu phải gọi thủ tục bên dưới để ghi lịch sử trong transaction.
CREATE TRIGGER dbo.trg_PhieuBaoHanh_KiemTra ON dbo.PhieuBaoHanh AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted d LEFT JOIN inserted i ON d.maPBH=i.maPBH
      WHERE i.maPBH IS NULL OR d.trangThai=N'Đã trả' OR i.maHD<>d.maHD OR i.maSP<>d.maSP)
      THROW 50037,N'Không xóa phiếu, sửa phiếu đã trả hoặc đổi căn cứ mua hàng.',1;
    IF EXISTS(SELECT 1 FROM inserted i JOIN dbo.HoaDon h ON h.maHD=i.maHD
      WHERE h.trangThai<>N'Hoàn tất')
      THROW 50038,N'Hồ sơ bảo hành phải có hóa đơn hoàn tất.',1;
    IF EXISTS(SELECT 1 FROM inserted i LEFT JOIN deleted d ON d.maPBH=i.maPBH
      WHERE d.maPBH IS NULL AND i.trangThai<>N'Đã tiếp nhận')
      THROW 50039,N'Phiếu mới phải Đã tiếp nhận.',1;
    IF EXISTS(SELECT 1 FROM inserted i JOIN deleted d ON d.maPBH=i.maPBH
      WHERE NOT ((d.trangThai IN(N'Đã tiếp nhận',N'Đang xác minh') AND i.trangThai IN(N'Đang xác minh',N'Đã bàn giao'))
          OR (d.trangThai=N'Đã bàn giao' AND i.trangThai=N'Có kết quả')
          OR (d.trangThai=N'Có kết quả' AND i.trangThai=N'Đã trả')))
      THROW 50040,N'Không được bỏ qua bước xử lý bảo hành.',1;
    IF EXISTS(SELECT 1 FROM inserted i WHERE i.trangThai IN(N'Đã bàn giao',N'Có kết quả',N'Đã trả') AND i.maDV IS NULL)
      THROW 50041,N'Phải xác định đơn vị bảo hành khi bàn giao.',1;
    IF EXISTS(SELECT 1 FROM inserted i JOIN dbo.PhieuBaoHanh p WITH(UPDLOCK,HOLDLOCK)
         ON i.serial=p.serial AND i.maSP=p.maSP AND i.maPBH<>p.maPBH
         WHERE NULLIF(i.serial,N'') IS NOT NULL AND i.trangThai<>N'Đã trả' AND p.trangThai<>N'Đã trả')
      THROW 50042,N'Đã có phiếu bảo hành mở cho sản phẩm/serial này.',1;
END;
GO
CREATE TRIGGER dbo.trg_LichSuBaoHanh_BaoToan ON dbo.LichSuBaoHanh AFTER UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted) THROW 50043,N'Lịch sử bảo hành chỉ được ghi thêm.',1;
END;
GO
CREATE PROCEDURE dbo.usp_TiepNhanBaoHanh
    @tenDangNhap NVARCHAR(80), @maPBH NVARCHAR(40), @maHD NVARCHAR(40), @maSP NVARCHAR(30),
    @moTaLoi NVARCHAR(1000), @thongTinLienHe NVARCHAR(255), @canCu NVARCHAR(1000),
    @daXacMinhDieuKien BIT, @serial NVARCHAR(100)=NULL, @maDV NVARCHAR(30)=NULL,
    @ngayHen DATETIME2(0)=NULL
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên dịch vụ',@nv OUTPUT;
      IF ISNULL(@daXacMinhDieuKien,0)<>1 OR NULLIF(LTRIM(RTRIM(@canCu)),N'') IS NULL
        OR NULLIF(LTRIM(RTRIM(@thongTinLienHe)),N'') IS NULL OR NULLIF(LTRIM(RTRIM(@moTaLoi)),N'') IS NULL
        THROW 50044,N'Chưa xác minh điều kiện bảo hành hoặc thiếu thông tin/căn cứ.',1;
      INSERT dbo.PhieuBaoHanh(maPBH,moTaLoi,serial,ngayHen,thongTinLienHe,maHD,maSP,maDV)
        VALUES(@maPBH,@moTaLoi,@serial,@ngayHen,@thongTinLienHe,@maHD,@maSP,@maDV);
      INSERT dbo.LichSuBaoHanh(maPBH,noiDung,canCu,nguoiThucHien)
        VALUES(@maPBH,N'Đã tiếp nhận',@canCu,@nv);
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE PROCEDURE dbo.usp_CapNhatBaoHanh
    @tenDangNhap NVARCHAR(80), @maPBH NVARCHAR(40), @trangThaiMoi NVARCHAR(30),
    @noiDung NVARCHAR(900), @canCu NVARCHAR(1000), @daXacMinh BIT, @maDV NVARCHAR(30)=NULL,
    @ngayHen DATETIME2(0)=NULL
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Nhân viên dịch vụ',@nv OUTPUT;
      IF NULLIF(LTRIM(RTRIM(@canCu)),N'') IS NULL OR NULLIF(LTRIM(RTRIM(@noiDung)),N'') IS NULL
        OR (@trangThaiMoi<>N'Đang xác minh' AND ISNULL(@daXacMinh,0)<>1)
        THROW 50045,N'Phải nhập căn cứ và xác minh trước khi chuyển trạng thái.',1;
      UPDATE dbo.PhieuBaoHanh SET trangThai=@trangThaiMoi,maDV=COALESCE(@maDV,maDV),
        ngayHen=COALESCE(@ngayHen,ngayHen),ngayTra=CASE WHEN @trangThaiMoi=N'Đã trả' THEN SYSDATETIME() ELSE NULL END
        WHERE maPBH=@maPBH AND trangThai<>N'Đã trả';
      IF @@ROWCOUNT<>1 THROW 50046,N'Phiếu không tồn tại hoặc đã trả.',1;
      INSERT dbo.LichSuBaoHanh(maPBH,noiDung,canCu,nguoiThucHien)
        VALUES(@maPBH,CONCAT(@trangThaiMoi,N': ',@noiDung),@canCu,@nv);
      -- Bảo hành không tác động tồn hàng có thể bán.
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO

-- UC07: không khóa/hạ quyền quản lý đang hoạt động cuối cùng.
CREATE TRIGGER dbo.trg_TaiKhoan_QuanLyCuoi ON dbo.TaiKhoan AFTER UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted d JOIN dbo.NhanVien n ON n.maNV=d.maNV
          WHERE n.vaiTro=N'Quản lý cửa hàng' AND d.trangThai=N'Hoạt động')
       AND NOT EXISTS(SELECT 1 FROM dbo.TaiKhoan t WITH(UPDLOCK,HOLDLOCK)
          JOIN dbo.NhanVien n WITH(UPDLOCK,HOLDLOCK) ON n.maNV=t.maNV
          WHERE t.trangThai=N'Hoạt động' AND n.vaiTro=N'Quản lý cửa hàng')
      THROW 50047,N'Không khóa hoặc xóa tài khoản quản lý hoạt động cuối cùng.',1;
END;
GO
CREATE TRIGGER dbo.trg_NhanVien_QuanLyCuoi ON dbo.NhanVien AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM deleted d JOIN inserted i ON i.maNV=d.maNV
       JOIN dbo.TaiKhoan t ON t.maNV=i.maNV WHERE d.vaiTro=N'Quản lý cửa hàng' AND i.vaiTro<>d.vaiTro AND t.trangThai=N'Hoạt động')
       AND NOT EXISTS(SELECT 1 FROM dbo.TaiKhoan t WITH(UPDLOCK,HOLDLOCK)
          JOIN dbo.NhanVien n WITH(UPDLOCK,HOLDLOCK) ON n.maNV=t.maNV
          WHERE t.trangThai=N'Hoạt động' AND n.vaiTro=N'Quản lý cửa hàng')
      THROW 50048,N'Không được hạ quyền quản lý hoạt động cuối cùng.',1;
END;
GO
CREATE PROCEDURE dbo.usp_CapNhatGiaBan
    @tenDangNhap NVARCHAR(80),@maSP NVARCHAR(30),@giaBan DECIMAL(19,2)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Quản lý cửa hàng',@nv OUTPUT;
      UPDATE dbo.SanPham SET giaBan=@giaBan WHERE maSP=@maSP;
      IF @@ROWCOUNT<>1 THROW 50049,N'Không tìm thấy sản phẩm.',1;
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO
CREATE PROCEDURE dbo.usp_CapNhatQuyenTaiKhoan
    @tenDangNhap NVARCHAR(80),@taiKhoanDich NVARCHAR(80),@vaiTroMoi NVARCHAR(40),@trangThaiMoi NVARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @nv NVARCHAR(30),@nvDich NVARCHAR(30);
    BEGIN TRY
      BEGIN TRAN;
      EXEC dbo.usp_KiemTraQuyen @tenDangNhap,N'Quản lý cửa hàng',@nv OUTPUT;
      SELECT @nvDich=maNV FROM dbo.TaiKhoan WITH(UPDLOCK,HOLDLOCK) WHERE tenDangNhap=@taiKhoanDich;
      IF @nvDich IS NULL THROW 50050,N'Tài khoản đích không tồn tại.',1;
      UPDATE dbo.NhanVien SET vaiTro=@vaiTroMoi WHERE maNV=@nvDich;
      UPDATE dbo.TaiKhoan SET trangThai=@trangThaiMoi WHERE tenDangNhap=@taiKhoanDich;
      -- FastAPI ghi audit người thực hiện, thời điểm và nội dung thay đổi.
      COMMIT;
    END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; THROW; END CATCH;
END;
GO

-- UC01, UC03, UC06, UC14, UC15: view hỗ trợ tra cứu/báo cáo, lọc vai trò tại API.
CREATE VIEW dbo.vw_TonKho AS
SELECT s.maSP,s.tenSP,s.nhomHang,s.thongSo,s.giaBan,s.trangThai,k.maKho,k.soLuongTon,k.khoaKiemKe,
       CASE WHEN s.trangThai=N'Đang bán' AND k.khoaKiemKe=0 THEN k.soLuongTon ELSE 0 END AS soLuongCoTheBan
FROM dbo.SanPham s JOIN dbo.TonKho k ON s.maSP=k.maSP;
GO
CREATE VIEW dbo.vw_DoanhThuNgay AS
SELECT CONVERT(DATE,ngayLap) AS ngay, COUNT_BIG(*) AS soHoaDon, SUM(tongTien) AS doanhThu
FROM dbo.HoaDon WHERE trangThai=N'Hoàn tất' GROUP BY CONVERT(DATE,ngayLap);
GO
CREATE VIEW dbo.vw_HangBanNgay AS
SELECT CONVERT(DATE,h.ngayLap) AS ngay,c.maSP,SUM(CONVERT(BIGINT,c.soLuong)) AS soLuongBan,
       SUM(CONVERT(DECIMAL(38,2),c.soLuong)*c.donGiaBan) AS doanhThu
FROM dbo.HoaDon h JOIN dbo.CTHoaDon c ON h.maHD=c.maHD
WHERE h.trangThai=N'Hoàn tất' GROUP BY CONVERT(DATE,h.ngayLap),c.maSP;
GO
CREATE VIEW dbo.vw_DoiChieuHoaDon AS
SELECT h.maHD,h.ngayLap,h.maKH,h.maNV,h.trangThai,h.tongTien,c.maSP,s.tenSP,c.soLuong,c.donGiaBan
FROM dbo.HoaDon h JOIN dbo.CTHoaDon c ON h.maHD=c.maHD JOIN dbo.SanPham s ON s.maSP=c.maSP;
GO
CREATE VIEW dbo.vw_TienDoBaoHanh AS
SELECT p.maPBH,p.maHD,p.maSP,p.serial,p.trangThai,p.ngayHen,p.ngayTra,p.maDV,d.tenDV,
       l.maLS,l.thoiDiem,l.noiDung,l.canCu,l.nguoiThucHien
FROM dbo.PhieuBaoHanh p LEFT JOIN dbo.DonViBaoHanh d ON d.maDV=p.maDV
LEFT JOIN dbo.LichSuBaoHanh l ON l.maPBH=p.maPBH;
GO
-- Kiểm tra cấu trúc (17 bảng, PK, FK, CHECK, UNIQUE).
SELECT name AS TenBang FROM sys.tables WHERE schema_id=SCHEMA_ID(N'dbo') ORDER BY name;
SELECT name AS TenKhoaNgoai, OBJECT_NAME(parent_object_id) AS Bang
FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID(N'dbo') ORDER BY Bang,name;
GO

SET NOEXEC OFF;
GO
