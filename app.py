import hashlib
import re
import secrets
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

import pyodbc
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from db import clean_sql_error, get_conn

app = FastAPI(title="SunHouse | Hệ thống Quản lý Nội bộ (FastAPI + SQL Server)", version="1.0.0")
ROOT = Path(__file__).resolve().parent

ROLE_TO_KEY = {
    "Nhân viên bán hàng": "sales",
    "Nhân viên kho": "warehouse",
    "Nhân viên dịch vụ": "service",
    "Quản lý cửa hàng": "manager",
}
KEY_TO_ROLE = {v: k for k, v in ROLE_TO_KEY.items()}

RIGHTS = {
    "sales": ["01", "02", "03", "08", "14"],
    "warehouse": ["03", "04", "05", "12"],
    "service": ["10", "11", "14", "15"],
    "manager": ["06", "07", "09", "12"],
}

# Phiên đăng nhập và nhật ký ứng dụng (theo ghi chú của file SQL Server)
SESSIONS: dict[str, dict[str, Any]] = {}
AUDIT_LOG: list[dict[str, str]] = []
INVOICE_CHECKS: list[dict[str, str]] = []
DELIVERY_NOTES: dict[str, list[dict[str, str]]] = {}


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def num_val(v: Any) -> float | int:
    if v is None:
        return 0
    if isinstance(v, Decimal):
        return int(v) if v == int(v) else float(v)
    return v


def iso_val(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.isoformat(timespec="seconds")
    return str(v)


def canonical_phone(phone: str) -> str:
    p = re.sub(r"[\s.-]", "", phone or "")
    p = re.sub(r"^\+84", "0", p)
    p = re.sub(r"^84(?=\d{9}$)", "0", p)
    return p


def add_audit(by: str, text: str) -> None:
    AUDIT_LOG.insert(0, {"time": now_iso(), "by": by, "text": text})
    if len(AUDIT_LOG) > 300:
        AUDIT_LOG.pop()


def parse_dt_param(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    s = val.strip().replace("Z", "")
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[:19], fmt)
        except ValueError:
            continue
    return None


def next_code(cur: pyodbc.Cursor, table: str, col: str, prefix: str, pad: int = 4) -> str:
    cur.execute(f"SELECT {col} FROM dbo.{table} WHERE {col} LIKE ?", (prefix + "%",))
    mx = 0
    for (val,) in cur.fetchall():
        tail = str(val)[len(prefix):]
        if tail.isdigit():
            mx = max(mx, int(tail))
    return f"{prefix}{mx + 1:0{pad}d}"


def get_current_user(x_session_token: Optional[str] = Header(default=None)) -> dict[str, Any]:
    if not x_session_token or x_session_token not in SESSIONS:
        raise HTTPException(status_code=401, detail="Chưa đăng nhập hoặc phiên đã hết hạn.")
    sess = SESSIONS[x_session_token]
    # Kiểm tra lại trạng thái hoạt động & vai trò mới nhất từ SQL Server
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT tk.tenDangNhap, tk.trangThai, nv.maNV, nv.hoTen, nv.vaiTro
                FROM dbo.TaiKhoan tk
                JOIN dbo.NhanVien nv ON nv.maNV = tk.maNV
                WHERE tk.tenDangNhap = ?
                """,
                (sess["id"],),
            )
            row = cur.fetchone()
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))
    if not row or row.trangThai != "Hoạt động":
        SESSIONS.pop(x_session_token, None)
        raise HTTPException(status_code=401, detail="Tài khoản đã bị khóa hoặc không tồn tại.")
    role_key = ROLE_TO_KEY.get(row.vaiTro, "")
    updated = {
        "id": row.tenDangNhap,
        "maNV": row.maNV,
        "name": row.hoTen,
        "role": role_key,
        "roleName": row.vaiTro,
        "token": x_session_token,
    }
    SESSIONS[x_session_token] = updated
    return updated


def check_uc(user: dict[str, Any], code: str) -> None:
    if code not in RIGHTS.get(user["role"], []):
        raise HTTPException(status_code=403, detail=f"Tài khoản không có quyền thực hiện UC{code}.")


# ======================= Schemas =======================
class LoginReq(BaseModel):
    username: str
    password: str


class StockCheckReq(BaseModel):
    pid: str
    qty: int


class InvoiceLineReq(BaseModel):
    pid: str
    qty: int = Field(gt=0)


class InvoiceUpdateReq(BaseModel):
    customer: str = ""
    paid: float = 0
    method: str = "Tiền mặt"
    customerVerified: bool = False


class ReceiptCreateReq(BaseModel):
    maNCC: str
    tenNCC: str = ""
    soChungTu: str
    maSP: str
    soLuongSo: int = Field(gt=0)
    donGiaNhap: float = Field(ge=0)
    confirmNow: bool = False


class DeliveryReq(BaseModel):
    complete: bool
    nguoiNhan: str = ""
    lyDo: str = ""
    henLai: str = ""


class AccountReq(BaseModel):
    username: str
    hoTen: str
    role: str
    active: bool = True
    password: str = ""


class CustomerReq(BaseModel):
    hoTen: str
    soDienThoai: str
    diaChi: str = ""
    consent: bool = False


class ProductReq(BaseModel):
    maSP: str
    tenSP: str
    nhomHang: str
    thongSo: str = ""
    giaBan: float = Field(ge=0)
    active: bool = True


class InvoiceCheckReq(BaseModel):
    result: str
    note: str


class WarrantyCreateReq(BaseModel):
    maHD: str
    maSP: str
    moTaLoi: str
    thongTinLienHe: str
    canCu: str
    daXacMinhDieuKien: bool
    serial: str = ""
    maDV: str = ""
    ngayHen: str = ""


class WarrantyUpdateReq(BaseModel):
    trangThaiMoi: str
    noiDung: str
    canCu: str
    daXacMinh: bool
    maDV: str = ""
    ngayHen: str = ""


class WarrantyProgressReq(BaseModel):
    q: str
    phone: str
    verified: bool


class CountStartReq(BaseModel):
    nhomHang: str
    lyDo: str = ""


class CountItemIn(BaseModel):
    maSP: str
    soLuongThucTe: int = Field(ge=0)


class CountSubmitReq(BaseModel):
    lyDo: str = ""
    items: list[CountItemIn]


class CountReviewReq(BaseModel):
    chapNhan: bool


# ======================= Giao diện chính =======================
@app.get("/", response_class=HTMLResponse)
def index():
    html_path = ROOT / "SunHouse_QuanLyNoiBo.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy SunHouse_QuanLyNoiBo.html")
    return html_path.read_text(encoding="utf-8")


# ======================= UC13: Đăng nhập / Đăng xuất =======================
@app.post("/api/login")
def api_login(req: LoginReq):
    pw_hash = sha256_hex(req.password)
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT tk.tenDangNhap, tk.trangThai, nv.maNV, nv.hoTen, nv.vaiTro
                FROM dbo.TaiKhoan tk
                JOIN dbo.NhanVien nv ON nv.maNV = tk.maNV
                WHERE tk.tenDangNhap = ? AND tk.matKhauBam = ?
                """,
                (req.username.strip(), pw_hash),
            )
            row = cur.fetchone()
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    if not row or row.trangThai != "Hoạt động":
        raise HTTPException(status_code=401, detail="Sai tài khoản, mật khẩu hoặc tài khoản đã khóa.")

    token = secrets.token_hex(24)
    role_key = ROLE_TO_KEY.get(row.vaiTro, "")
    user = {
        "id": row.tenDangNhap,
        "maNV": row.maNV,
        "name": row.hoTen,
        "role": role_key,
        "roleName": row.vaiTro,
        "token": token,
    }
    SESSIONS[token] = user
    add_audit(row.tenDangNhap, f"Đăng nhập hệ thống ({row.vaiTro})")
    return {"token": token, "user": user}


