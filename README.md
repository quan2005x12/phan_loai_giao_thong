# Hệ thống Phân loại Phương tiện Giao thông (YOLOv8s + CLIP + Apriori CARs)

Hệ thống phân loại phương tiện giao thông giải thích được (**Explainable AI**) xây dựng dựa trên mô hình mẫu `Untitled6.ipynb` (môn Kho dữ liệu và Khai phá dữ liệu).

## Kiến trúc hệ thống
- **ML Pipeline (`ml/`):** Tải & làm sạch tập dữ liệu **MIO-TCD** (5 lớp: `car`, `motorcycle`, `bicycle`, `bus`, `single_unit_truck`), trích xuất đặc trưng ngữ nghĩa bằng **CLIP (`openai/clip-vit-base-patch32`)** (có lưu cache `.csv`), rời rạc hóa thành Transaction, khai phá luật kết hợp phân lớp (**Apriori CARs**), chạy Grid Search và so sánh với Decision Tree / Logistic Regression / Random Forest.
- **Backend (`backend/`):** FastAPI REST API tích hợp **YOLOv8s** (`agnostic_nms=True`, `iou=0.45`) + **CLIP** + **Apriori CARs**, lưu lịch sử phân loại bằng SQLite.
- **Frontend (`frontend/`):** React + Vite Dashboard gồm 4 chức năng:
  1. **Phân loại ảnh:** Ảnh đường phố nhiều xe hoặc ảnh cận cảnh, xem xác suất CLIP, Transaction items và bảng luật IF-THEN Apriori kích hoạt cho từng xe.
  2. **Kho luật Apriori:** Tìm kiếm, lọc và sắp xếp toàn bộ luật CARs.
  3. **Đánh giá mô hình:** KPI, biểu đồ so sánh mô hình đối chứng, biểu đồ Grid Search, Confusion Matrix và Classification Report.
  4. **Lịch sử & Lưu lượng:** Thống kê tổng phương tiện đã nhận diện và xem lại các lần phân tích trước.

## Hướng dẫn chạy

### 1. Cài đặt thư viện
```powershell
pip install -r requirements.txt
cd frontend
npm install
cd ..
```

### 2. Huấn luyện mô hình & khai phá luật Apriori
- **Chạy nhanh (200 ảnh/lớp = 1.000 ảnh, ~2-3 phút trên CPU):**
```powershell
python -m ml.train --max-per-class 200 --batch-size 32
```
- **Chạy đầy đủ chuẩn Colab (1.000 ảnh/lớp = 5.000 ảnh, ~15-25 phút trên CPU):**
```powershell
python -m ml.train --max-per-class 1000 --batch-size 32
```
> Đặc trưng CLIP được tự động cache vào `artifacts/clip_features_*.csv`. Lần sau chỉnh `min_support` / `min_confidence` / `min_lift` sẽ chạy lại chỉ trong vài giây.

### 3. Khởi chạy hệ thống Web
Chạy nhanh bằng script PowerShell:
```powershell
.\start.ps1
```
Hoặc mở 2 cửa sổ terminal riêng:
- Backend: `uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload`
- Frontend: `cd frontend; npm run dev`

Truy cập:
- Giao diện Web: http://localhost:5173
- Tài liệu API (Swagger): http://127.0.0.1:8000/docs

### 4. Chạy kiểm thử tự động
```powershell
pytest -v
```