@app.post("/api/logout")
def api_logout(user: dict[str, Any] = Depends(get_current_user)):
    SESSIONS.pop(user["token"], None)
    return {"ok": True}


# ======================= Đồng bộ dữ liệu từ SQL Server =======================
@app.get("/api/bootstrap")
def api_bootstrap(user: dict[str, Any] = Depends(get_current_user)):
    is_service = user["role"] == "service"
    try:
        with get_conn() as conn:
            cur = conn.cursor()

            # 1. Sản phẩm + Tồn kho từ vw_TonKho
            cur.execute(
                """
                SELECT maSP, tenSP, nhomHang, thongSo, giaBan, trangThai, soLuongTon, khoaKiemKe, soLuongCoTheBan
                FROM dbo.vw_TonKho
                ORDER BY maSP
                """
            )
            products = [
                {
                    "id": r.maSP,
                    "name": r.tenSP,
                    "group": r.nhomHang,
                    "spec": r.thongSo or "",
                    "price": num_val(r.giaBan),
                    "active": r.trangThai == "Đang bán",
                    "stock": int(r.soLuongTon),
                    "locked": bool(r.khoaKiemKe),
                    "available": int(r.soLuongCoTheBan),
                }
                for r in cur.fetchall()
            ]

            # 2. Tài khoản + Nhân viên (không bao giờ trả matKhauBam)
            cur.execute(
                """
                SELECT tk.tenDangNhap, tk.trangThai, nv.maNV, nv.hoTen, nv.vaiTro
                FROM dbo.TaiKhoan tk
                JOIN dbo.NhanVien nv ON nv.maNV = tk.maNV
                ORDER BY nv.maNV
                """
            )
            users = [
                {
                    "id": r.tenDangNhap,
                    "maNV": r.maNV,
                    "name": r.hoTen,
                    "role": ROLE_TO_KEY.get(r.vaiTro, ""),
                    "roleName": r.vaiTro,
                    "active": r.trangThai == "Hoạt động",
                }
                for r in cur.fetchall()
            ]
            nv_to_user = {u["maNV"]: u["id"] for u in users}

            # 3. Khách hàng
            cur.execute("SELECT maKH, hoTen, soDienThoai, diaChi FROM dbo.KhachHang ORDER BY maKH")
            customers = [
                {
                    "id": r.maKH,
                    "name": r.hoTen or "",
                    "phone": r.soDienThoai or "",
                    "address": r.diaChi or "",
                }
                for r in cur.fetchall()
            ]
            cust_map = {c["id"]: c for c in customers}

            # 4. Hóa đơn + Chi tiết + Thanh toán + Phiếu xuất
            cur.execute(
                """
                SELECT h.maHD, h.ngayLap, h.tongTien, h.trangThai, h.maNV, h.maKH,
                       t.soTien, t.hinhThuc, t.trangThai AS ttTrangThai,
                       px.maPX
                FROM dbo.HoaDon h
                LEFT JOIN dbo.ThanhToan t ON t.maHD = h.maHD
                LEFT JOIN dbo.PhieuXuat px ON px.maHD = h.maHD
                WHERE h.trangThai <> N'Hủy'
                ORDER BY h.ngayLap DESC, h.maHD DESC
                """
            )
            inv_rows = cur.fetchall()

            cur.execute(
                """
                SELECT c.maHD, c.maSP, s.tenSP, c.soLuong, c.donGiaBan
                FROM dbo.CTHoaDon c
                JOIN dbo.SanPham s ON s.maSP = c.maSP
                """
            )
            lines_by_hd: dict[str, list[dict[str, Any]]] = {}
            for lr in cur.fetchall():
                lines_by_hd.setdefault(lr.maHD, []).append(
                    {
                        "id": lr.maSP,
                        "name": lr.tenSP,
                        "qty": int(lr.soLuong),
                        "price": 0 if is_service else num_val(lr.donGiaBan),
                    }
                )

            invoices = []
            for r in inv_rows:
                c = cust_map.get(r.maKH)
                invoices.append(
                    {
                        "id": r.maHD,
                        "status": r.trangThai,
                        "by": nv_to_user.get(r.maNV, r.maNV),
                        "maNV": r.maNV,
                        "created": iso_val(r.ngayLap),
                        "completed": iso_val(r.ngayLap) if r.trangThai == "Hoàn tất" else "",
                        "customer": r.maKH or "",
                        "customerName": c["name"] if c else "Khách lẻ",
                        "customerPhone": c["phone"] if c else "",
                        "total": 0 if is_service else num_val(r.tongTien),
                        "paid": 0 if is_service else num_val(r.soTien),
                        "method": "" if is_service else (r.hinhThuc or "Tiền mặt"),
                        "payStatus": r.ttTrangThai or "Chưa xác nhận",
                        "exportId": r.maPX or "",
                        "lines": lines_by_hd.get(r.maHD, []),
                    }
                )

            # 5. Phiếu xuất (UC05)
            cur.execute(
                """
                SELECT maPX, trangThaiGiao, nguoiNhan, ngayGiao, maHD
                FROM dbo.PhieuXuat
                ORDER BY maPX DESC
                """
            )
            exports = []
            for r in cur.fetchall():
                hist = list(DELIVERY_NOTES.get(r.maPX, []))
                if r.trangThaiGiao == "Đã giao":
                    hist.append(
                        {
                            "status": "Đã giao",
                            "time": iso_val(r.ngayGiao),
                            "by": "kho",
                            "note": f"Người nhận: {r.nguoiNhan}",
                        }
                    )
                exports.append(
                    {
                        "id": r.maPX,
                        "invoice": r.maHD,
                        "status": r.trangThaiGiao,
                        "recipient": r.nguoiNhan or "",
                        "deliveredAt": iso_val(r.ngayGiao),
                        "history": hist,
                    }
                )

            # 6. Nhà cung cấp & Phiếu nhập (UC04)
            cur.execute("SELECT maNCC, tenNCC FROM dbo.NhaCungCap ORDER BY maNCC")
            suppliers = [{"id": r.maNCC, "name": r.tenNCC} for r in cur.fetchall()]
            sup_map = {s["id"]: s["name"] for s in suppliers}

            cur.execute(
                """
                SELECT pn.maPN, pn.ngayNhap, pn.soChungTu, pn.trangThai, pn.maNCC,
                       ct.maSP, s.tenSP, ct.soLuongSo, ct.donGiaNhap
                FROM dbo.PhieuNhap pn
                LEFT JOIN dbo.CTPhieuNhap ct ON ct.maPN = pn.maPN
                LEFT JOIN dbo.SanPham s ON s.maSP = ct.maSP
                ORDER BY pn.ngayNhap DESC, pn.maPN DESC
                """
            )
            receipts = [
                {
                    "id": r.maPN,
                    "time": iso_val(r.ngayNhap),
                    "doc": r.soChungTu,
                    "status": r.trangThai,
                    "maNCC": r.maNCC,
                    "source": sup_map.get(r.maNCC, r.maNCC),
                    "pid": r.maSP or "",
                    "productName": r.tenSP or "",
                    "qty": int(r.soLuongSo or 0),
                    "price": num_val(r.donGiaNhap),
                }
                for r in cur.fetchall()
            ]

            # 7. Kiểm kê (UC12)
            cur.execute(
                """
                SELECT maBB, ngayKiemKe, lyDo, nguoiLap, nguoiDuyet, trangThai
                FROM dbo.BienBanKiemKe
                ORDER BY ngayKiemKe DESC, maBB DESC
                """
            )
            bb_rows = cur.fetchall()

            cur.execute(
                """
                SELECT ct.maBB, ct.maSP, s.tenSP, s.nhomHang, ct.soLuongSo, ct.soLuongThucTe, ct.chenhLech
                FROM dbo.CTKiemKe ct
                JOIN dbo.SanPham s ON s.maSP = ct.maSP
                ORDER BY ct.maSP
                """
            )
            bb_items: dict[str, list[dict[str, Any]]] = {}
            bb_group: dict[str, str] = {}
            for ir in cur.fetchall():
                bb_group.setdefault(ir.maBB, ir.nhomHang)
                bb_items.setdefault(ir.maBB, []).append(
                    {
                        "id": ir.maSP,
                        "name": ir.tenSP,
                        "book": int(ir.soLuongSo),
                        "actual": int(ir.soLuongThucTe),
                        "diff": int(ir.chenhLech),
                    }
                )

            counts = [
                {
                    "id": r.maBB,
                    "created": iso_val(r.ngayKiemKe),
                    "basis": r.lyDo or "",
                    "by": nv_to_user.get(r.nguoiLap, r.nguoiLap),
                    "approver": nv_to_user.get(r.nguoiDuyet, r.nguoiDuyet) if r.nguoiDuyet else "",
                    "status": r.trangThai,
                    "group": bb_group.get(r.maBB, ""),
                    "items": bb_items.get(r.maBB, []),
                }
                for r in bb_rows
            ]

            # 8. Đơn vị bảo hành & Phiếu bảo hành (UC10, UC11, UC15)
            cur.execute("SELECT maDV, tenDV FROM dbo.DonViBaoHanh ORDER BY maDV")
            warranty_units = [{"id": r.maDV, "name": r.tenDV} for r in cur.fetchall()]
            dv_map = {d["id"]: d["name"] for d in warranty_units}

            cur.execute(
                """
                SELECT p.maPBH, p.moTaLoi, p.serial, p.trangThai, p.ngayHen, p.ngayTra,
                       p.thongTinLienHe, p.maHD, p.maSP, p.maDV, s.tenSP
                FROM dbo.PhieuBaoHanh p
                JOIN dbo.SanPham s ON s.maSP = p.maSP
                ORDER BY p.maPBH DESC
                """
            )
            w_rows = cur.fetchall()

            cur.execute(
                """
                SELECT maLS, maPBH, thoiDiem, noiDung, canCu, nguoiThucHien
                FROM dbo.LichSuBaoHanh
                ORDER BY thoiDiem ASC, maLS ASC
                """
            )
            w_hist: dict[str, list[dict[str, Any]]] = {}
            for hr in cur.fetchall():
                w_hist.setdefault(hr.maPBH, []).append(
                    {
                        "id": int(hr.maLS),
                        "time": iso_val(hr.thoiDiem),
                        "status": hr.noiDung,
                        "note": hr.canCu,
                        "by": nv_to_user.get(hr.nguoiThucHien, hr.nguoiThucHien),
                    }
                )

            warranties = [
                {
                    "id": r.maPBH,
                    "fault": r.moTaLoi,
                    "serial": r.serial or "",
                    "status": r.trangThai,
                    "appointment": iso_val(r.ngayHen),
                    "returnedAt": iso_val(r.ngayTra),
                    "contact": r.thongTinLienHe,
                    "invoice": r.maHD,
                    "pid": r.maSP,
                    "product": r.tenSP,
                    "maDV": r.maDV or "",
                    "unitName": dv_map.get(r.maDV, ""),
                    "history": w_hist.get(r.maPBH, []),
                }
                for r in w_rows
            ]

    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    return {
        "user": user,
        "products": products,
        "users": users,
        "customers": customers,
        "invoices": invoices,
        "exports": exports,
        "suppliers": suppliers,
        "receipts": receipts,
        "counts": counts,
        "warrantyUnits": warranty_units,
        "warranties": warranties,
        "checks": INVOICE_CHECKS,
        "audit": AUDIT_LOG,
    }


# ======================= UC01 & UC03: Sản phẩm & Kiểm tra tồn =======================
@app.get("/api/products")
def api_list_products(q: str = "", group: str = ""):
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT maSP, tenSP, nhomHang, thongSo, giaBan, trangThai, soLuongTon, khoaKiemKe, soLuongCoTheBan
                FROM dbo.vw_TonKho
                WHERE (? = N'' OR maSP LIKE N'%' + ? + N'%' OR tenSP LIKE N'%' + ? + N'%' OR nhomHang LIKE N'%' + ? + N'%')
                  AND (? = N'' OR nhomHang = ?)
                ORDER BY maSP
                """,
                (q, q, q, q, group, group),
            )
            cols = [c[0] for c in cur.description]
            return [
                {k: num_val(v) if isinstance(v, Decimal) else v for k, v in zip(cols, r)}
                for r in cur.fetchall()
            ]
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))


@app.post("/api/stock/check")
def api_stock_check(req: StockCheckReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "03")
    if req.qty <= 0:
        return {"ok": False, "reason": "Số lượng kiểm tra phải là số nguyên dương."}
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT maSP, tenSP, trangThai, soLuongTon, khoaKiemKe FROM dbo.vw_TonKho WHERE maSP = ?",
                (req.pid,),
            )
            row = cur.fetchone()
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    if not row:
        return {"ok": False, "reason": "Mã sản phẩm không tồn tại."}
    if row.trangThai != "Đang bán":
        return {"ok": False, "reason": f"Sản phẩm ngừng bán. Tồn sổ: {row.soLuongTon}."}
    if row.khoaKiemKe:
        return {"ok": False, "reason": f"Phạm vi đang khóa kiểm kê. Tồn sổ: {row.soLuongTon}."}
    if row.soLuongTon < req.qty:
        return {"ok": False, "reason": f"Không đủ tồn khả dụng. Tồn sổ: {row.soLuongTon}."}
    return {"ok": True, "reason": f"Đủ tồn khả dụng. Tồn sổ: {row.soLuongTon}."}


# ======================= UC02: Lập hóa đơn =======================
@app.post("/api/invoices")
def api_create_invoice(user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            ma_hd = next_code(cur, "HoaDon", "maHD", "HD", 4)
            cur.execute(
                "INSERT INTO dbo.HoaDon (maHD, tongTien, trangThai, maNV, maKH) VALUES (?, 0, N'Nháp', ?, NULL)",
                (ma_hd, user["maNV"]),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Tạo nháp hóa đơn {ma_hd}")
    return {"id": ma_hd}


@app.delete("/api/invoices/{ma_hd}")
def api_cancel_invoice(ma_hd: str, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE dbo.HoaDon SET trangThai = N'Hủy' WHERE maHD = ? AND maNV = ? AND trangThai = N'Nháp'",
                (ma_hd, user["maNV"]),
            )
            if cur.rowcount != 1:
                raise HTTPException(status_code=400, detail="Không tìm thấy hóa đơn nháp để hủy.")
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Hủy hóa đơn nháp {ma_hd}")
    return {"ok": True}


@app.post("/api/invoices/{ma_hd}/lines")
def api_add_invoice_line(ma_hd: str, req: InvoiceLineReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT maSP, giaBan, trangThai, soLuongTon, khoaKiemKe FROM dbo.vw_TonKho WHERE maSP = ?",
                (req.pid,),
            )
            p = cur.fetchone()
            if not p:
                raise HTTPException(status_code=400, detail="Sản phẩm không tồn tại.")
            if p.trangThai != "Đang bán":
                raise HTTPException(status_code=400, detail="Sản phẩm đã ngừng bán.")
            if p.khoaKiemKe:
                raise HTTPException(status_code=400, detail="Sản phẩm đang thuộc phạm vi khóa kiểm kê.")

            cur.execute("SELECT soLuong FROM dbo.CTHoaDon WHERE maHD = ? AND maSP = ?", (ma_hd, req.pid))
            old = cur.fetchone()
            new_qty = req.qty + (int(old.soLuong) if old else 0)
            if new_qty > int(p.soLuongTon):
                raise HTTPException(status_code=400, detail=f"Không đủ tồn khả dụng (tồn hiện tại: {p.soLuongTon}).")

            if old:
                cur.execute(
                    "UPDATE dbo.CTHoaDon SET soLuong = ?, donGiaBan = ? WHERE maHD = ? AND maSP = ?",
                    (new_qty, p.giaBan, ma_hd, req.pid),
                )
            else:
                cur.execute(
                    "INSERT INTO dbo.CTHoaDon (maHD, maSP, soLuong, donGiaBan) VALUES (?, ?, ?, ?)",
                    (ma_hd, req.pid, new_qty, p.giaBan),
                )
            cur.execute(
                """
                UPDATE dbo.HoaDon
                SET tongTien = COALESCE((SELECT SUM(CONVERT(DECIMAL(38,2), soLuong) * donGiaBan) FROM dbo.CTHoaDon WHERE maHD = ?), 0)
                WHERE maHD = ? AND trangThai = N'Nháp'
                """,
                (ma_hd, ma_hd),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    return {"ok": True}


@app.delete("/api/invoices/{ma_hd}/lines/{ma_sp}")
def api_remove_invoice_line(ma_hd: str, ma_sp: str, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM dbo.CTHoaDon WHERE maHD = ? AND maSP = ?", (ma_hd, ma_sp))
            cur.execute(
                """
                UPDATE dbo.HoaDon
                SET tongTien = COALESCE((SELECT SUM(CONVERT(DECIMAL(38,2), soLuong) * donGiaBan) FROM dbo.CTHoaDon WHERE maHD = ?), 0)
                WHERE maHD = ? AND trangThai = N'Nháp'
                """,
                (ma_hd, ma_hd),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    return {"ok": True}


@app.put("/api/invoices/{ma_hd}")
def api_update_invoice(ma_hd: str, req: InvoiceUpdateReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    if req.paid < 0:
        raise HTTPException(status_code=400, detail="Số tiền thanh toán không hợp lệ.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT tongTien, trangThai FROM dbo.HoaDon WHERE maHD = ? AND maNV = ?",
                (ma_hd, user["maNV"]),
            )
            inv = cur.fetchone()
            if not inv or inv.trangThai != "Nháp":
                raise HTTPException(status_code=400, detail="Hóa đơn không ở trạng thái Nháp.")

            ma_kh = req.customer.strip() or None
            cur.execute("UPDATE dbo.HoaDon SET maKH = ? WHERE maHD = ?", (ma_kh, ma_hd))

            tong = num_val(inv.tongTien)
            pay_amount = tong if (tong > 0 and req.paid >= tong) else req.paid
            pay_status = "Đã thanh toán" if (tong > 0 and req.paid >= tong) else "Chưa xác nhận"

            cur.execute("SELECT 1 FROM dbo.ThanhToan WHERE maHD = ?", (ma_hd,))
            if cur.fetchone():
                cur.execute(
                    "UPDATE dbo.ThanhToan SET soTien = ?, hinhThuc = ?, trangThai = ? WHERE maHD = ?",
                    (pay_amount, req.method, pay_status, ma_hd),
                )
            else:
                cur.execute(
                    "INSERT INTO dbo.ThanhToan (maHD, soTien, hinhThuc, trangThai) VALUES (?, ?, ?, ?)",
                    (ma_hd, pay_amount, req.method, pay_status),
                )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    return {"ok": True}


@app.post("/api/invoices/{ma_hd}/complete")
def api_complete_invoice(ma_hd: str, req: InvoiceUpdateReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "02")
    if req.customer and not req.customerVerified:
        raise HTTPException(status_code=400, detail="Cần tích xác nhận đã đối chiếu khách hàng.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT tongTien, trangThai FROM dbo.HoaDon WHERE maHD = ? AND maNV = ?",
                (ma_hd, user["maNV"]),
            )
            inv = cur.fetchone()
            if not inv or inv.trangThai != "Nháp":
                raise HTTPException(status_code=400, detail="Hóa đơn không ở trạng thái Nháp.")

            cur.execute(
                "SELECT COALESCE(SUM(CONVERT(DECIMAL(38,2), soLuong) * donGiaBan), 0) FROM dbo.CTHoaDon WHERE maHD = ?",
                (ma_hd,),
            )
            tong = num_val(cur.fetchone()[0])
            if tong <= 0:
                raise HTTPException(status_code=400, detail="Hóa đơn chưa có mặt hàng.")
            if req.paid < tong:
                raise HTTPException(status_code=400, detail="Chưa thanh toán đủ. Hóa đơn vẫn giữ trạng thái Nháp.")

            ma_kh = req.customer.strip() or None
            cur.execute("UPDATE dbo.HoaDon SET maKH = ? WHERE maHD = ?", (ma_kh, ma_hd))
            cur.execute("SELECT 1 FROM dbo.ThanhToan WHERE maHD = ?", (ma_hd,))
            if cur.fetchone():
                cur.execute(
                    "UPDATE dbo.ThanhToan SET soTien = ?, hinhThuc = ?, trangThai = N'Đã thanh toán' WHERE maHD = ?",
                    (tong, req.method, ma_hd),
                )
            else:
                cur.execute(
                    "INSERT INTO dbo.ThanhToan (maHD, soTien, hinhThuc, trangThai) VALUES (?, ?, ?, N'Đã thanh toán')",
                    (ma_hd, tong, req.method),
                )

            # Gọi Stored Procedure thật: kiểm tra tồn, trừ tồn 1 lần và tự sinh PhieuXuat
            cur.execute("EXEC dbo.usp_HoanTatHoaDon @tenDangNhap = ?, @maHD = ?", (user["id"], ma_hd))
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Hoàn tất hóa đơn {ma_hd} / PX-{ma_hd}")
    return {"ok": True, "maHD": ma_hd, "maPX": f"PX-{ma_hd}", "total": tong}


# ======================= UC04: Nhập kho =======================
@app.post("/api/receipts")
def api_create_receipt(req: ReceiptCreateReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "04")
    if not req.soChungTu.strip() or not req.maNCC.strip():
        raise HTTPException(status_code=400, detail="Nhập đầy đủ nhà cung cấp và số chứng từ.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.NhaCungCap WHERE maNCC = ?", (req.maNCC.strip(),))
            if not cur.fetchone():
                if not req.tenNCC.strip():
                    raise HTTPException(status_code=400, detail="Mã nhà cung cấp chưa tồn tại.")
                cur.execute(
                    "INSERT INTO dbo.NhaCungCap (maNCC, tenNCC) VALUES (?, ?)",
                    (req.maNCC.strip(), req.tenNCC.strip()),
                )

            ma_pn = next_code(cur, "PhieuNhap", "maPN", "PN", 4)
            cur.execute(
                "INSERT INTO dbo.PhieuNhap (maPN, soChungTu, trangThai, maNCC) VALUES (?, ?, N'Chờ xác nhận', ?)",
                (ma_pn, req.soChungTu.strip(), req.maNCC.strip()),
            )
            cur.execute(
                "INSERT INTO dbo.CTPhieuNhap (maPN, maSP, soLuongSo, donGiaNhap) VALUES (?, ?, ?, ?)",
                (ma_pn, req.maSP.strip(), req.soLuongSo, req.donGiaNhap),
            )
            if req.confirmNow:
                cur.execute("EXEC dbo.usp_XacNhanNhapKho @tenDangNhap = ?, @maPN = ?", (user["id"], ma_pn))
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Tạo phiếu nhập {ma_pn}" + (" và xác nhận tăng tồn" if req.confirmNow else " (chờ xác nhận)"))
    return {"id": ma_pn}


@app.post("/api/receipts/{ma_pn}/confirm")
def api_confirm_receipt(ma_pn: str, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "04")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("EXEC dbo.usp_XacNhanNhapKho @tenDangNhap = ?, @maPN = ?", (user["id"], ma_pn))
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Xác nhận nhập kho {ma_pn} (tăng tồn đúng 1 lần)")
    return {"ok": True}


@app.post("/api/receipts/{ma_pn}/cancel")
def api_cancel_receipt(ma_pn: str, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "04")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE dbo.PhieuNhap SET trangThai = N'Hủy' WHERE maPN = ? AND trangThai = N'Chờ xác nhận'",
                (ma_pn,),
            )
            if cur.rowcount != 1:
                raise HTTPException(status_code=400, detail="Chỉ hủy được phiếu ở trạng thái Chờ xác nhận.")
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Hủy phiếu nhập {ma_pn}")
    return {"ok": True}


# ======================= UC05: Xác nhận giao hàng =======================
@app.post("/api/exports/{ma_px}/deliver")
def api_deliver_export(ma_px: str, req: DeliveryReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "05")
    if req.complete:
        if not req.nguoiNhan.strip():
            raise HTTPException(status_code=400, detail="Phải nhập tên người nhận hàng.")
        try:
            with get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    "EXEC dbo.usp_XacNhanGiaoHang @tenDangNhap = ?, @maPX = ?, @nguoiNhan = ?",
                    (user["id"], ma_px, req.nguoiNhan.strip()),
                )
                conn.commit()
        except pyodbc.Error as e:
            raise HTTPException(status_code=400, detail=clean_sql_error(e))
        add_audit(user["id"], f"Xác nhận giao đủ {ma_px} cho {req.nguoiNhan.strip()}; tồn không đổi")
    else:
        if not req.lyDo.strip() or not req.henLai.strip():
            raise HTTPException(status_code=400, detail="Nhập lý do chưa giao đủ và thời điểm hẹn lại.")
        DELIVERY_NOTES.setdefault(ma_px, []).append(
            {
                "status": "Chờ giao",
                "time": now_iso(),
                "by": user["id"],
                "note": req.lyDo.strip(),
                "appointment": req.henLai.strip(),
            }
        )
        add_audit(user["id"], f"Chưa giao đủ {ma_px}: {req.lyDo.strip()}")
    return {"ok": True}


# ======================= UC06: Xem báo cáo =======================
@app.get("/api/reports")
def api_reports(
    kind: str = "Doanh thu",
    from_date: str = "",
    to_date: str = "",
    user: dict[str, Any] = Depends(get_current_user),
):
    check_uc(user, "06")
    if kind != "Tồn hiện tại" and (not from_date or not to_date or from_date > to_date):
        raise HTTPException(status_code=400, detail="Khoảng ngày báo cáo không hợp lệ.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            if kind == "Tồn hiện tại":
                cur.execute(
                    "SELECT maSP, tenSP, nhomHang, soLuongTon, trangThai, khoaKiemKe FROM dbo.vw_TonKho ORDER BY maSP"
                )
                items = [
                    {
                        "id": r.maSP,
                        "name": r.tenSP,
                        "group": r.nhomHang,
                        "stock": int(r.soLuongTon),
                        "status": "Khóa kiểm kê" if r.khoaKiemKe else r.trangThai,
                    }
                    for r in cur.fetchall()
                ]
                return {"kind": kind, "items": items}

            cur.execute(
                "SELECT ngay, soHoaDon, doanhThu FROM dbo.vw_DoanhThuNgay WHERE ngay BETWEEN ? AND ? ORDER BY ngay",
                (from_date, to_date),
            )
            by_day = [
                {"day": str(r.ngay), "count": int(r.soHoaDon), "revenue": num_val(r.doanhThu)}
                for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT h.maSP, s.tenSP, SUM(h.soLuongBan) AS sl, SUM(h.doanhThu) AS dt
                FROM dbo.vw_HangBanNgay h
                JOIN dbo.SanPham s ON s.maSP = h.maSP
                WHERE h.ngay BETWEEN ? AND ?
                GROUP BY h.maSP, s.tenSP
                ORDER BY sl DESC
                """,
                (from_date, to_date),
            )
            by_product = [
                {"id": r.maSP, "name": r.tenSP, "qty": int(r.sl), "revenue": num_val(r.dt)}
                for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT h.maHD, h.ngayLap, h.tongTien,
                       (SELECT SUM(soLuong) FROM dbo.CTHoaDon c WHERE c.maHD = h.maHD) AS sl
                FROM dbo.HoaDon h
                WHERE h.trangThai = N'Hoàn tất' AND CONVERT(DATE, h.ngayLap) BETWEEN ? AND ?
                ORDER BY h.ngayLap DESC
                """,
                (from_date, to_date),
            )
            sources = [
                {"id": r.maHD, "time": iso_val(r.ngayLap), "total": num_val(r.tongTien), "qty": int(r.sl or 0)}
                for r in cur.fetchall()
            ]
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    return {"kind": kind, "byDay": by_day, "byProduct": by_product, "sources": sources}


# ======================= UC07: Quản lý tài khoản & phân quyền =======================
@app.post("/api/accounts")
def api_create_account(req: AccountReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "07")
    uname = req.username.strip().lower()
    if not re.match(r"^[a-z0-9_.-]{3,32}$", uname) or not req.hoTen.strip() or req.role not in KEY_TO_ROLE:
        raise HTTPException(status_code=400, detail="Tên đăng nhập (3-32 ký tự), họ tên hoặc vai trò không hợp lệ.")
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu tối thiểu 6 ký tự.")
    vai_tro = KEY_TO_ROLE[req.role]
    trang_thai = "Hoạt động" if req.active else "Khóa"
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.TaiKhoan WHERE tenDangNhap = ?", (uname,))
            if cur.fetchone():
                raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại.")
            ma_nv = next_code(cur, "NhanVien", "maNV", "NV", 2)
            cur.execute("INSERT INTO dbo.NhanVien (maNV, hoTen, vaiTro) VALUES (?, ?, ?)", (ma_nv, req.hoTen.strip(), vai_tro))
            cur.execute(
                "INSERT INTO dbo.TaiKhoan (tenDangNhap, matKhauBam, trangThai, maNV) VALUES (?, ?, ?, ?)",
                (uname, sha256_hex(req.password), trang_thai, ma_nv),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Tạo tài khoản {uname} / {vai_tro} / {trang_thai}")
    return {"ok": True}


@app.put("/api/accounts/{target_username}")
def api_update_account(target_username: str, req: AccountReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "07")
    if not req.hoTen.strip() or req.role not in KEY_TO_ROLE:
        raise HTTPException(status_code=400, detail="Họ tên hoặc vai trò không hợp lệ.")
    if req.password and len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới tối thiểu 6 ký tự.")
    vai_tro = KEY_TO_ROLE[req.role]
    trang_thai = "Hoạt động" if req.active else "Khóa"
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "EXEC dbo.usp_CapNhatQuyenTaiKhoan @tenDangNhap = ?, @taiKhoanDich = ?, @vaiTroMoi = ?, @trangThaiMoi = ?",
                (user["id"], target_username, vai_tro, trang_thai),
            )
            cur.execute(
                "UPDATE nv SET hoTen = ? FROM dbo.NhanVien nv JOIN dbo.TaiKhoan tk ON tk.maNV = nv.maNV WHERE tk.tenDangNhap = ?",
                (req.hoTen.strip(), target_username),
            )
            if req.password:
                cur.execute(
                    "UPDATE dbo.TaiKhoan SET matKhauBam = ? WHERE tenDangNhap = ?",
                    (sha256_hex(req.password), target_username),
                )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Cập nhật tài khoản {target_username} / {vai_tro} / {trang_thai}")
    return {"ok": True}


# ======================= UC08: Quản lý khách hàng =======================
@app.post("/api/customers")
def api_create_customer(req: CustomerReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "08")
    if not req.consent:
        raise HTTPException(status_code=400, detail="Cần sự đồng ý của khách hàng.")
    phone = re.sub(r"[\s.-]", "", req.soDienThoai or "")
    if not req.hoTen.strip() or not re.match(r"^\+?\d{9,15}$", phone):
        raise HTTPException(status_code=400, detail="Họ tên hoặc số điện thoại không hợp lệ.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT maKH, soDienThoai FROM dbo.KhachHang")
            for r in cur.fetchall():
                if canonical_phone(r.soDienThoai) == canonical_phone(phone):
                    raise HTTPException(status_code=400, detail="Nghi trùng số điện thoại. Hãy xác minh, không tự gộp hồ sơ.")
            ma_kh = next_code(cur, "KhachHang", "maKH", "KH", 3)
            cur.execute(
                "INSERT INTO dbo.KhachHang (maKH, hoTen, soDienThoai, diaChi) VALUES (?, ?, ?, ?)",
                (ma_kh, req.hoTen.strip(), phone, req.diaChi.strip() or None),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Tạo hồ sơ khách hàng {ma_kh} ({req.hoTen.strip()})")
    return {"id": ma_kh}


@app.put("/api/customers/{ma_kh}")
def api_update_customer(ma_kh: str, req: CustomerReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "08")
    if not req.consent:
        raise HTTPException(status_code=400, detail="Cần sự đồng ý của khách hàng.")
    phone = re.sub(r"[\s.-]", "", req.soDienThoai or "")
    if not req.hoTen.strip() or not re.match(r"^\+?\d{9,15}$", phone):
        raise HTTPException(status_code=400, detail="Họ tên hoặc số điện thoại không hợp lệ.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT maKH, soDienThoai FROM dbo.KhachHang WHERE maKH <> ?", (ma_kh,))
            for r in cur.fetchall():
                if canonical_phone(r.soDienThoai) == canonical_phone(phone):
                    raise HTTPException(status_code=400, detail="Nghi trùng số điện thoại. Hãy xác minh, không tự gộp hồ sơ.")
            cur.execute(
                "UPDATE dbo.KhachHang SET hoTen = ?, soDienThoai = ?, diaChi = ? WHERE maKH = ?",
                (req.hoTen.strip(), phone, req.diaChi.strip() or None, ma_kh),
            )
            if cur.rowcount != 1:
                raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng.")
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Cập nhật hồ sơ khách hàng {ma_kh}")
    return {"ok": True}


# ======================= UC09: Quản lý sản phẩm =======================
@app.post("/api/products")
def api_create_product(req: ProductReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "09")
    code = req.maSP.strip().upper()
    if not re.match(r"^[A-Z0-9_-]{2,30}$", code) or not req.tenSP.strip() or not req.nhomHang.strip():
        raise HTTPException(status_code=400, detail="Mã, tên hoặc nhóm sản phẩm không hợp lệ.")
    trang_thai = "Đang bán" if req.active else "Ngừng bán"
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.SanPham WHERE maSP = ?", (code,))
            if cur.fetchone():
                raise HTTPException(status_code=400, detail="Mã sản phẩm đã tồn tại.")
            cur.execute(
                "INSERT INTO dbo.SanPham (maSP, tenSP, nhomHang, thongSo, giaBan, trangThai) VALUES (?, ?, ?, ?, ?, ?)",
                (code, req.tenSP.strip(), req.nhomHang.strip(), req.thongSo.strip() or None, req.giaBan, trang_thai),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Thêm sản phẩm {code}")
    return {"ok": True}


@app.put("/api/products/{ma_sp}")
def api_update_product(ma_sp: str, req: ProductReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "09")
    if not req.tenSP.strip() or not req.nhomHang.strip():
        raise HTTPException(status_code=400, detail="Tên hoặc nhóm sản phẩm không hợp lệ.")
    trang_thai = "Đang bán" if req.active else "Ngừng bán"
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT nhomHang, khoaKiemKe FROM dbo.vw_TonKho WHERE maSP = ?", (ma_sp,))
            old = cur.fetchone()
            if not old:
                raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
            if old.khoaKiemKe and old.nhomHang != req.nhomHang.strip():
                raise HTTPException(status_code=400, detail="Không đổi nhóm khi sản phẩm đang khóa kiểm kê.")

            cur.execute(
                "EXEC dbo.usp_CapNhatGiaBan @tenDangNhap = ?, @maSP = ?, @giaBan = ?",
                (user["id"], ma_sp, req.giaBan),
            )
            cur.execute(
                "UPDATE dbo.SanPham SET tenSP = ?, nhomHang = ?, thongSo = ?, trangThai = ? WHERE maSP = ?",
                (req.tenSP.strip(), req.nhomHang.strip(), req.thongSo.strip() or None, trang_thai, ma_sp),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))
    add_audit(user["id"], f"Cập nhật sản phẩm {ma_sp} (giá {req.giaBan:,.0f} đ)")
    return {"ok": True}


# ======================= UC14: Tra cứu & đối chiếu hóa đơn =======================
@app.post("/api/invoices/{ma_hd}/check")
def api_save_invoice_check(ma_hd: str, req: InvoiceCheckReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "14")
    if not req.note.strip():
        raise HTTPException(status_code=400, detail="Phải nhập căn cứ đối chiếu.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM dbo.vw_DoiChieuHoaDon WHERE maHD = ? AND trangThai = N'Hoàn tất'", (ma_hd,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn hoàn tất.")
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    INVOICE_CHECKS.insert(
        0,
        {"invoice": ma_hd, "result": req.result, "note": req.note.strip(), "by": user["id"], "time": now_iso()},
    )
    add_audit(user["id"], f"Đối chiếu hóa đơn {ma_hd}: {req.result}")
    return {"ok": True}


# ======================= UC10: Tiếp nhận bảo hành =======================
@app.post("/api/warranties")
def api_create_warranty(req: WarrantyCreateReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "10")
    latest_check = next((c for c in INVOICE_CHECKS if c["invoice"] == req.maHD), None)
    if latest_check and latest_check["result"] == "Yêu cầu làm rõ":
        raise HTTPException(status_code=400, detail="UC14: cần lưu kết quả khớp chứng từ trước khi tiếp nhận.")
    ngay_hen = parse_dt_param(req.ngayHen)
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            ma_pbh = next_code(cur, "PhieuBaoHanh", "maPBH", "BH", 4)
            cur.execute(
                """
                EXEC dbo.usp_TiepNhanBaoHanh
                    @tenDangNhap = ?, @maPBH = ?, @maHD = ?, @maSP = ?,
                    @moTaLoi = ?, @thongTinLienHe = ?, @canCu = ?,
                    @daXacMinhDieuKien = ?, @serial = ?, @maDV = ?, @ngayHen = ?
                """,
                (
                    user["id"],
                    ma_pbh,
                    req.maHD.strip(),
                    req.maSP.strip(),
                    req.moTaLoi.strip(),
                    req.thongTinLienHe.strip(),
                    req.canCu.strip(),
                    1 if req.daXacMinhDieuKien else 0,
                    req.serial.strip() or None,
                    req.maDV.strip() or None,
                    ngay_hen,
                ),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Tiếp nhận bảo hành {ma_pbh} ({req.maHD} / {req.maSP}); tồn không đổi")
    return {"id": ma_pbh}


# ======================= UC11: Cập nhật và trả bảo hành =======================
@app.post("/api/warranties/{ma_pbh}/update")
def api_update_warranty(ma_pbh: str, req: WarrantyUpdateReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "11")
    ngay_hen = parse_dt_param(req.ngayHen)
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                EXEC dbo.usp_CapNhatBaoHanh
                    @tenDangNhap = ?, @maPBH = ?, @trangThaiMoi = ?,
                    @noiDung = ?, @canCu = ?, @daXacMinh = ?,
                    @maDV = ?, @ngayHen = ?
                """,
                (
                    user["id"],
                    ma_pbh,
                    req.trangThaiMoi.strip(),
                    req.noiDung.strip(),
                    req.canCu.strip(),
                    1 if req.daXacMinh else 0,
                    req.maDV.strip() or None,
                    ngay_hen,
                ),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Cập nhật bảo hành {ma_pbh} -> {req.trangThaiMoi}")
    return {"ok": True}


# ======================= UC15: Tra cứu tiến độ bảo hành =======================
@app.post("/api/warranties/progress")
def api_warranty_progress(req: WarrantyProgressReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "15")
    if not req.q.strip() or not req.phone.strip() or not req.verified:
        raise HTTPException(status_code=400, detail="Chưa xác minh được người yêu cầu. Từ chối cung cấp chi tiết.")

    q_norm = req.q.strip().lower()
    phone_canon = canonical_phone(req.phone)

    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT p.maPBH, p.maHD, p.maSP, s.tenSP, p.serial, p.trangThai,
                       p.ngayHen, p.ngayTra, p.thongTinLienHe, d.tenDV
                FROM dbo.PhieuBaoHanh p
                JOIN dbo.SanPham s ON s.maSP = p.maSP
                LEFT JOIN dbo.DonViBaoHanh d ON d.maDV = p.maDV
                """
            )
            matched = []
            for r in cur.fetchall():
                contact_digits = re.findall(r"\+?\d[\d\s.-]{7,15}", r.thongTinLienHe or "")
                phones_in_contact = [canonical_phone(x) for x in contact_digits]
                phone_ok = phone_canon in phones_in_contact or phone_canon in canonical_phone(r.thongTinLienHe or "")
                q_ok = q_norm in [
                    (r.maPBH or "").lower(),
                    (r.maHD or "").lower(),
                    (r.serial or "").lower(),
                ] or canonical_phone(req.q) in phones_in_contact
                if phone_ok and q_ok:
                    matched.append(r)

            if not matched:
                raise HTTPException(status_code=404, detail="Không tìm thấy phiếu bảo hành khớp với thông tin xác minh.")

            results = []
            for r in matched:
                cur.execute(
                    """
                    SELECT thoiDiem, noiDung, canCu, nguoiThucHien
                    FROM dbo.vw_TienDoBaoHanh
                    WHERE maPBH = ? AND maLS IS NOT NULL
                    ORDER BY thoiDiem ASC, maLS ASC
                    """,
                    (r.maPBH,),
                )
                hist = [
                    {"time": iso_val(h.thoiDiem), "status": h.noiDung, "note": h.canCu, "by": h.nguoiThucHien}
                    for h in cur.fetchall()
                ]
                results.append(
                    {
                        "id": r.maPBH,
                        "invoice": r.maHD,
                        "pid": r.maSP,
                        "product": r.tenSP,
                        "serial": r.serial or "",
                        "status": r.trangThai,
                        "appointment": iso_val(r.ngayHen),
                        "returnedAt": iso_val(r.ngayTra),
                        "unitName": r.tenDV or "",
                        "history": hist,
                    }
                )
    except pyodbc.Error as e:
        raise HTTPException(status_code=500, detail=clean_sql_error(e))

    return {"items": results}


# ======================= UC12: Kiểm kê và điều chỉnh tồn =======================
@app.post("/api/counts/start")
def api_count_start(req: CountStartReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "12")
    if user["role"] != "warehouse":
        raise HTTPException(status_code=403, detail="Chỉ nhân viên kho được mở đợt kiểm kê.")
    if not req.nhomHang.strip():
        raise HTTPException(status_code=400, detail="Vui lòng chọn nhóm sản phẩm kiểm kê.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT maSP FROM dbo.SanPham WHERE nhomHang = ? ORDER BY maSP", (req.nhomHang.strip(),))
            pids = [r.maSP for r in cur.fetchall()]
            if not pids:
                raise HTTPException(status_code=400, detail="Nhóm sản phẩm không có mặt hàng nào.")

            ma_bb = next_code(cur, "BienBanKiemKe", "maBB", "KK", 4)
            placeholders = ", ".join(["(?)"] * len(pids))
            sql = f"""
                DECLARE @pv dbo.PhamViKiemKe;
                INSERT INTO @pv (maSP) VALUES {placeholders};
                EXEC dbo.usp_BatDauKiemKe @tenDangNhap = ?, @maBB = ?, @phamVi = @pv;
            """
            cur.execute(sql, (*pids, user["id"], ma_bb))
            # if req.lyDo.strip():
            #     cur.execute("UPDATE dbo.BienBanKiemKe SET lyDo = ? WHERE maBB = ?", (req.lyDo.strip(), ma_bb))
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Mở đợt kiểm kê {ma_bb} (nhóm {req.nhomHang.strip()})")
    return {"id": ma_bb}


@app.post("/api/counts/{ma_bb}/submit")
def api_count_submit(ma_bb: str, req: CountSubmitReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "12")
    if user["role"] != "warehouse":
        raise HTTPException(status_code=403, detail="Chỉ nhân viên kho được lập biên bản kiểm kê.")
    if not req.items:
        raise HTTPException(status_code=400, detail="Thiếu danh sách sản phẩm kiểm đếm.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            placeholders = ", ".join(["(?, ?)"] * len(req.items))
            params: list[Any] = []
            for it in req.items:
                params.extend([it.maSP, it.soLuongThucTe])
            params.extend([user["id"], ma_bb, req.lyDo.strip()])
            sql = f"""
                DECLARE @ds dbo.DanhSachKiemKe;
                INSERT INTO @ds (maSP, soLuongThucTe) VALUES {placeholders};
                EXEC dbo.usp_LapBienBanKiemKe @tenDangNhap = ?, @maBB = ?, @lyDo = ?, @ds = @ds;
            """
            cur.execute(sql, params)
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Gửi duyệt biên bản kiểm kê {ma_bb}")
    return {"ok": True}


@app.post("/api/counts/{ma_bb}/review")
def api_count_review(ma_bb: str, req: CountReviewReq, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "12")
    if user["role"] != "manager":
        raise HTTPException(status_code=403, detail="Chỉ quản lý cửa hàng được duyệt kiểm kê.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "EXEC dbo.usp_DuyetKiemKe @tenDangNhap = ?, @maBB = ?, @chapNhan = ?",
                (user["id"], ma_bb, 1 if req.chapNhan else 0),
            )
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"{'Phê duyệt' if req.chapNhan else 'Từ chối'} biên bản kiểm kê {ma_bb}")
    return {"ok": True}


@app.post("/api/counts/{ma_bb}/apply")
def api_count_apply(ma_bb: str, user: dict[str, Any] = Depends(get_current_user)):
    check_uc(user, "12")
    if user["role"] != "warehouse":
        raise HTTPException(status_code=403, detail="Chỉ nhân viên kho được áp dụng biên bản kiểm kê.")
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("EXEC dbo.usp_ApDungKiemKe @tenDangNhap = ?, @maBB = ?", (user["id"], ma_bb))
            conn.commit()
    except pyodbc.Error as e:
        raise HTTPException(status_code=400, detail=clean_sql_error(e))

    add_audit(user["id"], f"Áp dụng biên bản kiểm kê {ma_bb} và mở khóa phạm vi")
    return {"ok": True}
